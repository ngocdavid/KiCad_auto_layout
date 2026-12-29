#!/usr/bin/env python3
"""Deprecated compatibility only; delegate to the one validated pipeline."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from route import run as _run

def run(payload):
    return _run(payload)

if __name__=='__main__':
    from route import main
    main()
