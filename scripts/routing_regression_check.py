#!/usr/bin/env python3
"""Alias for local ECO routing comparison."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sys
from routing_quality_check import main
if __name__=='__main__':sys.exit(main(['compare',*sys.argv[1:]]))
