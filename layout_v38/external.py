"""Isolated Freerouting launcher; user-provided verified JAR, no SES import."""
import hashlib, shutil, subprocess, tempfile
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def freerouting(dsn,jar,expected_jar_sha256,output,timeout=600):
    dsn=Path(dsn).resolve();jar=Path(jar).resolve();out=Path(output).resolve()
    if dsn.suffix.lower()!='.dsn' or not dsn.is_file() or not jar.is_file() or out.suffix.lower()!='.ses' or out.exists() or out in (dsn,jar):raise ValueError('Existing DSN/JAR and a new SES path required')
    if type(timeout)!=int or not 1<=timeout<=3600:raise ValueError('Invalid external timeout')
    before=sha(dsn);jarhash=sha(jar)
    if jarhash!=expected_jar_sha256:raise ValueError('Unverified JAR hash')
    java=shutil.which('java')
    if not java:raise RuntimeError('Java unavailable')
    with tempfile.TemporaryDirectory(prefix='pcb-v38-freerouting-') as td:
        work=Path(td);local=work/'source.dsn';ses=work/'result.ses';j=work/'router.jar';shutil.copy2(dsn,local);shutil.copy2(jar,j)
        if sha(local)!=before or sha(j)!=jarhash:raise ValueError('External input changed during copy')
        r=subprocess.run([java,'-jar',str(j),'-de',str(local),'-do',str(ses)],cwd=work,capture_output=True,text=True,timeout=timeout)
        if r.returncode or not ses.is_file() or not ses.stat().st_size:raise RuntimeError('Freerouting did not generate SES: '+r.stderr[-2000:])
        data=ses.read_bytes()
        if not data.lstrip().startswith(b'(session'):raise ValueError('Unexpected SES header')
        if sha(dsn)!=before or sha(jar)!=jarhash or sha(local)!=before:raise ValueError('Input changed')
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as f:f.write(data)
    return {'status':'SES_PREVIEW_ONLY','dsn_sha256':before,'jar_sha256':jarhash,'ses_sha256':sha(out),'session':str(out),'import_allowed':False,'note':'Manual import to isolated copy, then scope/native/engineering review; not production autorouting.'}
