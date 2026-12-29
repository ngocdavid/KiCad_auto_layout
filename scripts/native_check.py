#!/usr/bin/env python3
"""Run KiCad ERC/DRC and emit verifiable, machine-readable stage evidence.

Intermediate BASELINE_ACCEPTED is *not* release approval. Source reports and
KiCad CLI version are retained beside summary. Report parsing fails closed.
"""
import argparse,subprocess,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'algorithms'))
from drc_diff import compare,violation_keys

def violations_for(kind,raw):
    if not isinstance(raw,dict):raise ValueError('Native report must be object')
    if kind=='ERC':
        if isinstance(raw.get('sheets'),list):
            violations=[]
            for sheet in raw['sheets']:
                if not isinstance(sheet,dict) or not isinstance(sheet.get('violations'),list):
                    raise ValueError('Unsupported ERC sheet violations schema')
                violations+=sheet['violations']
            return violations
        if isinstance(raw.get('violations'),list):return raw['violations']
        raise ValueError('Unrecognized KiCad ERC JSON structure')
    violation_keys(raw)
    return raw['violations']+raw.get('schematic_parity',[])

def review_template(raw):
    violation_keys(raw)
    return {'reviewed':False,'reviewer':'','remaining_unconnected':[
        {'key':json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')),
         'reason':'','net':''} for x in raw['unconnected_items']]}

def make_report(kind,cli_version,exit_code,raw,baseline=None,protected_review=None,input_sha256=None):
    violations=violations_for(kind,raw)
    unconnected=raw.get('unconnected_items',[])
    common={'kind':kind,'kicad_cli_version':cli_version,
            'exit_code':exit_code,'violations':len(violations),
            'source_report_sha256':hashlib.sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest()}
    if input_sha256:common['input_sha256']=input_sha256
    if kind=='ERC':
        if exit_code or violations:raise ValueError('ERC not clean')
        return {**common,'status':'PASS'}
    if baseline is None:
        if exit_code or violations or unconnected:raise ValueError('DRC final/strict pass requires zero violations and unconnected')
        return {**common,'status':'PASS','remaining_unconnected':[]}
    diff=compare(baseline,raw)
    if diff['status']!='NO_REGRESSION':raise ValueError('DRC regressed')
    if not isinstance(protected_review,dict) or protected_review.get('reviewed') is not True or not protected_review.get('reviewer'):
        raise ValueError('Intermediate baseline exception requires engineer review')
    normalized=sorted(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')) for x in unconnected)
    declared=protected_review.get('remaining_unconnected',[])
    # old string form is accepted for compatibility with previous reviewed records
    if declared and isinstance(declared[0],dict):
        if any(not d.get('reason') or not d.get('net') for d in declared):raise ValueError('Review rationale and net required')
        declared=[x.get('key') for x in declared]
    if sorted(declared)!=normalized:
        legacy=sorted(json.dumps(x,sort_keys=True) for x in unconnected)
        if sorted(declared)!=legacy:raise ValueError('Protected unconnected review does not match KiCad')
    return {**common,'status':'BASELINE_ACCEPTED','new_violations':0,
            'new_unconnected':0,'baseline_sha256':diff['baseline_sha256'],
            'remaining_unconnected':normalized,'protected_unconnected_reviewed':True,
            'reviewer':protected_review['reviewer']}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--kind',choices=['ERC','DRC'],required=True)
 p.add_argument('--input',type=Path,required=True)
 p.add_argument('--output',type=Path,required=True)
 p.add_argument('--baseline-json',type=Path)
 p.add_argument('--protected-review',type=Path)
 p.add_argument('--emit-review-template',type=Path)
 p.add_argument('--kicad-cli',default='kicad-cli')
 a=p.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True)
 version=subprocess.run([a.kicad_cli,'version'],capture_output=True,text=True,timeout=30)
 if version.returncode or not version.stdout.strip():raise RuntimeError('Unknown KiCad CLI version')
 from workflow import source_tree,tree_digest,sha
 def provenance():
  root=a.input.resolve().parent
  return {'input_sha256':sha(a.input),'source_tree_sha256':tree_digest(source_tree(root)),'project_rules_hashes':{p.name:sha(p) for p in sorted(list(root.glob('*.kicad_pro'))+list(root.glob('*.kicad_dru')))}}
 before=provenance()
 raw_path=a.output.with_name(a.output.stem+'.native.json')
 if a.output.exists() or raw_path.exists():raise ValueError('Use fresh output paths; stale native reports must never be reused')
 command=[a.kicad_cli,'sch' if a.kind=='ERC' else 'pcb','erc' if a.kind=='ERC' else 'drc',
          '--format','json','--severity-all','--exit-code-violations']
 if a.kind=='DRC':command.append('--schematic-parity')
 command+=['-o',str(raw_path),str(a.input)]
 result=subprocess.run(command,capture_output=True,text=True,timeout=300)
 if before!=provenance():raise ValueError('Design or project rules changed during native validation')
 if result.returncode not in (0,5) or not raw_path.exists():raise RuntimeError('Native check failed: '+result.stderr[-800:])
 raw=json.loads(raw_path.read_text(encoding='utf-8'))
 baseline=json.loads(a.baseline_json.read_text(encoding='utf-8')) if a.baseline_json else None
 review=json.loads(a.protected_review.read_text(encoding='utf-8')) if a.protected_review else None
 if a.emit_review_template:
  if a.kind!='DRC':raise ValueError('Review template is DRC-only')
  a.emit_review_template.parent.mkdir(parents=True,exist_ok=True)
  a.emit_review_template.write_text(json.dumps(review_template(raw),indent=2)+'\n', encoding='utf-8')
 report=make_report(a.kind,version.stdout.strip(),result.returncode,raw,baseline,review,
                    hashlib.sha256(a.input.read_bytes()).hexdigest())
 if a.kind=='DRC' and baseline is not None:
  base_dest=a.output.with_name(a.output.stem+'.baseline.json')
  base_dest.write_text(json.dumps(baseline,sort_keys=True,indent=2)+'\n', encoding='utf-8')
  report['baseline_report']=base_dest.name
  report['baseline_report_sha256']=hashlib.sha256(base_dest.read_bytes()).hexdigest()
 report.update(before)
 report['command']=command
 report['native_report']=raw_path.name
 report['native_report_sha256']=hashlib.sha256(raw_path.read_bytes()).hexdigest()
 a.output.write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')
 print(json.dumps({'status':report['status'],'summary':str(a.output)}))

if __name__=='__main__':
 try:main()
 except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
  print('ERROR:',exc,file=sys.stderr);sys.exit(2)
