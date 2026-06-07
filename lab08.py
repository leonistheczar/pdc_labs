# Lab 08 launcher — runs CORBA lab in lab08_corba/
import runpy
import sys
from pathlib import Path

_lab08 = Path(__file__).resolve().parent / "lab08_corba" / "lab08.py"
sys.argv[0] = str(_lab08)
runpy.run_path(str(_lab08), run_name="__main__")
