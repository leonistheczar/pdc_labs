# Lab 09 launcher — runs OpenMP lab in lab09_openmp/
import runpy
import sys
from pathlib import Path

_lab09 = Path(__file__).resolve().parent / "lab09_openmp" / "lab09.py"
sys.argv[0] = str(_lab09)
runpy.run_path(str(_lab09), run_name="__main__")
