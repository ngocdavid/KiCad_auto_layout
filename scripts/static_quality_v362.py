#!/usr/bin/env python3
"""Dependency-free syntax + unresolved global-name screen (not full Ruff)."""
import argparse, builtins, json, symtable
from pathlib import Path


def unresolved(source, name='<source>'):
    table=symtable.symtable(source,name,'exec')
    known=set(dir(builtins))|{'__file__','__name__','__package__','__spec__','__loader__','__cached__','__annotations__','__path__'}|{s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
    findings=[]
    def walk(scope):
        for s in scope.get_symbols():
            if s.is_global() and s.is_referenced() and s.get_name() not in known:
                findings.append({'file':name,'scope_line':scope.get_lineno(),'scope':scope.get_name(),'name':s.get_name()})
        for child in scope.get_children():walk(child)
    walk(table)
    return findings


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('root',nargs='?',default=str(Path(__file__).resolve().parents[1]));z=a.parse_args();root=Path(z.root)
    findings=[];n=0
    for p in sorted(root.rglob('*.py')):
        if any(x in {'.venv','venv','__pycache__','.git','build','dist'} for x in p.relative_to(root).parts):continue
        n+=1
        try:findings.extend(unresolved(p.read_text(encoding='utf-8'),p.relative_to(root).as_posix()))
        except (SyntaxError,UnicodeError) as exc:findings.append({'file':str(p),'error':str(exc)})
    print(json.dumps({'files':n,'findings':findings,'status':'FAIL' if findings or not n else 'PASS_SCREEN'},indent=2));return 1 if findings or not n else 0
if __name__=='__main__':raise SystemExit(main())
