"""Offline English development clustering check. No text or model weights are exported."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from app.local_evidence import suggested_groups, complete_link
from app.embeddings import load_encoder


def old_bucket(text):
    # Untagged upload branch in the preserved 5a7752c baseline.
    for i, words in enumerate([("export","pdf","svg","download"),("text","font","formatting","label"),
                              ("share","sharing","collaborat","hosting","docker"),("error","crash","lost","fail")]):
        if any(w in text.lower() for w in words):
            return i
    return 4


def stats(c):
    tp,fp,fn = [c[k] for k in ("tp","fp","fn")]
    return {**c,"precision":tp/max(1,tp+fp),"recall":tp/max(1,tp+fn),"f1":2*tp/max(1,2*tp+fp+fn)}


def evaluate(archive, models, product):
    results = {}
    with ZipFile(archive) as z:
        for task in ("feature_request","problem_report"):
            entry = "dataset/for_clustering/"+product+"/"+task+".csv"
            with z.open(entry) as f:
                reader = csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline=""))
                unique = {}
                for row in reader:
                    if row["ori_lang"]=="en" and row["ground_truth"].strip() and len(row["data"]) <= 1200:
                        unique.setdefault(" ".join(row["data"].lower().split()),row)
            rows = sorted(unique.values(),key=lambda r:hashlib.sha256(r["data"].encode()).digest())
            counts = {name:Counter(tp=0,fp=0,fn=0,tn=0) for name in ("old","local","minilm")}
            for i in range(0,len(rows),30):
                batch = [dict(id=str(j),text=r["data"],label=r["ground_truth"].strip()) for j,r in enumerate(rows[i:i+30])]
                clusters = suggested_groups(batch)
                membership = {key:g for g,ids in enumerate(clusters) for key in ids}
                enc = load_encoder(models/"minilm")
                try:
                    semantic = complete_link(batch,enc.similarities(batch),.55)
                except ValueError as error:
                    if "window" not in str(error): raise
                    semantic = clusters
                embed_ids = {key:g for g,ids in enumerate(semantic) for key in ids}
                for a,b in itertools.combinations(batch,2):
                    same = a["label"] == b["label"]
                    for name,pred in (("old",old_bucket(a["text"])==old_bucket(b["text"])),
                                      ("local",membership[a["id"]]==membership[b["id"]]),
                                      ("minilm",embed_ids[a["id"]]==embed_ids[b["id"]])):
                        counts[name][("tp" if same else "fp") if pred else ("fn" if same else "tn")] += 1
            results[task] = dict(rows=len(rows),conditions={k:stats(v) for k,v in counts.items()})
    return results


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("models",type=Path)
    p.add_argument("--product",choices=["Garmin Connect","Huawei Health"],default="Garmin Connect")
    args=p.parse_args()
    result=evaluate(args.archive,args.models,args.product)
    (HERE/("group_"+args.product.split()[0].lower()+".json")).write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result))
