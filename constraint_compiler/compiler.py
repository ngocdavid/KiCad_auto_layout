"""Conservative project-specific KiCad rule candidate compiler. No project mutation."""
import math,re,json,hashlib
from pathlib import Path

LAYERS=['F.Cu']+[f'In{i}.Cu' for i in range(1,31)]+['B.Cu']
FIELDS={'track_width','clearance','hole_size','via_diameter','annular_width','edge_clearance','diff_pair_gap','diff_pair_uncoupled','length','via_count','skew'}
BASE={'track_width','clearance','hole_size','via_diameter','annular_width','edge_clearance'}
NAME=re.compile(r'^[A-Za-z0-9_.+-]+$')
def positive(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<=0: raise ValueError('Expected finite positive number')
    return x

def screen(rise_ns,er_eff,length_mm):
    tr,er,l=map(positive,(rise_ns,er_eff,length_mm)); f=.5/tr; crit=299.792458/(12*f*math.sqrt(er))
    return {'frequency_ghz':f,'critical_length_mm':crit,'screening':'TRANSMISSION_LINE_REVIEW' if l>=crit else 'BELOW_SCREENING_THRESHOLD','not_si_validation':True}

def classify(net):
    # Name-based suggestions never activate rules.
    n=net.upper()
    for pattern,cls in [(r'^(CSI_|MIPI_)','MIPI_CSI'),(r'^DDR_','DDR_REVIEW'),(r'^(SMPS_SW|SMPS_BOOT)','SMPS_SW_REVIEW'),(r'^(SMPS_FB|VOUT_SENSE)','SMPS_FB'),(r'^(VIN|VBAT|PWR_|VDD)','POWER_RAIL_REVIEW'),(r'^USB_','USB_REVIEW'),(r'^(ETH_|PCIE_|HDMI_)','DIFF_REVIEW'),(r'^RF_','RF_REVIEW'),(r'^CLK_','CLOCK_REVIEW'),(r'^ANA_','ANALOG_REVIEW')]:
        if re.search(pattern,n):return cls
    return 'UNCLASSIFIED'

def safe_name(s):
    if not isinstance(s,str) or not NAME.fullmatch(s):raise ValueError('Unsafe/unsupported identifier')
    return s

def fmt(v,field):
    positive(v)
    if field=='via_count':
        if int(v)!=v:raise ValueError('via_count must be integer')
        return str(int(v))
    return f'{v:.9f}'.rstrip('0').rstrip('.')+'mm'

def evidence(obj):
    if not isinstance(obj.get('source'),str) or not obj['source'].strip():raise ValueError('Source reference required')
    if obj.get('reviewed') is not True:raise ValueError('Project-specific review assertion required; not a signature')

def compile_profile(doc):
    ver=doc.get('kicad_major');
    if type(ver) is not int or ver not in (8,9,10):raise ValueError('Only KiCad 8/9/10 targets supported')
    stack=doc['stackup']; evidence(stack); layers=stack['layers']; n=len(layers)
    if n not in (2,4,6,8) or layers!=['F.Cu']+[f'In{i}.Cu' for i in range(1,n-1)]+['B.Cu']:raise ValueError('Invalid layer sequence')
    fab=doc['manufacturer'];evidence(fab); mins=fab['minimums']
    if set(mins)!=BASE:raise ValueError('All six supported manufacturing floors required')
    out=['(version 1)','', '# Generated candidate; native validation and human approval required.']
    def emit(name,field,limits,condition=None,within=False):
        if not limits or set(limits)-{'min','opt','max'}:raise ValueError('Unsupported limits')
        values=[limits[k] for k in ('min','opt','max') if k in limits]; [positive(v) for v in values]
        if values!=sorted(values):raise ValueError('Contradictory min/opt/max')
        parts=' '.join(f'({k} {fmt(limits[k],field)})' for k in ('min','opt','max') if k in limits)
        if within:parts+=' (within_diff_pairs)'
        out.extend([f'(rule "{name}"',f'    (constraint {field} {parts})']+([f'    (condition "{condition}")'] if condition else [])+[')',''])
    for field,v in sorted(mins.items()):emit('FAB_'+field,field,{'min':v})
    # One unique condition per class/layer/constraint. Reject wildcard overlaps and floors relaxation.
    occupied=set(); rules=doc.get('rules',[])
    for i,r in enumerate(rules):
        evidence(r); cls=safe_name(r['netclass']); field=r['constraint']; layer=r.get('layer'); limits=r['limits']; within=r.get('within_diff_pairs',False)
        if field not in FIELDS:raise ValueError('Unsupported constraint')
        if layer is not None and layer not in layers:raise ValueError('Layer not in stackup')
        if within and (field!='skew' or ver not in (9,10)):raise ValueError('within_diff_pairs requires KiCad 9/10 skew')
        if field=='skew' and not within:raise ValueError('Group timing requires external endpoint-aware review; no generic skew rule')
        if field in ('length','via_count','skew','diff_pair_uncoupled') and layer is not None:raise ValueError('Whole-route constraint cannot be layer-scoped')
        if field in mins and ('min' not in limits or limits['min']<mins[field]):raise ValueError('Rule would weaken manufacturing floor')
        scopes=[layer] if layer else layers
        for l in scopes:
            key=(cls,field,l)
            if key in occupied:raise ValueError('Overlapping constraint scope')
            occupied.add(key)
        cond=f"A.NetClass == '{cls}'" if ver==8 else f"A.hasNetclass('{cls}')"
        if layer:cond+=f" && A.Layer == '{layer}'"
        emit(f'PROJECT_{i:03}_{field}',field,limits,cond,within)
    if 'net_memberships' in doc:
        memberships=doc['net_memberships']
        if not isinstance(memberships,dict) or not memberships or any(not isinstance(n,str) or not n or not isinstance(cs,list) or not cs or len(cs)!=len(set(cs)) or any(not isinstance(c,str) or not NAME.fullmatch(c) for c in cs) for n,cs in memberships.items()):raise ValueError('Explicit reviewed net membership map required')
        if ver==8 and any(len(cs)>1 for cs in memberships.values()):raise ValueError('KiCad 8 multiple-class semantics not supported by compiler')
        for n,cs in memberships.items():
            hits={}
            for cls,field,l in occupied:
                if cls not in cs:continue
                k=(field,l)
                if k in hits:raise ValueError('Native cross-class overlap for '+n+': '+hits[k]+'/'+cls+'; reconcile into effective class before compilation')
                hits[k]=cls
    text='\n'.join(out)+'\n'; return text,{'schema':'constraint-candidate-3.2','status':'CANDIDATE_UNVALIDATED','target_kicad_major':ver,'rules_emitted':len(BASE)+len(rules),'input_sha256':hashlib.sha256(json.dumps(doc,sort_keys=True).encode()).hexdigest(),'dru_sha256':hashlib.sha256(text.encode()).hexdigest(),'required_next':['Check netclass membership and cross-class precedence on actual project','Native KiCad syntax and DRC positive/negative fixtures','Review candidate diff against existing rules; never overwrite signed files','Human approval through existing workflow']}
