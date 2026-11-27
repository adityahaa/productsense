"""Candidate theme linkage methods. Text is never removed from the evidence ledger."""
from statistics import mean
from .local_evidence import LocalIndex, terms


def cluster(rows, semantic, method, threshold, lexical=0, relative=0):
    ids=[row["id"] for row in rows]
    index=LocalIndex(rows)
    density={key:mean(sorted([v for pair,v in semantic.items() if key in pair],reverse=True)[:3] or [0]) for key in ids} if relative else {}
    scores={}
    for pair,cosine in semantic.items():
        a,b=sorted(pair)
        score=(1-lexical)*cosine+lexical*index.similarity(index.words[a],index.words[b]) if lexical else cosine
        if relative: score+=relative*(cosine-(density[a]+density[b])/2)
        scores[pair]=score
    groups=[[key] for key in sorted(ids)]
    while len(groups)>1:
        best=None
        for i,left in enumerate(groups):
            for j in range(i+1,len(groups)):
                links=[scores[frozenset((a,b))] for a in left for b in groups[j]]
                score=min(links) if method=="complete" else sum(links)/len(links)
                if score>=threshold and (best is None or score>best[0]):
                    best=score,i,j
        if best is None:break
        _,i,j=best
        groups[i].extend(groups.pop(j))
    return groups
