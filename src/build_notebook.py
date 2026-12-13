"""Membangun MLBB_M6_M7_Data_Wrangling_Final_Project.ipynb dari src/notebook_source.py lalu mengeksekusinya.

Jalankan dari folder root proyek:  python src/build_notebook.py
"""
import os
import re
import sys

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "notebook_source.py")
OUT = os.path.join(ROOT, "MLBB_M6_M7_Data_Wrangling_Final_Project.ipynb")


def parse_cells(text):
    cells = []
    for chunk in re.split(r"^# %%", text, flags=re.M)[1:]:
        header, _, body = chunk.partition("\n")
        if header.strip() == "[markdown]":
            lines = [ln[2:] if ln.startswith("# ") else ln.lstrip("#") for ln in body.strip("\n").splitlines()]
            cells.append(nbformat.v4.new_markdown_cell("\n".join(lines).strip()))
        else:
            cells.append(nbformat.v4.new_code_cell(body.strip("\n")))
    return cells


def main():
    with open(SRC, encoding="utf-8") as f:
        nb = nbformat.v4.new_notebook(cells=parse_cells(f.read()))
    nb.metadata["kernelspec"] = {"display_name": "Python 3 (ipykernel)", "language": "python", "name": "python3"}
    nb.metadata["language_info"] = {"name": "python"}
    if "--no-exec" not in sys.argv:
        ExecutePreprocessor(timeout=600, kernel_name="python3").preprocess(nb, {"metadata": {"path": ROOT}})
    with open(OUT, "w", encoding="utf-8") as f:
        nbformat.write(nb, f)
    print("Notebook ditulis:", OUT)


if __name__ == "__main__":
    main()
