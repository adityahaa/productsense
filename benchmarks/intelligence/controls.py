"""Diagnose constructed partial-support and semantic impact cases. No human ratings."""
import json,sys
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from app.claim_review import clause_check
from app.nli import LocalNLI
from app.impact import neighbours
from app.embeddings import load_encoder

if __name__=="__main__":
    qa=Path(sys.argv[1])
    model=LocalNLI(qa/"models/mobilebert","mobilebert")
    controls=Counter()
    for row in json.loads((qa/"conflict-pairs.json").read_text(encoding="utf8")):
        if row["row"]%4:continue
        a=row["a"]
        claim=a.rstrip(".;")+"; The system must preserve the review receipt for 941 days."
        controls[clause_check(claim,{"S1":a},[],model.predict)["status"]]+=1
    enc=load_encoder(ROOT/"models-local/minilm")
    tasks=[
        ("Allow removing a user's account.","Delete the user's stored preferences when their account is removed.","Create user accounts in bulk."),
        ("Allow an invoice to be refunded.","Recalculate the outstanding balance after a reimbursement.","Download a PDF receipt for each invoice."),
        ("Support editing a message after sending.","Mark revised chat entries as edited in conversation history.","Search sent messages by attachment type."),
        ("Change the access rules for guest accounts.","Deny visitors without permission access to private files.","Allow sharing a public file as a guest.")
    ]
    ranks=[]
    for source,target,distractor in tasks:
        md="\n".join(f"- R{i}: {s}" for i,s in enumerate((source,distractor,target),1))
        result=neighbours(md,"R1",set(),enc)
        ranks.append(next(i for i,row in enumerate(result,1) if row["id"]=="R3"))
    report=dict(partial_controls=controls,constructed_impact_ranks=ranks)
    (HERE/"controls.json").write_text(json.dumps(report,indent=2))
    print(report)
