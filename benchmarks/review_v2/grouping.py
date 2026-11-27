"""Select only on Garmin; apply the selected setting once on previously inspected Huawei."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import sys
from pathlib import Path
from zipfile import ZipFile
from statistics import mean
from collections import Counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from app.embeddings import SentenceEncoder
from app.local_evidence import terms, LocalIndex
from app.theme_links import cluster


def batches(archive, product, cache, models, encoder_name):
    encoder = None
    cache.mkdir(exist_ok=True,parents=True)
    result = []
    with ZipFile(archive) as z:
        for task in ("feature_request","problem_report"):
            entry = "dataset/for_clustering/"+product+"/"+task+".csv"
            with z.open(entry) as f:
                unique = {}
                for r in csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline="")):
                    if r["ori_lang"]=="en" and r["ground_truth"].strip() and len(r["data"])<=1200:
                        unique.setdefault(" ".join(r["data"].lower().split()),r)
            rows=sorted(unique.values(),key=lambda r:hashlib.sha256(r["data"].encode()).digest())
            for i in range(0,len(rows),30):
                batch=[dict(id=str(j),text=r["data"]) for j,r in enumerate(rows[i:i+30])]
                labels=[r["ground_truth"].strip() for r in rows[i:i+30]]
                key=hashlib.sha256(json.dumps([batch,{"bge":"ea104dacec:cls:cpu:batch4","minilm":"751bff37182d:masked-mean:cpu:batch4"}[encoder_name]]).encode()).hexdigest()
                path=cache/(key+".json")
                if not path.exists():
                    if encoder is None: encoder = SentenceEncoder(models/encoder_name,encoder_name)
                    values=encoder.similarities(batch)
                    path.write_text(json.dumps([[*sorted(k),s] for k,s in values.items()]))
                semantic={frozenset((a,b)):s for a,b,s in json.loads(path.read_text())}
                result.append((task,batch,labels,semantic))
    return result


def score(batches, config):
    counts={}
    for task,rows,labels,semantic in batches:
        groups=cluster(rows,semantic,**config)
        membership={key:i for i,g in enumerate(groups) for key in g}
        c=counts.setdefault(task,Counter(tp=0,fp=0,fn=0,tn=0))
        for a,b in itertools.combinations(range(len(rows)),2):
            positive=labels[a]==labels[b]
            pred=membership[str(a)]==membership[str(b)]
            c[("tp" if positive else "fp") if pred else ("fn" if positive else "tn")]+=1
    return {task:{**c,"p":c["tp"]/max(1,c["tp"]+c["fp"]),"r":c["tp"]/max(1,c["tp"]+c["fn"]),
                  "f1":2*c["tp"]/max(1,2*c["tp"]+c["fp"]+c["fn"])} for task,c in counts.items()}


def run(args):
    dev=batches(args.zip,"Garmin Connect",args.cache,args.models,args.encoder)
    base=dict(method="complete",threshold=.55,lexical=0,relative=0)
    original=score(dev,base)
    if args.encoder=="bge":
        original=json.loads((HERE/"grouping_results.json").read_text())["dev_before"]
    candidates=[]
    for method,threshold,lexical,relative in itertools.product(["average","complete"],([.60,.65,.70,.75,.80,.85,.90] if args.bge_high else [.30,.35,.40,.45,.50,.55]),[0,.20],[0,.25]):
        cfg=dict(method=method,threshold=threshold,lexical=lexical,relative=relative)
        metrics=score(dev,cfg)
        # Per-task developer guardrail: at least original precision and recall on both tasks.
        if all(m["p"]>=original[t]["p"] and m["r"]>=original[t]["r"] for t,m in metrics.items()):
            candidates.append((mean(m["f1"] for m in metrics.values()),cfg,metrics))
    if not candidates:
        print("No setting passed development guards",flush=True)
        (HERE/("bge_high.json" if args.bge_high else "bge_results.json")).write_text(json.dumps({"eligible":0,"dev_default":score(dev,base),"enable_automatic":False},indent=2))
        return
    _,chosen,dev_selected=max(candidates,key=lambda r:r[0])
    val=batches(args.zip,"Huawei Health",args.cache,args.models,args.encoder)
    before,after=score(val,base),score(val,chosen)
    if args.encoder=="bge":before=json.loads((HERE/"grouping_results.json").read_text())["validation_before"]
    gate=all(after[t]["p"]>=before[t]["p"] and after[t]["r"]>=before[t]["r"] for t in before)
    result=dict(protocol="Select highest mean task F1 passing both dev guards. Require no decrease in precision or recall on either validation task before enabling automatic merges.",
                baseline=base,selected=chosen,eligible=len(candidates),dev_before=original,dev_after=dev_selected,
                validation_before=before,validation_after=after,enable_automatic=gate)
    (HERE/("bge_high.json" if args.bge_high else "bge_results.json" if args.encoder=="bge" else "grouping_results.json")).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("zip","models","cache"):p.add_argument(name,type=Path)
    p.add_argument("--encoder",choices=["bge","minilm"],default="minilm")
    p.add_argument("--bge-high",action="store_true")
    run(p.parse_args())
