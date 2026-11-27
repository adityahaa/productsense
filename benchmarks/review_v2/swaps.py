"""Measure source-swap sensitivity. Reference/nonreference assignment is provenance, not a semantic label."""
import csv, hashlib, json, sys
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from app.nli import LocalNLI

def run(packet,lookup,models):
    ref=json.loads(lookup.read_text())["records"]
    ids={hashlib.sha256((r["case"]+"/"+r["need"]+"/"+r["source"]).encode()).hexdigest()[:12] for r in ref}
    model=LocalNLI(models/"mobilebert","mobilebert")
    counts={"curated":Counter(),"alternative":Counter()}
    with packet.open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            counts["curated" if r["item"] in ids else "alternative"][model(r["supplied_text"],r["candidate_need"])]+=1
    assert all(sum(c.values())==18 for c in counts.values())
    (HERE/"swap_results.json").write_text(json.dumps(counts,indent=2))
    print(counts)
if __name__=="__main__":run(*map(Path,sys.argv[1:]))
