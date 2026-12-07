import sys, os; sys.path.insert(0, os.getcwd())
from tools.nbrun import run
import importlib
parts = [importlib.import_module(m).CELLS for m in sys.argv[2:]]
cells = [c for p in parts for c in p]
os.makedirs("notebooks", exist_ok=True)
run(cells, sys.argv[1])
print("built", sys.argv[1], len(cells), "cells")
