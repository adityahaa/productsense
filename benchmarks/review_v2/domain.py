"""RE workbook conflict transfer diagnostic. No raw source requirements in shared results."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))


def extract(workbook,cache):
    from openpyxl import load_workbook
    w=load_workbook(workbook,read_only=True,data_only=True)
    pairs=[]
    seen=set()
    for sheet in w:
        if "conflict" not in sheet.title.casefold():continue
        rows=iter(sheet.values)
        header=[str(v).lower().strip() for v in next(rows)]
        cols=[next(i for i,k in enumerate(header) if k.startswith(t)) for t in ("requirement1","requirement2")]
        for n,row in enumerate(rows,2):
            if any(i>=len(row) or not isinstance(row[i],str) for i in cols):continue
            a,b=(row[i].strip() for i in cols)
            if not a or not b or a.lower()=="requirement1":continue
            if "conflict" in header and str(row[header.index("conflict")]).strip().lower() not in {"conflict","conflicts"}:continue
            key=tuple(sorted(" ".join(t.lower().split()) for t in (a,b)))
            if key in seen:continue
            seen.add(key)
            pairs.append(dict(sheet=sheet.title,row=n,a=a,b=b,subtype=str(row[header.index("detailed label")]).strip() if "detailed label" in header else "unspecified"))
    w.close()
    cache.write_text(json.dumps(pairs),encoding="utf-8")


def evaluate(cache,models):
    from app.nli import LocalNLI
    from app.claim_review import clause_check
    pairs=json.loads(cache.read_text(encoding="utf-8"))
    output={}
    for name in ("mobilebert","distilbert"):
        model=LocalNLI(models/name,name)
        by=defaultdict(Counter)
        controls=defaultdict(Counter)
        records=[]
        for r in pairs:
            basis,claim=r["a"],r["b"]
            verdict=model(basis,claim)
            by[r["sheet"]][verdict]+=1
            guarded=clause_check(claim,{"S1":basis},[],model.predict)["status"]
            records.append([r["sheet"],r["row"],r["subtype"],verdict,guarded])
            # Constructed controls derived from real requirements; identity and artificial
            # extra duration test the review pipeline, not independently labeled coverage.
            if (r["row"]%4)==0:
                controls["identity"][clause_check(basis,{"S1":basis},[],model.predict)["status"]]+=1
                extra="The system must preserve the review receipt for 941 days."
                controls["unsupported_addition"][clause_check(basis.rstrip(".;")+"; "+extra,{"S1":basis},[],model.predict)["status"]]+=1
        total=Counter()
        for c in by.values():total.update(c)
        output[name]=dict(n=len(pairs),by_sheet=by,total=total,constructed_controls=controls,records=records)
        print(name,len(pairs),dict(total),dict(controls),flush=True)
    (HERE/"domain_results.json").write_text(json.dumps(output,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["extract","evaluate"])
    p.add_argument("first",type=Path)
    p.add_argument("second",type=Path)
    args=p.parse_args()
    (extract if args.action=="extract" else evaluate)(args.first,args.second)
