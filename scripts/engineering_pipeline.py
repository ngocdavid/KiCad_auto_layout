#!/usr/bin/env python3
"""Read-only candidate checks with JSONL telemetry; not an approval or autorouter."""
import argparse,hashlib,json,sys,time,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(board,style,engineering,out_dir,netlist=None,project_id='project',candidate_id='candidate',agent_id='reviewer',stage='3'):
    out=Path(out_dir).resolve();out.mkdir(parents=True,exist_ok=False); log=out/'telemetry.jsonl'; run_id=str(uuid.uuid4()); board=Path(board).resolve();style=Path(style).resolve();engineering=Path(engineering).resolve()
    hashes={'board':hashlib.sha256(board.read_bytes()).hexdigest(),'style':hashlib.sha256(style.read_bytes()).hexdigest(),'engineering':hashlib.sha256(engineering.read_bytes()).hexdigest()}
    if netlist:hashes['netlist']=hashlib.sha256(Path(netlist).read_bytes()).hexdigest()
    tasks=[('routing_quality',[sys.executable,str(ROOT/'scripts/routing_quality_check.py'),'audit',str(board),'--profile',str(style),'-o',str(out/'routing_quality.json'),'--gate']),('engineering',[sys.executable,str(ROOT/'scripts/engineering_audit.py'),str(board),'--profile',str(engineering),'-o',str(out/'engineering.json')]+(['--netlist',str(Path(netlist).resolve())] if netlist else []))]
    rcodes=[]
    with log.open('x', encoding='utf-8') as f:
        for name,cmd in tasks:
            start=time.monotonic();r=subprocess.run(cmd,capture_output=True,text=True,timeout=300);rcodes.append(r.returncode)
            report=out/(name+'.json'); entry={'schema':'engineering-telemetry-3.4','run_id':run_id,'project_id':project_id,'candidate_id':candidate_id,'agent_id':agent_id,'stage':stage,'tool':name,'returncode':r.returncode,'duration_sec':round(time.monotonic()-start,6),'input_hashes':hashes,'report_sha256':hashlib.sha256(report.read_bytes()).hexdigest() if report.is_file() else None,'stdout':r.stdout[-2000:],'stderr':r.stderr[-2000:]}
            f.write(json.dumps(entry)+'\n');f.flush()
    result={'schema':'engineering-pipeline-3.4','run_id':run_id,'status':'BLOCKED' if any(rcodes) else 'REVIEW_REQUIRED','native_validation':'NOT_RUN','input_hashes':hashes,'returncodes':rcodes}
    inputs={'board':board,'style':style,'engineering':engineering}
    if netlist:inputs['netlist']=Path(netlist)
    if any(hashlib.sha256(p.read_bytes()).hexdigest()!=hashes[k] for k,p in inputs.items()):result['status']='BLOCKED';result['reason']='Input design/profile/netlist changed during audit'
    (out/'pipeline_summary.json').write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8');return result
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('board');a.add_argument('--style',required=True);a.add_argument('--engineering',required=True);a.add_argument('--out-dir',required=True);a.add_argument('--netlist');a.add_argument('--project-id',default='project');a.add_argument('--candidate-id',default='candidate');a.add_argument('--agent-id',default='reviewer');a.add_argument('--stage',choices=['3','4','5'],default='3');z=a.parse_args()
    try:
        r=run(z.board,z.style,z.engineering,z.out_dir,z.netlist,z.project_id,z.candidate_id,z.agent_id,z.stage);print(r['status']);sys.exit(2 if r['status']=='BLOCKED' else 0)
    except (ValueError,KeyError,TypeError,OSError,subprocess.TimeoutExpired) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
