"""Append-only experiment on a separate quarantined project copy.
No production promotion, no signed manifest copy, no automatic release.
"""
from __future__ import annotations
import hashlib,json,shutil,subprocess,uuid
from pathlib import Path
from collections import Counter
from routing_quality.board import parse,children,scalar,load_board,netname,Quoted
from .router import verify,digest,nm
from .review import prepare
from common.path_utils import resolve_path


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def number(v):return f'{nm(v)/1000000:.6f}'.rstrip('0').rstrip('.') or '0'
def quote(v):return json.dumps(str(v),ensure_ascii=False)


def append_copper(source,target,doc,candidate):
    """Append known-format segment/via S-expressions; verify all original objects."""
    source=Path(source);target=Path(target)
    if target.exists() or source.resolve()==target.resolve():raise ValueError('New target board required')
    verify(doc,candidate);raw=source.read_bytes();root=parse(raw.decode('utf-8-sig'));before=load_board(source,_snapshot=(raw,root))
    if before['sha256']!=doc.get('source_sha256') or before['layers']!=doc['board']['physical_layers']:raise ValueError('Stale or mismatched source board')
    version=int(scalar(root,'version'));table={str(n[2]):str(n[1]) for n in children(root,'net')}
    if version not in (20240108,20241229,20260206):raise ValueError('Unqualified writer file version')
    if version<20260206 and not table:raise ValueError('Legacy net table required')
    if version==20260206:
        # Permit only an optional unquoted numeric zero with a quoted empty name.
        entries=children(root,'net')
        if entries and not (len(entries)==1 and len(entries[0])==3 and type(entries[0][1]) is str and entries[0][1]=='0' and isinstance(entries[0][2],Quoted) and entries[0][2]==''):
            raise ValueError('Ambiguous KiCad 10 net encoding')
        table={}
    actual_nets=set(before['pads'])|{o['net'] for o in before['objects'].values()};already={o['net'] for o in before['objects'].values()}
    parts=[];ids=[];seed=digest(candidate)
    def uid():
        u=str(uuid.uuid5(uuid.NAMESPACE_URL,seed+':'+str(len(ids))))
        if u in before['objects'] or u in ids:raise ValueError('UUID collision')
        ids.append(u);return quote(u)
    for route in candidate['routes']:
        name=route['net']
        if name not in actual_nets or name in already:raise ValueError('Net missing or existing copper present')
        if table and (name not in table or not table[name].isdecimal() or table[name]=='0'):raise ValueError('Invalid legacy net ID')
        n=table[name] if table else quote(name)
        for s in route['segments']:
            parts.append(f'  (segment (start {number(s["x1"])} {number(s["y1"])}) (end {number(s["x2"])} {number(s["y2"])}) (width {number(s["width"])}) (layer {quote(s["layer"])}) (net {n}) (uuid {uid()}))')
        for v in route['vias']:
            parts.append(f'  (via (at {number(v["x"])} {number(v["y"])}) (size {number(v["diameter_mm"])}) (drill {number(v["drill_mm"])}) (layers "F.Cu" "B.Cu") (net {n}) (uuid {uid()}))')
    i=raw.rfind(b')')
    if i<0 or raw[i+1:].strip():raise ValueError('Unexpected PCB ending')
    data=raw[:i]+('\n'+'\n'.join(parts)+'\n').encode('utf-8')+raw[i:]
    after=load_board(target,_snapshot=(data,parse(data.decode('utf-8-sig'))))
    if before['fixed_sha256']!=after['fixed_sha256'] or before['zone_fill_sha256']!=after['zone_fill_sha256'] or set(after['objects'])!=set(before['objects'])|set(ids) or any(after['objects'][k]['fingerprint']!=v['fingerprint'] for k,v in before['objects'].items()):raise ValueError('Append-only preservation invariant failed')
    # Confirm actual parsed additions (not merely the intended strings).
    if {after['objects'][k]['net'] for k in ids}!=set(doc['allowed_nets']):raise ValueError('Appended net mismatch')
    with target.open('xb') as f:f.write(data)
    return {'added_ids':ids,'source_sha256':before['sha256'],'candidate_sha256':after['sha256'],'fixed_content_preserved':True,'existing_copper_preserved':True}


def design_members(project):
    project=Path(project);out={}
    ignored={'.git','.pcb-agent-evidence','release','review','evidence','__pycache__','.venv','.agents'}
    suffixes={'.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_dru','.kicad_sym','.kicad_mod','.kicad_wks'}
    for p in project.rglob('*'):
        rel=p.relative_to(project)
        if set(rel.parts)&ignored:continue
        if p.is_symlink():raise ValueError('Symlink in project copy scope')
        if p.is_file() and (p.suffix in suffixes or p.name in ('sym-lib-table','fp-lib-table')):out[rel.as_posix()]=sha(p)
    return out


def native_drc(cli,board,report):
    command=[cli,'pcb','drc','--format','json','--severity-all','--schematic-parity','--exit-code-violations','-o',str(report),str(board)]
    run=subprocess.run(command,capture_output=True,text=True,timeout=240)
    if run.returncode not in (0,5) or not report.is_file():raise RuntimeError('Native DRC did not execute: '+run.stderr[-1000:])
    raw=json.loads(report.read_text(encoding='utf-8')); issues(raw)
    if run.returncode==0 and any(raw.get(k) for k in ('violations','unconnected_items','schematic_parity')):raise ValueError('Inconsistent native exit code')
    return {'exit_code':run.returncode,'raw':raw,'command':command,'report_sha256':sha(report)}


def issues(raw):
    result=Counter()
    for key in ('violations','unconnected_items','schematic_parity'):
        items=raw.get(key,[]) if key=='schematic_parity' else raw.get(key)
        if not isinstance(items,list):raise ValueError('Unexpected native report schema: '+key)
        for row in items:
            if not isinstance(row,dict) or not row.get('type'):raise ValueError('Invalid DRC issue')
            result[(key,json.dumps(row,sort_keys=True,ensure_ascii=False,allow_nan=False))]+=1
    return result


def stage(project,destination,doc,candidate,cli='kicad-cli',execute=False,inspector=None,scope_check=None):
    project=resolve_path(project);dest=resolve_path(destination);src=resolve_path(doc['source_board'])
    if doc.get('mode')!='NATIVE_EXPERIMENT' or not project.is_dir() or src.parent!=project or src.suffix!='.kicad_pcb' or src.is_symlink():raise ValueError('Native reviewed model and root board required')
    if dest.exists() or project==dest or project in dest.parents or dest in project.parents:raise ValueError('New independent destination required')
    if (project/'REJECTED_CANDIDATE.txt').exists():raise ValueError('Cannot stage from quarantine')
    if sha(src)!=doc['source_sha256']:raise ValueError('Source changed')
    if doc.get('signed_scope') and scope_check is None:raise ValueError('Signed model requires RC3 scope revalidation')
    screen=verify(doc,candidate);files=design_members(project)
    if not all(src.with_suffix(x).name in files for x in ('.kicad_pcb','.kicad_sch','.kicad_pro')):raise ValueError('Complete matching project companions required')
    if not execute:return {'status':'DRY_RUN_QUARANTINE_ONLY','source_sha256':sha(src),'geometry_screen':screen,'files_to_copy':sorted(files),'approval':False}
    exe=shutil.which(cli)
    if not exe:raise RuntimeError('Native KiCad CLI required before any copy')
    version=subprocess.run([exe,'version'],capture_output=True,text=True,timeout=30)
    if version.returncode or not version.stdout.strip():raise RuntimeError('Native CLI version unavailable')
    if inspector is None:raise ValueError('Fresh native geometry extractor required')
    fresh=inspector(src)
    rebuilt=prepare(fresh,doc['review_spec'])
    if scope_check is not None:rebuilt=scope_check(rebuilt)
    if digest(rebuilt)!=digest(doc):raise ValueError('Reviewed geometry differs from fresh native extraction')
    if design_members(project)!=files:raise ValueError('Source changed during preparation')
    dest.mkdir(parents=True,exist_ok=False);marker=dest/'REJECTED_CANDIDATE.txt';marker.write_text('V3.8 EXPERIMENTAL QUARANTINE. Never approve or fabricate from this directory.\n',encoding='utf-8')
    review=dest/'review';review.mkdir();copied=dest/src.name
    try:
        for rel,h in files.items():
            p=dest/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(project/rel,p)
            if sha(p)!=h:raise ValueError('Copy hash mismatch')
        baseline=native_drc(exe,copied,review/'baseline.json')
        if design_members(dest)!=files:raise ValueError('Native baseline modified design input')
        temporary=review/'appended.kicad_pcb';append=append_copper(copied,temporary,doc,candidate)
        temporary.replace(copied);after=native_drc(exe,copied,review/'candidate.json')
        expected=dict(files);expected[src.name]=append['candidate_sha256']
        if design_members(dest)!=expected or design_members(project)!=files:raise ValueError('Design changed outside allowed append')
        extra=issues(after['raw'])-issues(baseline['raw']);remaining=sum(issues(after['raw']).values())
        status='QUARANTINED_DRC_REGRESSION' if extra else 'QUARANTINED_NATIVE_CLEAN' if remaining==0 and after['exit_code']==0 else 'QUARANTINED_REVIEW_REQUIRED'
        result={'schema':'kicad-v38-quarantine-report-1','status':status,'native_cli':str(exe),'native_version':version.stdout.strip(),'native_cli_sha256':sha(exe),'source_tree_sha256':files,'source_unchanged':True,'geometry_screen':screen,'append':append,'new_issue_count':sum(extra.values()),'remaining_issue_count':remaining,'baseline_report_sha256':baseline['report_sha256'],'candidate_report_sha256':after['report_sha256'],'candidate_board':str(copied),'approval':False,'release_allowed':False,'note':'Quarantine marker is intentionally permanent; separate signed workflow needed for production.'}
        (review/'transaction.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');return result
    except BaseException:
        # Never remove marker, never move anything into source project.
        raise


def audit_external(before,after,allowed_nets,allowed_layers):
    """Screen a manually imported external candidate; no SES parsing or approval."""
    a=load_board(before);b=load_board(after);old=a['objects'];new=b['objects'];reasons=[]
    if a['fixed_sha256']!=b['fixed_sha256'] or a['zone_fill_sha256']!=b['zone_fill_sha256']:reasons.append('Fixed board/zone fill changed')
    if any(k not in new or new[k]['fingerprint']!=v['fingerprint'] for k,v in old.items()):reasons.append('Existing copper changed')
    added=sorted(set(new)-set(old))
    if not added:reasons.append('No additions')
    def occupied_layers(o):
        if o['kind']!='via':return [o['layer']]
        lo,hi=sorted(b['layers'].index(x) for x in o['span']);return b['layers'][lo:hi+1]
    if any(new[k]['net'] not in allowed_nets or not set(occupied_layers(new[k]))<=set(allowed_layers) for k in added):reasons.append('Addition outside authorized net/layer scope')
    return {'status':'BLOCKED_SCOPE' if reasons else 'ADDITIVE_SCOPE_SCREEN_ONLY','reasons':reasons,'added_ids':added,'source_sha256':a['sha256'],'candidate_sha256':b['sha256'],'native_drc_required':True,'approval':False}
