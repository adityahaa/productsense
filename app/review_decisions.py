"""Append-only local PM decisions bound to a saved document version and analysis revision."""
import json
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, Field
from .claim_review import get_claim
from .nli import load_mobilebert, inference_slot
from .visitor_security import visitor
from .claim_review import clause_check


class Decision(BaseModel):
    version: int = Field(gt=0)
    analysis_revision: int = Field(ge=0)
    previous_id: int = Field(ge=0)
    disposition: Literal["accept evidence","reject evidence","request correction","approve as proposal","needs investigation"]
    rationale: str = Field(min_length=1,max_length=1500)
    correction: str = Field(default="",max_length=1500)


def install_reviews(app,store,get,model_folder):
    import os
    import subprocess
    from pathlib import Path
    from .config import local_model_dir
    from .bound_draft import generate,slot
    from .embeddings import load_encoder,slot as encoder_slot
    from .impact import neighbours
    writer=os.environ.get("PRODUCTSENSE_LOCAL_WRITER_DIR")
    ranker_folder=os.environ.get("PRODUCTSENSE_LOCAL_RERANKER_DIR")
    encoder=local_model_dir("minilm","PRODUCTSENSE_LOCAL_ENCODER_DIR")

    def snapshot(sid,rid):
        current=get(sid)
        try: claim,refs,unknown=get_claim(current,rid)
        except ValueError as e:raise HTTPException(409,str(e)) from None
        latest=store.conn.execute("SELECT id FROM document_versions WHERE session_id=? ORDER BY id DESC LIMIT 1",(sid,)).fetchone()
        if not latest:raise HTTPException(409,"Save a PRD first.")
        return current,latest[0],claim,refs,unknown

    def history(sid,rid):
        rows=store.conn.execute("SELECT id,version,revision,created,decision FROM evidence_decisions WHERE sid=? AND rid=? ORDER BY id DESC LIMIT 100",(sid,rid)).fetchall()
        return [dict(id=i,version=v,analysis_revision=r,created=date,**json.loads(body)) for i,v,r,date,body in rows]

    @app.get("/api/sessions/{sid}/requirements/{rid}/decisions")
    def decisions(sid:str,rid:str):
        with store.lock:
            current,version,_,refs,_=snapshot(sid,rid)
            return {"report_sources":list(refs) if encoder and ranker_folder else [],"writer_sources":list(refs) if writer else [],"neighbours_enabled":bool(encoder),"version":version,"analysis_revision":current.get("analysis_revision",0),"history":history(sid,rid)}

    @app.post("/api/sessions/{sid}/requirements/{rid}/decisions",status_code=201)
    def decide(sid:str,rid:str,body:Decision):
        if not body.rationale.strip() or body.disposition=="request correction" and not body.correction.strip():
            raise HTTPException(422,"Give a rationale and include the requested correction.")
        with store.lock,store.conn:
            store.conn.execute("BEGIN IMMEDIATE")
            current,version,claim,refs,_=snapshot(sid,rid)
            prior=history(sid,rid)
            if (version!=body.version or current.get("analysis_revision",0)!=body.analysis_revision or
                    (prior[0]["id"] if prior else 0)!=body.previous_id):
                raise HTTPException(409,"The PRD, analysis or review changed. Reopen the evidence panel before saving.")
            entry=dict(disposition=body.disposition,rationale=body.rationale.strip(),correction=body.correction.strip(),
                       claim=claim,citations=list(refs))
            store.conn.execute("INSERT INTO evidence_decisions(sid,rid,version,revision,decision) VALUES (?,?,?,?,?)",
                               (sid,rid,version,body.analysis_revision,json.dumps(entry)))
            return {"version":version,"analysis_revision":body.analysis_revision,"history":history(sid,rid)}

    if encoder and ranker_folder:
        from .report_search import related_reports,load_ranker
        @app.post("/api/sessions/{sid}/requirements/{rid}/similar-reports/{source_id}")
        def reports(sid:str,rid:str,source_id:str):
            with store.lock:
                current,version,_,refs,_=snapshot(sid,rid)
            if source_id not in refs:raise HTTPException(404,"Select a cited report.")
            try:
                with encoder_slot:
                    items=related_reports(current["feedback"],source_id,load_encoder(encoder),load_ranker(ranker_folder))
                return {"version":version,"reports":items}
            except (ValueError,ImportError,RuntimeError,OSError):
                raise HTTPException(422,"Local report search is unavailable for these inputs.") from None

    if writer:
        @app.post("/api/sessions/{sid}/requirements/{rid}/proposal/{source_id}")
        def propose(sid:str,rid:str,source_id:str):
            with store.lock:
                current,version,_,refs,_=snapshot(sid,rid)
            selected=next((o for o in current["opportunities"] if o["id"]==current.get("selected_opportunity_id")),None)
            if not selected or current.get("downstream_needs_review") or source_id not in refs or source_id not in selected["evidence_ids"]:
                raise HTTPException(409,"Use a cited source within the current approved opportunity.")
            if not slot.acquire(blocking=False):raise HTTPException(429,"Local writer is busy.")
            try:
                scope={k:selected.get(k) for k in ("title","scope_included","scope_excluded")}
                scope["corrections"]=current.get("corrections","")
                return dict(version=version,**generate(Path(writer).resolve(),source_id,refs[source_id],scope))
            except ValueError:
                raise HTTPException(422,"The generated text failed format or scope review. Keep the current PRD and edit manually.") from None
            except (OSError,subprocess.SubprocessError):
                raise HTTPException(503,"Local writer could not produce a valid suggestion. Your PRD is unchanged.") from None
            finally:slot.release()
    if encoder:
        @app.post("/api/sessions/{sid}/requirements/{rid}/neighbours")
        def related(sid:str,rid:str):
            with store.lock:
                current,version,*_=snapshot(sid,rid)
            try:
                with encoder_slot:
                    rows=neighbours(current["prd_markdown"],rid,{r["id"] for r in current["feedback"]},load_encoder(encoder))
                return {"version":version,"candidates":rows}
            except (OSError,ValueError,ImportError,RuntimeError):
                raise HTTPException(422,"Cannot compare these requirements with the installed encoder.") from None

    if model_folder:
        @app.post("/api/sessions/{sid}/requirements/{rid}/clauses")
        def check(sid:str,rid:str):
            with store.lock:
                _,version,claim,sources,unknown=snapshot(sid,rid)
            if not inference_slot.acquire(blocking=False):raise HTTPException(429,"The local model is busy. Retry shortly.")
            try:
                infer=load_mobilebert(model_folder)
                return dict(version=version,**clause_check(claim,sources,unknown,infer.predict))
            except (OSError,ImportError,ValueError,RuntimeError):
                raise HTTPException(503,"Local inference unavailable. Your saved reviews remain available.") from None
            finally:inference_slot.release()

    @app.get("/api/workspaces")
    def workspaces():
        with store.lock:
            rows=store.conn.execute("SELECT s.id,json_extract(s.data,'$.context.product'),json_extract(s.data,'$.status') FROM sessions s JOIN visitor_owners o ON o.sid=s.id WHERE o.owner=? AND o.expires>strftime('%s','now') ORDER BY s.rowid DESC",(visitor.get(),)).fetchall()
        return {"workspaces":[dict(id=k,product=p,status=s) for k,p,s in rows]}
