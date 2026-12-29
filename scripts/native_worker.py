"""Bounded, isolated SWIG calls. All native objects remain inside the worker.

No arbitrary import or eval from request. Results are JSON, never pickle.
The timeout covers entire worker execution, including any native DRC it invokes.
"""
import hashlib,importlib,json,math,os,signal,subprocess,sys,tempfile,time,traceback
from pathlib import Path
# Package root must precede scripts/ (layout_v38 CLI shadows the package).
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]

_ALLOWED={
 'placement_geometry_export':{'_export_native'},
 'board_io':{'_export_native','_apply_native'},
 'extract_board':{'_inspect_native'},
 'candidate_import_core':{'_apply_native'},
 'routing_board':{'_prepare_native'},
 'quality':{'_metrics_native'},
 'doctor':{'_pcbnew_probe_native'},
 'layout_native_v38':{'_inspect_native_v38'},
}

def timeout_seconds():
    value=float(os.environ.get('PCB_AGENT_NATIVE_TIMEOUT','900'))
    if not math.isfinite(value) or value<=0 or value>3600:
        raise ValueError('PCB_AGENT_NATIVE_TIMEOUT must be >0 and <=3600 seconds')
    return value

def _terminate(p):
    if os.name=='nt':
        # Best-effort process-tree cleanup; direct process kill is mandatory.
        try:subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
        except (OSError,subprocess.TimeoutExpired):pass
        if p.poll() is None:p.kill()
    else:
        try:os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError:pass
    p.wait(timeout=10)

def _tail(log, limit):
    with log.open('rb') as f:
        f.seek(max(0,log.stat().st_size-limit))
        return f.read(limit).decode('utf-8',errors='replace')

def _diagnostic(module, operation, status, started, exe, log, **details):
    # Logs are opt-in; avoid writing into an approved project by default.
    record={'module':module,'operation':operation,'status':status,
            'elapsed_seconds':round(time.monotonic()-started,3),'interpreter':str(exe),
            'log_tail':_tail(log,16000),**details}
    directory=os.environ.get('PCB_AGENT_NATIVE_LOG_DIR')
    if directory:
        try:
            folder=Path(directory);folder.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=folder,prefix='native-',suffix='.json',delete=False) as f:
                json.dump(record,f,indent=2,ensure_ascii=False)
            record['diagnostic_path']=f.name
        except OSError as exc:record['diagnostic_error']=str(exc)
    return record

def invoke(module,operation,args=(),kwargs=None,timeout=None,interpreter=None):
    if operation not in _ALLOWED.get(module,set()):raise ValueError('Unsupported native operation')
    limit=timeout_seconds() if timeout is None else float(timeout)
    if not math.isfinite(limit) or not 0<limit<=3600:raise ValueError('Invalid native timeout')
    def convert(v):
        if isinstance(v,Path):return str(v)
        raise TypeError('Unsupported native argument '+type(v).__name__)
    with tempfile.TemporaryDirectory(prefix='pcb-agent-native-') as td:
        req=Path(td)/'request.json';result=Path(td)/'result.json';log=Path(td)/'worker.log'
        req.write_text(json.dumps({'module':module,'operation':operation,'args':args,'kwargs':kwargs or {}},default=convert),encoding='utf-8')
        exe=interpreter or os.environ.get('PCB_AGENT_KICAD_PYTHON') or sys.executable
        cmd=[exe,str(Path(__file__).resolve()),str(req),str(result)]
        started=time.monotonic()
        source={}
        # Capture a PCB input fingerprint when the first argument is a board path.
        if args and isinstance(args[0],(str,Path)):
            first=Path(args[0])
            if first.suffix=='.kicad_pcb' and first.is_file():
                source={'source_board':str(first.resolve()),'source_sha256':hashlib.sha256(first.read_bytes()).hexdigest()}
        with log.open('wb') as stream:
            p=subprocess.Popen(cmd,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                               start_new_session=os.name!='nt',creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name=='nt' else 0)
            try:p.wait(timeout=limit)
            except BaseException as exc:
                _terminate(p)
                if isinstance(exc,subprocess.TimeoutExpired):
                    d=_diagnostic(module,operation,'TIMEOUT',started,exe,log,timeout_seconds=limit,exit_code=p.returncode,**source)
                    raise RuntimeError(f'NATIVE_TIMEOUT: {module}.{operation} exceeded {limit:g}s; candidate not accepted; {json.dumps(d)}') from exc
                raise
        diagnostic=_tail(log,4000)
        try:
            if p.returncode!=0 or not result.is_file():raise ValueError(f'exit {p.returncode}: {diagnostic}')
            payload=json.loads(result.read_text(encoding='utf-8'))
            if payload.get('status')!='OK' or 'result' not in payload:raise ValueError(str(payload.get('error','missing result'))+' '+str(payload.get('traceback','')))
        except (ValueError,TypeError,AttributeError,OSError) as exc:
            d=_diagnostic(module,operation,'FAIL',started,exe,log,exit_code=p.returncode,error=str(exc),**source)
            raise RuntimeError('NATIVE_FAILURE: '+str(exc)+'; '+json.dumps(d)) from exc
        return payload['result']

def output_call(module,operation,args,output,kwargs=None,interpreter=None):
    """Only publish a complete file after successful worker return. Same suffix for KiCad."""
    out=Path(output).absolute();out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.pcb-native-',dir=out.parent) as td:
        staged=Path(td)/out.name
        value=invoke(module,operation,(*args,str(staged)),kwargs,interpreter=interpreter)
        if not staged.is_file() or not staged.stat().st_size:raise RuntimeError('Native worker did not create output')
        os.replace(staged,out)
        return value

def main():
    req=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'));dest=Path(sys.argv[2])
    mod,op=req['module'],req['operation']
    if op not in _ALLOWED.get(mod,set()):raise ValueError('Unsupported native operation')
    try:
        # Default: retain assertions and rely on correct API plus timeout.
        # Explicit diagnostic-only opt-in; never enable silently.
        if os.environ.get('PCB_AGENT_NATIVE_DISABLE_ASSERTS')=='1':
            if (mod,op) not in {('extract_board','_inspect_native'),('placement_geometry_export','_export_native'),('quality','_metrics_native'),('doctor','_pcbnew_probe_native')}:
                raise ValueError('Assertion suppression is restricted to read-only diagnostic operations')
            import pcbnew, wx
            wx.DisableAsserts()
            print('WARNING: wx assertions disabled for diagnostic run only',flush=True)
        value=getattr(importlib.import_module(mod),op)(*req['args'],**req['kwargs'])
        if os.environ.get('PCB_AGENT_NATIVE_DISABLE_ASSERTS')=='1':
            raise RuntimeError('DIAGNOSTIC_ONLY: assertion suppression enabled; output not accepted')
        payload={'status':'OK','result':value}
    except Exception as e:payload={'status':'ERROR','error':str(e),'traceback':traceback.format_exc()}
    dest.write_text(json.dumps(payload,allow_nan=False),encoding='utf-8')
if __name__=='__main__':
    if len(sys.argv)==2 and sys.argv[1] in ('-h','--help'):
        print('Internal native worker: native_worker.py REQUEST.json RESULT.json (normally invoked by Skill).')
    elif len(sys.argv)!=3:
        raise SystemExit('Expected REQUEST.json RESULT.json')
    else:main()
