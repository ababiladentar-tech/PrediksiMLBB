"""Mengemas berkas submission sesuai panduan BAB III poin 4-5 (NoKelompok_NIM1_NIM2_NIM3.zip)."""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP_NAME = "5_25031554100_25031554137_25031554277.zip"
INCLUDE_DIRS = ["raw_data", "clean_data", "figures", "src"]
INCLUDE_FILES = ["MLBB_M6_M7_Data_Wrangling_Final_Project.ipynb", "Laporan_Project_Akhir_Data_Wrangling_Kelompok5.pdf",
                 "Presentasi_Project_Akhir_Data_Wrangling_Kelompok5.pptx", "README.md", "run_all.py", "requirements.txt"]


def main():
    out = os.path.join(ROOT, ZIP_NAME)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for d in INCLUDE_DIRS:
            for base, dirs, files in os.walk(os.path.join(ROOT, d)):
                dirs[:] = [x for x in dirs if x != "__pycache__"]
                for f in sorted(files):
                    full = os.path.join(base, f)
                    z.write(full, os.path.relpath(full, ROOT))
        for f in INCLUDE_FILES:
            z.write(os.path.join(ROOT, f), f)
    print("ZIP ditulis:", out)


if __name__ == "__main__":
    main()
