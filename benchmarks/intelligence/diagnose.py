"""Development diagnostics. Never read held-out product cases or human packets."""
import sys,json,time,itertools
from collections import Counter,defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"benchmarks/review_v2")]
from grouping import batches
from app.local_evidence import LocalIndex,complete_link
from app.claim_review import clause_check
from app.nli import LocalNLI
from models import PairModel

def grouping(qa,archive):
    ranker=PairModel(qa/"quality-models/rerank")
    result={}
    for task,rows,labels,cos in batches(archive,"Garmin Connect",qa/"group-cache",ROOT/"models-local","minilm"):
        c=result.setdefault(task,Counter())
        index=LocalIndex(rows)
        groups=complete_link(rows,cos,.55)
        for a,b in itertools.combinations(range(len(rows)),2):
            if labels[a]!=labels[b]:continue
            c["related_pairs"]+=1
            if cos[frozenset((str(a),str(b)))]<.55:c["below_merge_threshold"]+=1
            elif not any(str(a) in g and str(b) in g for g in groups):c["lost_by_linkage"]+=1
        for i,row in enumerate(rows):
            js=[j for j in range(len(rows)) if j!=i]
            good={j for j in js if labels[i]==labels[j]}
            if not good:continue
            c["queries_with_peer"]+=1
            def sem(j):return cos[frozenset((str(i),str(j)))]
            lexical={j:index.similarity(index.words[str(i)],index.words[str(j)]) for j in js}
            dense=sorted(js,key=sem,reverse=True)
            hybrid=sorted(js,key=lambda j:.8*sem(j)+.2*lexical[j],reverse=True)
            pool=hybrid[:5]
            def cross(j):
                score=ranker.scores(row["text"],rows[j]["text"])
                return float(score[0]) if score is not None else float("-inf")
            reranked=sorted(pool,key=cross,reverse=True)
            for name,ranking in (("dense",dense),("hybrid",hybrid),("cross",reranked)):
                c[name+"_hit1"]+=ranking[0] in good
                c[name+"_hit3"]+=bool(good.intersection(ranking[:3]))
    return result

def conflicts(qa):
    raw=json.loads((qa/"conflict-pairs.json").read_text(encoding="utf8"))
    original=json.loads((ROOT/"benchmarks/review_v2/domain_results.json").read_text())["mobilebert"]["records"]
    assert len(raw)==len(original)
    model=PairModel(qa/"quality-models/nli")
    old=LocalNLI(qa/"models/mobilebert","mobilebert")
    counts=defaultdict(Counter)
    for row,record in zip(raw,original):
        assert (row["sheet"],row["row"])==tuple(record[:2])
        a,b=row["a"],row["b"]
        def classify(x,y):
            logits=model.scores(x,y)
            return model.labels[str(int(logits.argmax()))].lower() if logits is not None else "abstain"
        counts["alternative"][classify(a,b)]+=1
        counts["baseline by subtype: "+row["subtype"]][record[3]]+=1
        if record[-1]=="abstain":
            diag=clause_check(b,{"S":a},[],old.predict)
            reasons={v["reason"] for c in diag["clauses"] for v in c["sources"] if v["label"]=="abstain"}
            for reason in reasons or {diag["reason"]}:counts["abstention reasons"][reason]+=1
        if row["row"]%4==0:
            counts["identity control"][classify(a,a)]+=1
            counts["unsupported duration control"][classify(a,"The system must preserve the review receipt for 941 days.")]+=1
    return counts

if __name__=="__main__":
    qa=Path(sys.argv[1])
    for key,fn in (("group",lambda:grouping(qa,Path.home()/"Downloads/Bilingual App Reviews Mining.zip")),("domain",lambda:conflicts(qa))):
        out=HERE/(key+".json")
        if out.exists():continue
        start=time.monotonic()
        data=fn()
        out.write_text(json.dumps(dict(seconds=time.monotonic()-start,counts=data),indent=2))
        print(key,flush=True)
