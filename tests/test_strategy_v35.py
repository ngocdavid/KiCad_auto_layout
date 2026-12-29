"""V3.5 synthetic regressions; no native KiCad execution or production qualification."""
import copy,json,os,sys,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from rule_engine.registry import registry,ids,conflicts,validate_ledger
from rule_engine.constraints import resolve,resolve_with_style
from routing_strategy.planner import schedule,corridor_audit,verify_locks,rank,check_layers
from routing_strategy import gate
from routing_quality.board import load_board,digest
from constraint_compiler.compiler import compile_profile
from scripts.routing_width_compile import compile_widths
import test_engineering_v34 as old
import workflow
DEMO=ROOT/'examples/routing_strategy_demo'; BOARD=ROOT/'examples/routing_quality_demo/candidate.kicad_pcb'; STYLE=BOARD.parent/'style.json'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def row(**kw):return {'id':'r2','field':'track_width_mm','reviewed':True,'source':'fixture','limits':{'min':.22},**kw}
class Strategy(unittest.TestCase):
    def setUp(self):self.p=read(DEMO/'routing_plan.json');self.c=read(DEMO/'constraints.json');self.b=load_board(BOARD);self.style=read(STYLE)
    def test_all_321(self):self.assertEqual(len(registry()),321);self.assertEqual(len(ids(5)),321)
    def test_conflicts(self):self.assertEqual(len(conflicts()),25)
    def test_priority_hint(self):self.assertEqual(registry()['RQ-06']['priority_hint'],'P3')
    def test_schedule(self):self.assertEqual(schedule(self.p,self.b)['order'],['BUS_A','KEEP'])
    def test_missing_net(self):del self.p['classification']['/KEEP'];self.assertRaises(ValueError,schedule,self.p,self.b)
    def test_unassigned(self):self.p['groups'].pop();self.assertRaises(ValueError,schedule,self.p,self.b)
    def test_cycle(self):self.p['groups'][0]['depends_on']=['KEEP'];self.p['groups'][1]['wave']=5;self.assertRaisesRegex(ValueError,'cycle',schedule,self.p,self.b)
    def test_wave_dependency(self):self.p['groups'][0]['depends_on']=['KEEP'];self.assertRaisesRegex(ValueError,'wave',schedule,self.p,self.b)
    def test_bad_dependency(self):self.p['groups'][0]['depends_on']=['MISSING'];self.assertRaises(ValueError,schedule,self.p,self.b)
    def test_pair_indivisible(self):self.p['groups'][0]['type']='DIFF_HS';self.assertRaisesRegex(ValueError,'pair',schedule,self.p,self.b)
    def test_generic_specialized(self):self.p['groups'][0]['generic_router']=True;self.assertRaisesRegex(ValueError,'generic router',schedule,self.p,self.b)
    def test_memory_group(self):self.p['groups'][0]['type']='MEMORY_DATA';self.assertRaisesRegex(ValueError,'timing group',schedule,self.p,self.b)
    def test_corridor_overlap(self):self.p['groups'][1]['corridors']=copy.deepcopy(self.p['groups'][0]['corridors']);self.assertRaisesRegex(ValueError,'Overlapping',schedule,self.p,self.b)
    def test_corridor_intrusion(self):self.p['groups'][0]['corridors'][0]['rect_mm']=[14,9,26,11];self.assertEqual(corridor_audit(self.p,self.b)['status'],'REVIEW_REQUIRED')
    def test_corridor_clear(self):self.assertEqual(corridor_audit(self.p,self.b)['status'],'NO_SCREENED_OVERLAP')
    def test_layer_violation(self):self.p['groups'][1]['layers']=['B.Cu'];self.assertRaises(ValueError,check_layers,self.p,self.b)
    def test_lock_changed(self):a=load_board(BOARD.parent/'baseline.kicad_pcb');k=next(iter(a['objects']));self.assertEqual(verify_locks(a,self.b,[k])['status'],'BLOCKED')
    def test_lock_same(self):self.assertEqual(verify_locks(self.b,self.b,list(self.b['objects']))['status'],'LOCKS_UNCHANGED')
    def test_numeric_clear(self):self.assertEqual(resolve_with_style(self.c,self.style)['status'],'COMPATIBLE_DECLARED_SCOPES')
    def test_style_conflict(self):self.c['rules'].append(row());self.assertEqual(resolve_with_style(self.c,self.style)['status'],'BLOCKED')
    def test_crossclass_conflict(self):self.c['nets']['/BUS_A'].append('ALT');self.c['rules']+=[row(id='c1',**{'class':'ALT'}),row(id='c2',**{'class':'DIGITAL_STD'},limits={'max':.20})];self.assertEqual(resolve(self.c)['status'],'BLOCKED')
    def test_local_scope(self):self.c['regions'].append('FANOUT');self.c['rules'].append(row(region='FANOUT',limits={'max':.16}));self.assertEqual(resolve_with_style(self.c,self.style)['status'],'COMPATIBLE_DECLARED_SCOPES')
    def test_global_floor_applies_local(self):self.c['regions'].append('FANOUT');self.c['rules'].append(row(region='FANOUT',limits={'max':.12}));self.assertEqual(resolve_with_style(self.c,self.style)['status'],'BLOCKED')
    def test_unreviewed_constraint(self):self.c['rules'][0]['reviewed']=False;self.assertRaises(ValueError,resolve,self.c)
    def test_preferred_conflict(self):self.c['rules'].append(row(limits={'opt':.25}));self.assertEqual(resolve_with_style(self.c,self.style)['status'],'BLOCKED')
    def test_candidate_rank(self):a=read(DEMO/'candidate_rank.json');bad=copy.deepcopy(a[0]);bad['id']='pretty_but_bad';bad['hard_checks']['engineering']='FAIL';bad['metrics']['geometry_cost']=0;self.assertEqual(rank([bad]+a)['order'],['legal'])
    def test_candidate_rank_missing(self):a=read(DEMO/'candidate_rank.json');del a[0]['hard_checks']['native_drc'];self.assertEqual(rank(a)['status'],'BLOCKED')
    def test_unified_ledger_missing(self):self.assertRaises(ValueError,validate_ledger,[],5,{})
    def test_native_cross_class(self):
        p=read(ROOT/'examples/constraint_profile_v32.json');p['stackup']['reviewed']=p['manufacturer']['reviewed']=True;p['rules'][0]['reviewed']=True;r=copy.deepcopy(p['rules'][0]);r['netclass']='ALT';p['rules'].append(r);p['net_memberships']={'/A':[p['rules'][0]['netclass'],'ALT']};self.assertRaisesRegex(ValueError,'cross-class',compile_profile,p)
    def test_generic_shared_rejected(self):
        self.p['groups'][0]['nets'].append('/KEEP');self.p['classification']['/KEEP']['shared_net_reason']='fixture';self.assertRaisesRegex(ValueError,'split',schedule,self.p,self.b)
    def test_strategy_adapter(self):
        from scripts.route import prepare_strategy
        doc={'source_board':str(BOARD),'source_sha256':self.b['sha256'],'target':'GENERIC_LOW_RISK','generic_allowed_nets':['/KEEP'],'nets':[{'name':'/KEEP','start':{'layer':'F.Cu'},'end':{'layer':'F.Cu'}}],'board':{'layers':['F.Cu','B.Cu'],'obstacles':[]}}
        r=prepare_strategy(doc,self.p,'KEEP',self.style);self.assertEqual(r['board']['layers'],['F.Cu']);self.assertEqual(r['board']['obstacles'][0]['source'],'strategy_corridor')
        self.assertRaises(ValueError,prepare_strategy,doc,self.p,'BUS_A',self.style)
    def test_scope_exception_no_unsafe_native(self):
        p=read(ROOT/'examples/constraint_profile_v32.json');p['stackup']['layers']=self.c['layers'];p['stackup']['reviewed']=p['manufacturer']['reviewed']=True;p['rules']=[];self.c['regions'].append('FANOUT');self.c['rules'].append(row(region='FANOUT',limits={'max':.16}));self.assertRaisesRegex(ValueError,'Scoped exceptions',compile_widths,self.style,p,self.c)

class Gate35(unittest.TestCase):
    def setUp(self):old.GateV34.setUp(self);self.data['schema']=gate.SCHEMA;workflow.write(self.root,self.data)
    rec=old.GateV34.rec; native=old.GateV34.native; stage=old.GateV34.stage
    def make_bundle(self,n,design=None):
        n=str(n);design=design or (self.sch if n=='1' else self.board);p=old.GateV34.make_bundle(self,n,design);d=read(p);gate.extend(d,n);s=d['strategy_v35'];files=d['files_sha256'];folder=p.parent
        for r in s['ledger']:r.update(decision='ACCEPTED',rationale='Synthetic only',evidence=['notes.txt'])
        s['conflicts']=[{'id':c['id'],'decision':'RESOLVED','rationale':'Synthetic only','evidence':['notes.txt']} for c in conflicts()]
        def add(name,obj):old.put(folder/name,obj);files[name]=old.sha(folder/name);return name
        if n=='1':
            s['classification']=add('class.json',read(DEMO/'classification.json'));xml=folder/'nets.xml';xml.write_text('<export><nets><net name="/BUS_A"><node ref="U1" pin="1"/></net><net name="/KEEP"><node ref="U1" pin="2"/></net></nets></export>', encoding='utf-8');files[xml.name]=old.sha(xml);d['netlist']=xml.name
            d['netlist_export']=add('export.json',{'schema':'native-netlist-export-3.4','status':'EXPORTED','exit_code':0,'kicad_cli_version':'SYNTHETIC','command':['synthetic'],'netlist_sha256':old.sha(xml),'schematic_sha256':old.sha(design),'source_tree_sha256':workflow.tree_digest(workflow.source_tree(self.root))})
        else:
            plan=read(DEMO/'routing_plan.json');s['plan']=add('plan.json',plan);s['constraints']=add('constraints.json',read(DEMO/'constraints.json'))
            if int(n)>=3:
                b=load_board(design); snap=folder/'group_snapshot.kicad_pcb';snap.write_bytes(Path(design).read_bytes());files[snap.name]=old.sha(snap)
                entries=[{'id':g['id'],'status':'VERIFIED','rationale':'Synthetic only','evidence':['notes.txt'],'snapshot':snap.name,'lock_ids':[i for i,o in b['objects'].items() if o['net'] in g['nets']]} for g in plan['groups']]
                s['group_status']=add('state.json',{'plan_sha256':digest(plan),'board_sha256':b['sha256'],'groups':entries,'corridor_dispositions':[]})
        old.put(p,d);return p
    def test_full_signed_v35(self):
        for n in range(1,6):self.stage(n);self.assertTrue(workflow.approved(self.root,self.data,n)[0],workflow.approved(self.root,self.data,n))
        self.assertEqual(self.data['stages']['5']['approval']['policy'],gate.SCHEMA)
    def test_missing_legacy_rule(self):
        p=self.make_bundle(5);d=read(p);d['strategy_v35']['ledger']=[r for r in d['strategy_v35']['ledger'] if r['id']!='FUNCTION_01'];old.put(p,d);self.assertRaisesRegex(ValueError,'coverage',gate.validate,p,5,self.board)
    def test_conflict_unknown(self):
        p=self.make_bundle(2);d=read(p);d['strategy_v35']['conflicts'][0]['decision']='UNKNOWN';old.put(p,d);self.assertRaisesRegex(ValueError,'Unresolved conflict',gate.validate,p,2,self.board)
    def test_classification_cross_stage(self):
        p=self.make_bundle(2);c=read(DEMO/'classification.json');c['/BUS_A']['function']='changed';self.assertRaisesRegex(ValueError,'classification changed',gate.validate,p,2,self.board,None,c)
    def test_plan_pinned(self):
        p=self.make_bundle(3);self.assertRaisesRegex(ValueError,'signed Stage 2',gate.validate,p,3,self.board,'invalid')
    def test_group_lock_missing(self):
        p=self.make_bundle(3);d=read(p);s=p.parent/'state.json';state=read(s);state['groups'][0]['lock_ids'].pop();old.put(s,state);d['files_sha256'][s.name]=old.sha(s);old.put(p,d);self.assertRaisesRegex(ValueError,'locks do not cover',gate.validate,p,3,self.board)
    def test_status_stale(self):
        p=self.make_bundle(3);d=read(p);s=p.parent/'state.json';state=read(s);state['board_sha256']='0'*64;old.put(s,state);d['files_sha256'][s.name]=old.sha(s);old.put(p,d);self.assertRaisesRegex(ValueError,'Stale',gate.validate,p,3,self.board)
    def test_external_policy(self):
        self.data['schema']=old.SCHEMA;workflow.write(self.root,self.data)
        with patch.dict(os.environ,{'PCB_AGENT_REQUIRE_V35':'1'}),self.assertRaises(ValueError):workflow.read(self.root)
    def test_migration(self):
        self.data['schema']=old.SCHEMA;workflow.write(self.root,self.data);raw=(self.root/'.pcb-agent-gates.json').read_bytes();r=subprocess.run([sys.executable,str(ROOT/'scripts/workflow.py'),'--project',str(self.root),'upgrade-v35'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual((self.root/'.pcb-agent-evidence/pre-v35-manifest.json').read_bytes(),raw);self.assertEqual(workflow.read(self.root)['schema'],gate.SCHEMA)
if __name__=='__main__':unittest.main()
