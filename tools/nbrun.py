"""Tiny notebook builder/executor (no Jupyter needed in this environment).
Cells: ("md", text) | ("code", src) | ("ans", template)  -- 'ans' is a markdown cell whose {expressions} are filled
from the notebook namespace AFTER the previous code ran, so every number in an answer is traceable to a cell."""
import ast, base64, contextlib, io, json, sys, traceback
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

def _src_lines(s): 
    lines = s.strip("\n").split("\n"); return [l + "\n" for l in lines[:-1]] + [lines[-1]]

def run(cells, out_path, ns=None):
    ns = ns if ns is not None else {}
    nb_cells, count = [], 0
    for kind, text in cells:
        if kind == "md":
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": _src_lines(text)}); continue
        if kind == "ans":
            filled = eval("f" + repr(text), ns)
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": _src_lines(filled)}); continue
        count += 1; outputs = []; buf = io.StringIO()
        tree = ast.parse(text); last = None
        if tree.body and isinstance(tree.body[-1], ast.Expr):
            last = ast.Expression(tree.body.pop().value)
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(tree, "<cell>", "exec"), ns)
                val = eval(compile(last, "<cell>", "eval"), ns) if last is not None else None
        except Exception:
            traceback.print_exc(); print("FAILED CELL:\n", text[:600]); raise
        if buf.getvalue():
            outputs.append({"output_type": "stream", "name": "stdout", "text": _src_lines(buf.getvalue())})
        if val is not None:
            data = {"text/plain": _src_lines(repr(val) if not isinstance(val, (pd.DataFrame, pd.Series)) else val.to_string())}
            if isinstance(val, pd.DataFrame): data["text/html"] = _src_lines(val.to_html(max_rows=60))
            outputs.append({"output_type": "execute_result", "metadata": {}, "execution_count": count, "data": data})
        for num in plt.get_fignums():
            fig = plt.figure(num); b = io.BytesIO(); fig.savefig(b, format="png", dpi=110, bbox_inches="tight")
            outputs.append({"output_type": "display_data", "metadata": {}, "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
            name = ns.get("_figname")
            if name: fig.savefig(f"figures/{name}.png", dpi=130, bbox_inches="tight"); ns["_figname"] = None
        plt.close("all")
        nb_cells.append({"cell_type": "code", "metadata": {}, "execution_count": count, "source": _src_lines(text), "outputs": outputs})
    nb = {"cells": nb_cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
          "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    json.dump(nb, open(out_path, "w"), ensure_ascii=False, indent=1)
    return ns
