import copy,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from layout_v38.router import Model,plan,verify,digest,nm
from layout_v38.geometry import rectangle,raw_preflight
from layout_v38.review import prepare,review_template
from layout_v38.fanout import fanout
from layout_v38.transaction import append_copper,stage,sha,audit_external
from layout_v38.external import freerouting
from routing_quality.board import parse,load_board


def fixture():return json.loads((ROOT/'examples/layout_v38_demo/reviewed_model.json').read_text(encoding='utf-8'))
def one():
    d=fixture();d['nets']=d['nets'][:1];d['allowed_nets']=['GPIO_A'];d['protected_nets']=['GPIO_B','KEEP'];return d

def write_board(p,d,version=20240108):
    names=d['allowed_nets'];named=version==20260206;layers=d['board']['physical_layers'];idx={n:i+1 for i,n in enumerate(names)}
    table='' if named else ' '.join(f'(net {i} "{n}")' for n,i in idx.items());parts=[];counter=0
    for n in d['nets']:
        for pin,point in zip(n['pins'],(n['start'],n['end'])):
            counter+=1;name=n['name'];lay=point['layer'];net=f'"{name}"' if named else f'{idx[name]} "{name}"'
            parts.append(f'(footprint "Fixture:Pad" (layer "{lay}") (at {point["x"]} {point["y"]}) (uuid "00000000-0000-4000-8000-{counter:012d}") (property "Reference" "{pin["ref"]}" (at 0 0) (layer "{lay[0]}.Fab")) (pad "{pin["pin"]}" smd rect (at 0 0) (size .5 .5) (layers "{lay}") (net {net})))')
    ids=[0]+list(range(1,len(layers)-1))+[31]
    lt=' '.join(f'({i} "{l}" signal)' for i,l in zip(ids,layers));a,b,c,e=d['board']['bounds']
    p.write_text(f'(kicad_pcb (version {version}) (generator pcbnew) (general (thickness 1.6)) (layers {lt} (44 "Edge.Cuts" user)) {table} (gr_rect (start {a} {b}) (end {c} {e}) (stroke (width .1) (type default)) (fill none) (layer "Edge.Cuts")) '+ ' '.join(parts)+')\n',encoding='utf-8')
    d['source_sha256']=sha(p)

def native_review(p):
    d=one();write_board(p,d);b=d['board'];pads=[]
    for n in d['nets']:
        for pin,pt in zip(n['pins'],(n['start'],n['end'])):
            pads.append({'ref':pin['ref'],'pin':pin['pin'],'net':n['name'],'center_mm':[pt['x'],pt['y']],'copper_layers':[pt['layer']],'eligible_endpoint':True})
    native={'schema':'kicad-v38-native-geometry-1','status':'UNREVIEWED_NATIVE_GEOMETRY','unsupported':[],'source_board':str(p.resolve()),'source_sha256':sha(p),'physical_layers':b['physical_layers'],'bounds':b['bounds'],'thickness_mm':b['thickness_mm'],'existing_nets':[],'pads':pads,'obstacles':[o for o in b['obstacles'] if o.get('net')=='GPIO_A']}
    review={'schema':'kicad-v38-layout-review-1','geometry_sha256':digest(native),'geometry_reviewed':True,'reviewer':'MOCK ONLY','rationale':'test','rules_source':'synthetic','selected_nets':['GPIO_A'],'routing_layers':b['routing_layers'],'via_allowed_layers':b['via_allowed_layers'],'rules':d['rules'],'net_reviews':{'GPIO_A':d['net_reviews']['GPIO_A']}}
    return native,review

class Geometry38(unittest.TestCase):
    def test_centerline_rectangle_ignores_stroke(self):
        root=parse('(kicad_pcb (gr_rect (start 0 0) (end 30 20) (stroke (width .1)) (layer "Edge.Cuts")))')
        self.assertEqual(rectangle(root),[0,0,30,20])
    def test_exact_four_lines(self):
        root=parse('(kicad_pcb '+ ' '.join(f'(gr_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (layer "Edge.Cuts"))' for a,b in zip([(0,0),(10,0),(10,8),(0,8)],[(10,0),(10,8),(0,8),(0,0)]))+')')
        self.assertEqual(rectangle(root),[0,0,10,8])
    def test_cutout_rejected(self):
        root=parse('(kicad_pcb (gr_rect (start 0 0) (end 30 20) (layer "Edge.Cuts")) (gr_circle (center 5 5) (end 6 5) (layer "Edge.Cuts")))')
        with self.assertRaises(ValueError):rectangle(root)
    def test_footprint_edge_rejected(self):
        root=parse('(kicad_pcb (gr_rect (start 0 0) (end 30 20) (layer "Edge.Cuts")) (footprint "X" (fp_line (layer "Edge.Cuts"))))')
        with self.assertRaises(ValueError):rectangle(root)
    def test_zone_and_arc_blocked(self):
        root=parse('(kicad_pcb (general (thickness 1.6)) (gr_rect (start 0 0) (end 30 20) (layer "Edge.Cuts")) (zone) (arc))')
        self.assertEqual(raw_preflight(root,['F.Cu','B.Cu'])['unsupported'],['arc','zone'])

class Routing38(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d=fixture();cls.result=plan(cls.d)
    def test_multinet_candidate(self):
        self.assertEqual(self.result['status'],'CANDIDATE_ONLY');self.assertEqual(verify(self.d,self.result)['net_count'],2)
    def test_exact_off_grid_endpoints(self):
        for n,r in zip(self.d['nets'],self.result['routes']):
            self.assertEqual((r['segments'][0]['x1'],r['segments'][0]['y1']),(n['start']['x'],n['start']['y']))
            self.assertEqual((r['segments'][-1]['x2'],r['segments'][-1]['y2']),(n['end']['x'],n['end']['y']))
    def test_via_physical_span(self):
        vias=self.result['routes'][0]['vias'];self.assertTrue(vias)
        for v in vias:self.assertEqual(v['span_layers'],self.d['board']['physical_layers']);self.assertNotEqual(v['x'],2.13)
    def test_inner_layer_blocks_all_vias(self):
        d=one();d['board']['obstacles'].append({'type':'rect','x1':-.1,'y1':-.1,'x2':16,'y2':11,'layers':['In2.Cu']});d['rules']['grid_mm']=1.0;d['rules']['max_expansions']=10000
        self.assertEqual(plan(d)['status'],'PARTIAL_CANDIDATE')
    def test_review_required(self):
        d=one();d['review']['reviewer']='';self.assertRaises(ValueError,plan,d)
    def test_unmodeled_blocked(self):
        d=one();d['board']['has_unmodeled_geometry']=True;self.assertRaises(ValueError,plan,d)
    def test_protected_blocked(self):
        d=one();d['protected_nets']+=['GPIO_A'];self.assertRaises(ValueError,plan,d)
    def test_palette_blocked(self):
        d=one();d['rules']['approved_via_palette_mm']=[[.7,.3]];self.assertRaises(ValueError,plan,d)
    def test_aspect_blocked(self):
        d=one();d['rules']['max_via_aspect_ratio']=4;self.assertRaises(ValueError,plan,d)
    def test_tampered_width_blocked(self):
        r=copy.deepcopy(self.result);r['routes'][0]['segments'][0]['width']=.4;self.assertRaises(ValueError,verify,self.d,r)
    def test_tampered_via_drill_blocked(self):
        r=copy.deepcopy(self.result);r['routes'][0]['vias'][0]['drill_mm']=.1;self.assertRaises(ValueError,verify,self.d,r)
    def test_tampered_endpoint_blocked(self):
        r=copy.deepcopy(self.result);r['routes'][0]['segments'][0]['x1']+=.01;self.assertRaises(ValueError,verify,self.d,r)
    def test_search_limit_no_partial_path(self):
        d=one();d['rules']['max_expansions']=1;r=plan(d);self.assertEqual(r['routes'][0]['status'],'SEARCH_LIMIT');self.assertEqual(r['routes'][0]['segments'],[])
    def test_fanout_preview(self):
        d=one();r=fanout(d,{'package':'QFP','reviewed':True,'reviewer':'test','rationale':'test','ref':'U1','body_rect_mm':[1,2.8,2.2,3.8],'pins':[{'pin':'1','net':'GPIO_A','side':'E','layer':'F.Cu','min_escape_mm':.9,'max_escape_mm':3}]});self.assertEqual(r['results'][0]['status'],'ESCAPE_PREVIEW');self.assertFalse(r['import_allowed'])
    def test_bga_fanout_blocked(self):self.assertRaises(ValueError,fanout,one(),{'package':'BGA'})

class Transactions38(unittest.TestCase):
    def test_prepare_pins_source_hash(self):
        with tempfile.TemporaryDirectory() as td:
            native,review=native_review(Path(td)/'test.kicad_pcb');d=prepare(native,review);self.assertEqual(d['native_geometry_sha256'],digest(native));self.assertEqual(verify(d,plan(d))['status'],'CANDIDATE_GEOMETRY_SCREEN_PASS')
            native['bounds'][0]=.04;self.assertRaises(ValueError,prepare,native,review)
    def test_template_no_auto_approval_or_values(self):
        with tempfile.TemporaryDirectory() as td:
            native,_=native_review(Path(td)/'test.kicad_pcb');d=review_template(native);self.assertFalse(d['geometry_reviewed']);self.assertEqual(d['selected_nets'],[]);self.assertEqual(d['eligible_nets_inventory_only'],['GPIO_A']);self.assertTrue(all(v is None for v in d['rules'].values()));self.assertRaises(ValueError,prepare,native,d)
    def test_prepare_rejects_existing_copper(self):
        with tempfile.TemporaryDirectory() as td:
            native,review=native_review(Path(td)/'test.kicad_pcb');native['existing_nets']=['GPIO_A'];review['geometry_sha256']=digest(native);self.assertRaises(ValueError,prepare,native,review)
    def test_append_both_net_encodings(self):
        for ver in (20240108,20260206):
            with self.subTest(version=ver),tempfile.TemporaryDirectory() as td:
                p=Path(td)/'source.kicad_pcb';q=Path(td)/'candidate.kicad_pcb';d=one();write_board(p,d,ver);h=sha(p);result=append_copper(p,q,d,plan(d));self.assertEqual(sha(p),h);self.assertTrue(result['existing_copper_preserved']);self.assertTrue(any(v['kind']=='via' for v in load_board(q)['objects'].values()))
                self.assertEqual(audit_external(p,q,['GPIO_A'],['F.Cu','B.Cu'])['status'],'BLOCKED_SCOPE')
                self.assertEqual(audit_external(p,q,['GPIO_A'],d['board']['physical_layers'])['status'],'ADDITIVE_SCOPE_SCREEN_ONLY')
    def test_missing_cli_fails_before_copy(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);src=root/'project';src.mkdir();p=src/'test.kicad_pcb';native,review=native_review(p);p.with_suffix('.kicad_pro').write_text('{}',encoding='utf-8');p.with_suffix('.kicad_sch').write_text('mock',encoding='utf-8');d=prepare(native,review);r=plan(d)
            self.assertEqual(stage(src,root/'copy',d,r)['status'],'DRY_RUN_QUARANTINE_ONLY');self.assertFalse((root/'copy').exists())
            with patch('layout_v38.transaction.shutil.which',return_value=None),self.assertRaises(RuntimeError):stage(src,root/'copy',d,r,execute=True)
            self.assertFalse((root/'copy').exists())
    def test_quarantine_mock_native(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);src=root/'project';src.mkdir();p=src/'test.kicad_pcb';native,review=native_review(p);p.with_suffix('.kicad_pro').write_text('{}',encoding='utf-8');p.with_suffix('.kicad_sch').write_text('mock',encoding='utf-8');d=prepare(native,review);r=plan(d);h=sha(p)
            def fake(cli,board,report):
                raw={'violations':[],'unconnected_items':[],'schematic_parity':[]};report.write_text(json.dumps(raw),encoding='utf-8');return {'raw':raw,'exit_code':0,'report_sha256':sha(report)}
            with patch('layout_v38.transaction.shutil.which',return_value=sys.executable),patch('layout_v38.transaction.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout='10.0.8 MOCK')),patch('layout_v38.transaction.native_drc',side_effect=fake):
                report=stage(src,root/'copy',d,r,execute=True,inspector=lambda p:native)
            self.assertEqual(report['status'],'QUARANTINED_NATIVE_CLEAN');self.assertFalse(report['release_allowed']);self.assertTrue((root/'copy'/'REJECTED_CANDIDATE.txt').is_file());self.assertEqual(sha(p),h)
            import workflow
            self.assertRaises(ValueError,workflow.read,root/'copy')
    def test_external_jar_hash_guard(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);dsn=root/'a.dsn';jar=root/'a.jar';dsn.write_bytes(b'dsn');jar.write_bytes(b'jar');self.assertRaises(ValueError,freerouting,dsn,jar,'0'*64,root/'out.ses');self.assertFalse((root/'out.ses').exists())

if __name__=='__main__':unittest.main()
