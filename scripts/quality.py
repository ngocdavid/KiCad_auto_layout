#!/usr/bin/env python3
"""Headless-first track metrics; optional bounded native comparison, not a sign-off check."""
import argparse,json,sys
from pathlib import Path

def _metrics_native(board):
    import pcbnew as pcb
    b=pcb.LoadBoard(str(board));length=0;vias=0;segments=0
    if b is None:raise ValueError('Cannot load board')
    for item in b.GetTracks():
        if isinstance(item,pcb.PCB_VIA):vias+=1
        elif isinstance(item,pcb.PCB_TRACK):
            length+=pcb.ToMM(item.GetLength());segments+=1
    return {'board':str(board),'track_length_mm':round(length,3),'track_segments':segments,'vias':vias,'caveat':'Metrics only; native DRC required.'}
def main():
    p=argparse.ArgumentParser();p.add_argument('board');p.add_argument('-o','--output',required=True);p.add_argument('--backend',choices=['headless','native','ipc'],default='headless');p.add_argument('--ipc-socket',help='Optional KiCad IPC socket URI for --backend ipc');a=p.parse_args()
    if Path(a.board).resolve()==Path(a.output).resolve():p.error('Refusing to overwrite source board')
    if a.backend=='headless':
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from board_model import read,metrics
        res=metrics(read(a.board))
    elif a.backend=='ipc':
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from board_model.ipc_adapter import metrics_ipc
        res=metrics_ipc(expected_board=a.board,socket_path=a.ipc_socket)
    else:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from native_worker import invoke
        res=invoke('quality','_metrics_native',(a.board,))
    out=Path(a.output)
    if out.suffix.lower()!='.json':p.error('Output must be a new JSON report')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f:json.dump(res,f,indent=2);f.write('\n')
    print(json.dumps(res,indent=2))
    if res.get('status')=='UNKNOWN':sys.exit(2)
if __name__=='__main__':
    try:main()
    except Exception as exc:print('ERROR:',exc,file=sys.stderr);sys.exit(2)
