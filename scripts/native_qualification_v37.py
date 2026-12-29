#!/usr/bin/env python3
"""Isolated, explicit positive/negative native rule qualification runner.
Requires reviewer-supplied KiCad fixture projects. Never enables compiler targets.
"""
import argparse,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from constraint_compiler.compiler import FIELDS,compile_profile
REQUIRED=FIELDS|{'netclass_scope','layer_scope'}

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def fixtures(manifest,partial=False):
    d=load(manifest);base=Path(manifest).resolve().parent
    if d.get('schema')!='v37-native-qualification-1':raise ValueError('Invalid qualification manifest')
    rows=d['cases'];keys=[(r['feature'],r['polarity']) for r in rows]
    features={k[0] for k in keys}
    if not features or not features<=REQUIRED or len(keys)!=len(set(keys)) or set(keys)!={(f,p) for f in features for p in ('positive','negative')} or (not partial and features!=REQUIRED):raise ValueError('Exactly one positive and negative fixture required per feature')
    out=[]
    for r in rows:
        paths={}
        for field in ('board','project','profile'):
            p=(base/r[field]).resolve(strict=True)
            if not p.is_relative_to(base) or not p.is_file():raise ValueError('Fixture must be contained in manifest directory')
            paths[field]=p
        if paths['board'].suffix!='.kicad_pcb' or paths['project'].suffix!='.kicad_pro':raise ValueError('Board and project required')
        if not isinstance(r.get('violation_type'),str) or not r['violation_type'] or not isinstance(r.get('rule_marker'),str) or not r['rule_marker']:raise ValueError('Expected violation type and unique rule marker required')
        out.append((r,paths))
    pairs={}
    for case,paths in out:pairs.setdefault(case['feature'],{})[case['polarity']]=(case,paths)
    for feature,pair in pairs.items():
        pos,pp=pair['positive'];neg,np=pair['negative']
        if any(pos[k]!=neg[k] for k in ('violation_type','rule_marker')) or sha(pp['profile'])!=sha(np['profile']) or sha(pp['board'])==sha(np['board']):raise ValueError('Mismatched control pair '+feature)
    return out

def check_report(report,case):
    rows=report['violations'];unconnected=report['unconnected_items']
    if not isinstance(rows,list) or not isinstance(unconnected,list):raise ValueError('Invalid DRC report')
    matched=[r for r in rows if r.get('type')==case['violation_type'] and case['rule_marker'] in json.dumps(r,ensure_ascii=False)]
    # Negative control must name intended custom rule, not merely any unrelated DRC error.
    return {'matched':len(matched),'violations':len(rows),'unconnected':len(unconnected),'control_matches':bool(matched)==(case['polarity']=='negative')}

def run(manifest,cli='kicad-cli',partial=False):
    cases=fixtures(manifest,partial);exe=shutil.which(cli)
    if not exe:return {'status':'NOT_TESTED','reason':'kicad-cli unavailable','compiler_10':'BLOCKED','cases':len(cases)}
    version=subprocess.run([exe,'version'],capture_output=True,encoding='utf-8',errors='replace',timeout=20)
    v=version.stdout.strip()
    if version.returncode or not v.startswith('10.'):return {'status':'NOT_TESTED','reason':'Requires KiCad 10 CLI','version':v,'compiler_10':'BLOCKED'}
    results=[]
    for case,paths in cases:
        hashes={k:sha(p) for k,p in paths.items()};rec={'feature':case['feature'],'polarity':case['polarity'],'source_sha256':hashes}
        try:
            profile=load(paths['profile']);profile['kicad_major']=9
            baseline,_=compile_profile(profile)
            profile['kicad_major']=10
            rules,_=compile_profile(profile)
            if rules!=baseline:raise ValueError('KiCad 10 candidate differs from qualified KiCad 9 syntax')
            if case['rule_marker'] not in rules:raise ValueError('Expected custom rule marker absent in compiler output')
            with tempfile.TemporaryDirectory(prefix='v37-qual-') as td:
                dst=Path(td);board=dst/'fixture.kicad_pcb';project=dst/'fixture.kicad_pro';dru=dst/'fixture.kicad_dru';out=dst/'drc.json'
                shutil.copyfile(paths['board'],board);shutil.copyfile(paths['project'],project);dru.write_text(rules,encoding='utf-8')
                rec['candidate_dru_sha256']=sha(dru)
                p=subprocess.run([exe,'pcb','drc','--severity-all','--format','json','--exit-code-violations','-o',str(out),str(board)],capture_output=True,encoding='utf-8',errors='replace',timeout=120)
                rec.update(exit=p.returncode,stdout=p.stdout[-2000:],stderr=p.stderr[-2000:]);raw=load(out);rec.update(check_report(raw,case));rec['report_sha256']=sha(out);rec['raw_drc']=raw;rec['candidate_dru']=rules
                rec['status']='CONTROL_MATCH' if p.returncode in (0,5) and rec['control_matches'] else 'FAIL'
        except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as e:rec.update(status='FAIL_OR_TIMEOUT',error=str(e))
        if any(sha(p)!=hashes[k] for k,p in paths.items()):rec['status']='SOURCE_CHANGED'
        results.append(rec)
    return {'schema':'v37-native-qualification-report-1','status':('PARTIAL_CONTROLS_MATCH_REVIEW_REQUIRED' if partial else 'CONTROLS_MATCH_REVIEW_REQUIRED') if all(x['status']=='CONTROL_MATCH' for x in results) else 'FAIL','compiler_10':'CANDIDATE_ENABLED_NATIVE_PROJECT_VALIDATION_REQUIRED','version':v,'cli_sha256':sha(exe),'manifest_sha256':sha(manifest),'checks':results,'caveat':'Native positive/negative controls only; review fixture semantics, scope, compiler version and report details. No automatic compiler enablement.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest');p.add_argument('--kicad-cli',default='kicad-cli');p.add_argument('--partial',action='store_true');p.add_argument('-o',required=True);a=p.parse_args();r=run(a.manifest,a.kicad_cli,a.partial)
    out=Path(a.o);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2);f.write('\n')
    print(r['status']);return 0 if r['status'] in ('CONTROLS_MATCH_REVIEW_REQUIRED','PARTIAL_CONTROLS_MATCH_REVIEW_REQUIRED') else 2
if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired) as e:print('ERROR:',e,file=sys.stderr);raise SystemExit(2)
