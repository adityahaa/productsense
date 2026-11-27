"""Clause review against explicitly cited sources. Suggestions never change the PRD."""
import re
from .local_evidence import quantities
from .evidence import inference_claim, references, requirements, without_server_register

BOUNDARY = re.compile(r';\s*|(?<=[.!?])\s+(?=[A-Z])|\s+and\s+(?=(?:the\s+)?[\w-]+(?:\s+[\w-]+){0,2}\s+(?:must|shall|should|may|can|will)\b)',re.I)


def get_claim(current,rid):
    matches=[line for key,line in requirements(without_server_register(current.get("prd_markdown") or "")) if key==rid]
    if len(matches)!=1:
        raise ValueError("Select a unique saved requirement.")
    rows={r["id"]:r for r in current["feedback"]}
    line=matches[0]
    cites=list(dict.fromkeys(k for k,_ in references(line)))
    known={k:rows[k].get("source_excerpt") or rows[k]["text"] for k in cites if k in rows}
    return inference_claim(line,rid,rows),known,[k for k in cites if k not in rows]


def clause_check(claim,sources,unknown,predict):
    parts=[s.strip() for s in BOUNDARY.split(claim) if s.strip()]
    if not parts or not sources or unknown or len(parts)>8 or len(sources)*len(parts)>24:
        return {"status":"abstain","reason":"Missing or unknown evidence, or too many comparisons. Review a smaller, explicitly cited requirement.","clauses":[]}
    if len(parts)>1 and re.search(r'\b(if|unless|except|only when|provided that)\b',claim,re.I):
        return {"status":"abstain","reason":"The scope of a shared condition across clauses requires human interpretation.","clauses":[]}
    results=[]
    for part in parts:
        votes=[]
        for key,text in sources.items():
            if re.search(r'\b(and|or)\b',part,re.I):
                label,reason="abstain","A coordinated statement remains. Split the requirement or review its scope."
            else:
                label,margin=predict(text,part)
                reason="Local model prediction."
                if label=="abstain" or margin<1:
                    label,reason="abstain","Input exceeded the model window or raw class scores were too close."
                elif label=="entailment" and quantities(part)-quantities(text):
                    label,reason="neutral","At least one stated quantity and unit is absent from this source."
            votes.append({"id":key,"label":label,"reason":reason})
        labels={v["label"] for v in votes}
        if {"contradiction","entailment"}<=labels:status="conflicting evidence"
        elif "contradiction" in labels:status="contradicted"
        elif "entailment" in labels:status="supported"
        elif "abstain" in labels:status="abstain"
        else:status="insufficient evidence"
        results.append({"text":part,"status":status,"sources":votes})
    states={r["status"] for r in results}
    if "conflicting evidence" in states:overall="conflicting evidence"
    elif "contradicted" in states:overall="contradicted"
    elif "abstain" in states:overall="abstain"
    elif states=={"supported","insufficient evidence"}:overall="partially supported"
    else:overall=next(iter(states))
    return {"status":overall,"reason":"Provisional clause assessment. Check each cited source and record your own decision.","clauses":results}
