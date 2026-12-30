"""Canonical relative paths for portable evidence; never normalize signed JSON in place."""
from pathlib import Path, PurePosixPath, PureWindowsPath

def validate_relative(name):
    if not isinstance(name,str) or not name or '\\' in name or '\x00' in name:
        raise ValueError('Invalid relative POSIX path')
    parts=name.split('/')
    if any(x in ('','.','..') or ':' in x for x in parts) or PureWindowsPath(name).drive:
        raise ValueError('Noncanonical or unsafe relative path: '+name)
    reserved={'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}
    if any(part.endswith(('.', ' ')) or part.split('.')[0].upper() in reserved or any(ord(c)<32 or c in '<>"|?*' for c in part) for part in parts):
        raise ValueError('Path is not portable to Windows: '+name)
    return PurePosixPath(name)

def resolve_path(path):
    """Resolve existing ancestor symlinks and Windows 8.3 short names even for new leaf paths."""
    p=Path(path).absolute(); tail=[]
    while not p.exists() and p.parent!=p:
        tail.append(p.name); p=p.parent
    base=p.resolve()
    for part in reversed(tail): base=base/part
    return base

def relative_name(root, path):
    root_abs=Path(root).absolute(); resolved_root=resolve_path(root_abs); path=Path(path)
    # Lexical name preserves project membership; resolve separately to reject escape.
    absolute=path.absolute(); resolved_path=resolve_path(absolute)
    if not resolved_path.is_relative_to(resolved_root):
        raise ValueError('Path escapes project: '+str(path))
    if absolute.is_relative_to(resolved_root):
        name=absolute.relative_to(resolved_root).as_posix()
    elif absolute.is_relative_to(root_abs):
        name=absolute.relative_to(root_abs).as_posix()
    else:
        name=resolved_path.relative_to(resolved_root).as_posix()
    validate_relative(name)
    return name

def canonical_files(root, paths, digest):
    result={}; folded={}
    for p in paths:
        name=relative_name(root,p)
        parts=name.split('/')
        for count in range(1,len(parts)+1):
            prefix='/'.join(parts[:count]);key=prefix.casefold()
            if key in folded and folded[key]!=prefix:
                raise ValueError('Case-insensitive path collision: '+name)
            folded[key]=prefix
        result[name]=digest(p)
    return result
