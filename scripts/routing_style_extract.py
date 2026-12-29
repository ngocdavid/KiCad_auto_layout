#!/usr/bin/env python3
"""Alias for read-only routing inventory; observations are not an approved profile."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sys
from routing_quality_check import main
if __name__=='__main__':sys.exit(main(['inventory',*sys.argv[1:]]))
