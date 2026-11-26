"""Read supplied downloads, output aggregate metadata only. Uses openpyxl for read-only inspection."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
from openpyxl import load_workbook

FILES = ["Software Engineering NLI.txt", "Requirements Engineering NLI.xlsx",
         "Requirements Engineering NLI README.txt", "Bilingual App Reviews Mining.zip",
         "ProductSense_Codex_Ready by claude.zip"]


def inspect(directory):
    audit = {}
    for name in FILES:
        path = directory / name
        with path.open("rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        result = audit[name] = dict(bytes=path.stat().st_size, sha256=sha)
        if name == FILES[0]:
            labels, widths, seen = Counter(), Counter(), set()
            with path.open("rb") as f:
                result["header"] = next(f).decode().strip().split("\t")
                for line in f:
                    if not line.strip():
                        continue
                    fields = line.rstrip(b"\r\n").split(b"\t")
                    widths[len(fields)] += 1
                    labels[line.split(maxsplit=1)[0].decode("ascii", "replace")[:40]] += 1
                    seen.add(hashlib.sha256(line.strip()).digest())
            result.update(labels=labels, tab_field_counts=widths, unique_full_lines=len(seen))
        if name == FILES[1]:
            wb = load_workbook(path, read_only=True, data_only=True)
            result["sheets"] = {}
            for sheet in wb:
                rows = (r for r in sheet.values if any(v is not None for v in r))
                first = next(rows, ())
                result["sheets"][sheet.title] = dict(nonempty_rows=int(bool(first))+sum(1 for _ in rows),
                                                      first_nonempty_row_cells=sum(v is not None for v in first))
            wb.close()
        if name == FILES[3]:
            with ZipFile(path) as z:
                result["tables"] = {}
                for entry in sorted(n for n in z.namelist() if n.endswith(".csv")):
                    with z.open(entry) as f:
                        reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
                        labels, langs, seen = Counter(), Counter(), set()
                        for r in reader:
                            langs[r["ori_lang"]] += 1
                            labels["+".join(k for k in ("feature_request","problem_report","irrelevant") if r[k]=="1")] += 1
                            seen.add(" ".join(r["data"].casefold().split()))
                        result["tables"][entry] = dict(rows=sum(langs.values()), columns=reader.fieldnames,
                                                       unique_normalized=len(seen), languages=langs, labels=labels)
        if name == FILES[4]:
            with ZipFile(path) as z:
                result["members"] = len(z.infolist())
                result["crc_ok"] = z.testzip() is None
                result["reference_hashes"] = {n:hashlib.sha256(z.read(n)).hexdigest() for n in
                    ("productsense/evaluation/span_validation.py","productsense/evaluation/metrics.py",
                     "productsense/research/study_v3/dataset/cases.json","productsense/research/study_v3/dataset/sources.json")}
    return audit


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("downloads", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    args.output.write_text(json.dumps(inspect(args.downloads), indent=2)+"\n", encoding="utf-8")
