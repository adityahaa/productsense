"""Review dependencies in a PRD. Only explicit edges propagate changes."""
import re
from collections import deque
from .evidence import requirements,without_server_register,inference_claim

EDGE=re.compile(r";\s*depends on\s*:\s*(R\d+(?:\s*,\s*R\d+)*)\s*\.?\s*$",re.I)


def downstream(markdown,seeds):
    records=dict(requirements(without_server_register(markdown)))
    reverse={}
    for child,line in records.items():
        for group in EDGE.findall(line):
            for parent in re.findall(r"R\d+",group.upper()):
                reverse.setdefault(parent,set()).add(child)
    queue=deque((key,[key]) for key in sorted(seeds))
    visited=set(seeds)
    found=[]
    while queue:
        key,path=queue.popleft()
        for child in sorted(reverse.get(key,())):
            if child in visited:continue
            visited.add(child)
            chain=path+[child]
            found.append({"id":child,"path":chain})
            queue.append((child,chain))
    return found


def neighbours(markdown,rid,source_ids,encoder):
    records=requirements(without_server_register(markdown))
    ids=[k for k,_ in records]
    if rid not in ids or len(ids)!=len(set(ids)) or len(ids)>40:raise ValueError("Select a unique requirement in a document of at most 40 requirements.")
    rows=[dict(id=k,text=inference_claim(line,k,source_ids)) for k,line in records]
    scores=encoder.similarities(rows)
    return [{"id":key,"similarity":round(value,3)} for value,key in sorted(
        [(scores[frozenset((rid,key))],key) for key in ids if key!=rid],reverse=True)[:2]]
