"""Human-supplied RICE estimates for a common 90-day window."""
import json
import math
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, Field


class Estimate(BaseModel):
    previous_id: int = Field(ge=0)
    analysis_revision: int = Field(ge=0)
    reach: int = Field(ge=0,le=1_000_000_000)
    impact: Literal[0.25,0.5,1,2,3]
    confidence: float = Field(ge=0,le=100,allow_inf_nan=False)
    effort: float = Field(gt=0,le=10000,allow_inf_nan=False)
    category: Literal["Must","Should","Could","Won't"]
    rationale: str = Field(min_length=1,max_length=1000)


def install_priorities(app,store,get):
    def scenario(sid):
        current=get(sid)
        revision=current.get("analysis_revision",0)
        rows=store.conn.execute("SELECT id,op,revision,entry FROM priority_estimates WHERE sid=? ORDER BY id DESC",(sid,)).fetchall()
        history=[dict(id=i,op=op,revision=v,**json.loads(entry)) for i,op,v,entry in rows]
        ranking=[]
        for op in current.get("opportunities",[]):
            latest=next((h for h in history if h["op"]==op["id"] and h["revision"]==revision),None)
            previous=next((h["id"] for h in history if h["op"]==op["id"]),0)
            ranking.append(dict(op=op["id"],title=op["title"],estimate=latest,previous_id=previous))
        ranking.sort(key=lambda x:(x["estimate"] is None,-x["estimate"]["score"] if x["estimate"] else 0,x["op"]))
        return {"analysis_revision":revision,"ranking":ranking,"history":history[:50]}

    @app.get("/api/sessions/{sid}/priority-scenario")
    def read(sid:str):
        with store.lock:return scenario(sid)

    @app.post("/api/sessions/{sid}/priority-scenario/{op}",status_code=201)
    def save(sid:str,op:str,body:Estimate):
        if not body.rationale.strip():raise HTTPException(422,"Explain the estimates.")
        with store.lock,store.conn:
            store.conn.execute("BEGIN IMMEDIATE")
            state=scenario(sid)
            row=next((r for r in state["ranking"] if r["op"]==op),None)
            if not row:raise HTTPException(404,"Opportunity unavailable.")
            if body.analysis_revision!=state["analysis_revision"] or body.previous_id!=row["previous_id"]:
                raise HTTPException(409,"Estimates or opportunities changed. Reopen the scenario.")
            data=body.model_dump(exclude={"previous_id","analysis_revision"})
            score=body.reach*body.impact*(body.confidence/100)/body.effort
            if not math.isfinite(score):raise HTTPException(422,"Effort is too small to score.")
            data.update(score=score,title=row["title"])
            store.conn.execute("INSERT INTO priority_estimates(sid,op,revision,entry) VALUES(?,?,?,?)",(sid,op,body.analysis_revision,json.dumps(data)))
            return scenario(sid)
