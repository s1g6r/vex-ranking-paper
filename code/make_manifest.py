"""Write DATA_MANIFEST.tsv: one line per raw API response file used by the analysis, with its size,
SHA-256 and file modification time (the time it was downloaded and saved). The raw files themselves are
not redistributed in the repository; the manifest lets anyone check whether a later download matches the
snapshot analyzed here. The API can change historical records, so a fresh download need not match.
Usage: python code/make_manifest.py
"""
import os, hashlib, datetime

BASE = os.path.join(os.path.dirname(__file__), "..")
RAW = os.path.join(BASE, "data", "raw")

rows = []
for name in sorted(os.listdir(RAW)):
    p = os.path.join(RAW, name)
    if not os.path.isfile(p):
        continue
    b = open(p, "rb").read()
    t = datetime.datetime.fromtimestamp(os.path.getmtime(p)).astimezone().isoformat(timespec="seconds")
    rows.append(f"{name}\t{len(b)}\t{hashlib.sha256(b).hexdigest()}\t{t}")
with open(os.path.join(BASE, "DATA_MANIFEST.tsv"), "w") as f:
    f.write("file\tbytes\tsha256\tsaved_at\n" + "\n".join(rows) + "\n")
print(len(rows), "files")
