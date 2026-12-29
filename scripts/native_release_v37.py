#!/usr/bin/env python3
"""Run the canonical V3.7 native qualification candidate suite, never unlock compiler."""
import argparse, hashlib, json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
import compiler_advanced_v37 as advanced
import native_qualification_v37 as qualification
from evidence_engine.lifecycle import policy_stamp
from board_model import read, metrics

SCHEMA='v37-native-release-report-1'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def inventory(directory):
    return {p.relative_to(directory).as_posix():sha(p) for p in sorted(directory.rglob('*')) if p.is_file()}

def strict_control(row,case):
    """Reject bogus metadata/marker-only false passes; advanced nets must connect."""
    if row.get('status')!='CONTROL_MATCH' or row.get('exit') not in (0,5):return False,'native execution or control did not match'
    raw=row.get('raw_drc')
    if not isinstance(raw,dict) or not isinstance(raw.get('violations'),list) or not isinstance(raw.get('unconnected_items'),list):return False,'missing native report'
    violations=raw['violations']; marker=case['rule_marker']; pattern=re.compile(r'(?<![\w])'+re.escape(marker)+r'(?![\w])')
    if any(not isinstance(v,dict) for v in violations):return False,'malformed violation'
    # Match rule identity only in diagnostic fields, never item names/UUIDs.
    target=[v for v in violations if v.get('type')==case['violation_type'] and any(pattern.search(str(v.get(k,''))) for k in ('description','rule','rule_name'))]
    matches=[v for v in target if not v.get('excluded',False) and v.get('severity')=='error']
    if (case['polarity']=='negative' and not matches) or (case['polarity']=='positive' and target):return False,'target rule/type, severity, exclusion or polarity mismatch'
    if matches and row['exit']!=5:return False,'negative violation without native violation exit'
    if any(v.get('type') in ('invalid_outline','item_on_disabled_layer','unresolved_variable','net_conflict','shorting_items','tracks_crossing') for v in violations):return False,'fixture structural/electrical fault'
    if case['feature'] in advanced.FEATURES and raw['unconnected_items']:return False,'advanced fixture not connected'
    return True,'expected control; other violations remain subject to human review'

def qualify(cli='kicad-cli'):
    start=time.monotonic();stamp=policy_stamp()
    files=['scripts/compiler_fixtures_v37.py','scripts/compiler_advanced_v37.py','scripts/native_qualification_v37.py','scripts/native_release_v37.py','constraint_compiler/compiler.py']
    source_hashes={f:sha(ROOT/f) for f in files}
    with tempfile.TemporaryDirectory(prefix='v37-native-release-') as td:
        directory=Path(td)/'controls';manifest=advanced.generate(directory);manifest_path=directory/'manifest.json'
        before=inventory(directory); cases=qualification.fixtures(manifest_path)
        # Validate generated input pair identity and parse board BEFORE native execution.
        for feature in qualification.REQUIRED:
            pair=[(c,p) for c,p in cases if c['feature']==feature]
            if sha(pair[0][1]['project'])!=sha(pair[1][1]['project']):raise ValueError('Project mismatch in '+feature)
        read_checks=[]
        for case,paths in cases:
            b=read(paths['board']); m=metrics(b)
            read_checks.append({'feature':case['feature'],'polarity':case['polarity'],'source_sha256':b['sha256'],'metrics':{k:m[k] for k in ('status','track_segments','track_length_mm','vias')},'pads':len(b['pad_records'])})
            if m['status']!='READ_VALIDATED':raise ValueError('Invalid synthetic geometry')
        exe=shutil.which(cli);exe_hash=sha(exe) if exe else None
        try:native=qualification.run(manifest_path,cli,partial=False)
        except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as exc:native={'status':'FAIL','error':str(exc),'compiler_10':'BLOCKED'}
        unchanged=before==inventory(directory) and source_hashes=={f:sha(ROOT/f) for f in files} and stamp==policy_stamp() and (exe is None or exe_hash==sha(exe))
        expected={(c['feature'],c['polarity']):c for c in manifest['cases']}
        rows=native.get('checks',[]);keys=[(r.get('feature'),r.get('polarity')) for r in rows];checks=[]
        for row,key in zip(rows,keys):
            c=expected.get(key);ok,reason=strict_control(row,c) if c else (False,'unexpected fixture')
            if c:
                paths=next(p for x,p in cases if x is c or (x['feature'],x['polarity'])==key)
                expected_hash={k:sha(p) for k,p in paths.items()}
                expected_dru=sha(paths['board'].parent/'candidate.kicad_dru')
                if row.get('source_sha256')!=expected_hash or row.get('candidate_dru_sha256')!=expected_dru:ok=False;reason='fixture or compiled DRU hash mismatch'
            checks.append({'feature':key[0],'polarity':key[1],'status':'CONTROL_MATCH_REVIEW_REQUIRED' if ok else 'FAIL','reason':reason})
        all_match=(native.get('status')=='CONTROLS_MATCH_REVIEW_REQUIRED' and len(keys)==26 and set(keys)==set(expected) and all(c['status']=='CONTROL_MATCH_REVIEW_REQUIRED' for c in checks) and native.get('manifest_sha256')==before['manifest.json'] and native.get('cli_sha256')==exe_hash and unchanged)
        status='READY_FOR_HUMAN_NATIVE_REVIEW' if all_match else 'NOT_TESTED' if native.get('status')=='NOT_TESTED' and unchanged else 'BLOCKED'
        return {'schema':SCHEMA,'status':status,'compiler_10':'CANDIDATE_ENABLED_NATIVE_PROJECT_VALIDATION_REQUIRED','controls_expected':26,'controls_matched':sum(c['status']=='CONTROL_MATCH_REVIEW_REQUIRED' for c in checks),'policy_stamp':stamp,'qualification_code_sha256':source_hashes,'fixture_files_sha256':before,'input_integrity':unchanged,'read_checks':read_checks,'strict_checks':checks,'native':native,'platform':sys.platform,'python':sys.version,'seconds':round(time.monotonic()-start,3),'limitations':'Target 10 candidate syntax must be byte-identical to target 9. Native qualification is not project approval or board certification. Human review must confirm geometry, rule semantics, scope, actual native version and raw diagnostics.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kicad-cli',default='kicad-cli');p.add_argument('-o',required=True);a=p.parse_args();out=Path(a.o)
    if out.exists():raise FileExistsError(out)
    report=qualify(a.kicad_cli);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
    print(report['status']);return 0 if report['status']=='READY_FOR_HUMAN_NATIVE_REVIEW' else 2
if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired) as e:print('ERROR:',e,file=sys.stderr);raise SystemExit(2)
