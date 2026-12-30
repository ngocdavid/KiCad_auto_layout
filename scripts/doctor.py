#!/usr/bin/env python3
"""Environment diagnostic. Discovery is not qualification; no signing or board changes."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]
import argparse,importlib.metadata,json,os,platform,sys
from pathlib import Path
from native_worker import invoke,timeout_seconds
from kicad_capabilities import probe
from board_model.ipc_adapter import probe_ipc

def _pcbnew_probe_native():
    import pcbnew as p
    return {'status':'AVAILABLE','version':str(p.GetBuildVersion()) if hasattr(p,'GetBuildVersion') else 'UNKNOWN',
            'courtyard_cache_api':hasattr(getattr(p,'FOOTPRINT',object),'BuildCourtyardCaches'),
            'load_board_api':callable(getattr(p,'LoadBoard',None)),'native_validation':'NOT_RUN'}

def diagnose(cli='kicad-cli',interpreter=None):
    try:
        import cryptography
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        key=Ed25519PrivateKey.generate();key.public_key().verify(key.sign(b'doctor-self-test'),b'doctor-self-test')
        crypto={'status':'AVAILABLE','version':cryptography.__version__}
    except Exception as e:crypto={'status':'UNAVAILABLE','reason':str(e)}
    info={'python':sys.version.split()[0],'python_executable':sys.executable,'platform':platform.platform(),'core_python_supported':sys.version_info>=(3,10),'cryptography':crypto,'native_timeout_seconds':timeout_seconds(),'kicad':probe(cli),'native_interpreter':interpreter or os.environ.get('PCB_AGENT_KICAD_PYTHON') or sys.executable,'compiler_targets':[8,9,10],'compiler_10':'CANDIDATE_ENABLED_NATIVE_PROJECT_VALIDATION_REQUIRED','native_integration':'NOT_RUN'}
    try:info['pcbnew']=invoke('doctor','_pcbnew_probe_native',timeout=min(20,timeout_seconds()),interpreter=interpreter)
    except (RuntimeError,OSError,ValueError) as e:info['pcbnew']={'status':'UNAVAILABLE_OR_FAILED','reason':str(e)}
    if (info['pcbnew']['status']!='AVAILABLE' and not interpreter and not os.environ.get('PCB_AGENT_KICAD_PYTHON') and sys.platform.startswith('linux') and sys.prefix!=sys.base_prefix and Path('/usr/bin/python3').is_file()):
        try:
            suggestion=invoke('doctor','_pcbnew_probe_native',timeout=min(20,timeout_seconds()),interpreter='/usr/bin/python3')
            if suggestion.get('status')=='AVAILABLE' and suggestion.get('load_board_api'):
                info['native_interpreter_suggestion']={'path':'/usr/bin/python3','probe':suggestion,'action':'Set PCB_AGENT_KICAD_PYTHON explicitly; no automatic fallback'}
        except (RuntimeError,OSError,ValueError):pass
    if info['pcbnew']['status']!='AVAILABLE' and 'native_interpreter_suggestion' not in info:
        info['native_interpreter_hint']='Set PCB_AGENT_KICAD_PYTHON to the verified KiCad Python interpreter (on Windows/macOS locate the bundled interpreter if available). Explicit selection is required.'
    info['ipc']=probe_ipc(timeout_ms=1500)
    info['core_ready']=info['core_python_supported'] and crypto['status']=='AVAILABLE'
    info['native_discovered']=info['kicad']['native_cli']=='AVAILABLE' and ((info['pcbnew']['status']=='AVAILABLE' and info['pcbnew'].get('load_board_api',False)) or info['ipc']['status'] in ('CONNECTED','NO_OPEN_BOARD'))
    return info

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kicad-cli',default='kicad-cli');p.add_argument('--kicad-python');p.add_argument('--require-native',action='store_true');p.add_argument('--probe-board');p.add_argument('-o','--output');a=p.parse_args()
    info=diagnose(a.kicad_cli,a.kicad_python)
    if a.probe_board:
        from native_smoke_v362 import run
        if a.output and Path(a.output).resolve()==Path(a.probe_board).resolve():p.error('Output aliases board')
        info['board_probe']=run(a.probe_board,a.kicad_cli,interpreter=a.kicad_python)
        info['native_integration']='SMOKE_VALIDATED' if info['board_probe']['validated'] else 'SMOKE_INCOMPLETE_OR_FAILED'
    text=json.dumps(info,indent=2,ensure_ascii=True)
    if a.output:Path(a.output).write_text(text+'\n',encoding='utf-8')
    print(text)
    return 0 if info['core_ready'] and (not a.require_native or info['native_discovered']) and (not a.probe_board or info['board_probe']['validated']) else 2
if __name__=='__main__':raise SystemExit(main())
