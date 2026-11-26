"""Evaluate source retrieval only. Emit metadata, and optionally a private blank annotation packet."""
import argparse
import csv
import hashlib
import json
import random
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from app.local_evidence import LocalIndex
from app.embeddings import load_encoder


def safe_cell(value):
    value = str(value)
    return "'"+value if value.lstrip().startswith(("=","+","-","@")) else value


def run(dataset,models,packet):
    cases = [c for c in json.loads((dataset/"cases.json").read_text(encoding="utf-8"))["cases"] if c["split"]=="dev"]
    sources = json.loads((dataset/"sources.json").read_text(encoding="utf-8"))
    ids = sorted({k for c in cases for k in c["source_ids"]})
    rows = [dict(id=k,text=sources[k]["excerpt"]) for k in ids]
    index = LocalIndex(rows)
    encoder = load_encoder(models/"minilm")
    records, items = [],[]
    for case in cases:
        for need in case["important_needs"]:
            ref = need["source_id"]
            query = need["text"]
            lexical = [r["id"] for r in index.ranked(query)]
            scores = encoder.similarities(rows+[dict(id="query",text=query)])
            semantic = sorted(ids,key=lambda k:(-scores[frozenset((k,"query"))],k))
            record = {"case":case["id"],"need":need["id"],"source":ref}
            for name,ranking in (("wording",lexical),("encoder",semantic)):
                record[name] = ranking.index(ref)+1 if ref in ranking else None
            records.append(record)
            competitor = next(k for k in semantic if k!=ref)
            for key in [ref,competitor]:
                code = hashlib.sha256((case["id"]+"/"+need["id"]+"/"+key).encode()).hexdigest()[:12]
                items.append([code,query,sources[key]["url"],sources[key]["excerpt"],"","","","",""])
    if packet:
        random.Random(20261126).shuffle(items)
        with packet.open("x",newline="",encoding="utf-8-sig") as f:
            writer=csv.writer(f)
            writer.writerow(["item","candidate_need","source_url","supplied_text","relationship","source_span",
                             "unsupported_clause","provenance_type","rationale"])
            writer.writerows([[safe_cell(v) for v in row] for row in items])
    return {"split":"development","case_count":len(cases),"candidate_sources":len(ids),
            "denominator":len(records),"blank_annotation_pairs":len(items),"records":records,
            "summary":{name:{"hits_at_1":sum(r[name]==1 for r in records),
                             "mrr":sum(1/r[name] for r in records if r[name])/len(records)}
                       for name in ("wording","encoder")}}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dataset",type=Path)
    p.add_argument("models",type=Path)
    p.add_argument("--new-private-packet",type=Path)
    args=p.parse_args()
    result=run(args.dataset,args.models,args.new_private_packet)
    (HERE/"retrieval_dev.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(result["summary"],result["blank_annotation_pairs"],"blank annotation pairs")
