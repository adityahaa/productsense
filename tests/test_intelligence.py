from app.impact import downstream
from app.traceability import compare_versions
from app.claim_review import clause_check

def test_declared_transitive_impact_and_cycle():
    md="- R1: Persist the file; Depends on: R3\n- R2: Read persisted files; Depends on: R1\n- R3: List existing entries; Depends on: R2\n- R4: No dependency on R1.\n## Acceptance criteria\n- AC1 (R3): Given entries when requested then list them."
    assert downstream(md,{"R1"})==[{"id":"R2","path":["R1","R2"]},{"id":"R3","path":["R1","R2","R3"]}]
    result=compare_versions(md,md.replace("Persist the file","Persist the encrypted file"),[])
    assert result["criteria_impact"][0]["id"]=="AC1"

def test_literal_with_separate_added_claim():
    source="If disconnected, save drafts and attachments"
    check=clause_check(source+"; The system must retain logs for 941 days.",{"A":source},[],lambda *_:("neutral",3))
    assert check["status"]=="partially supported"
    assert clause_check("If disconnected, save drafts; send automatically",{"A":source},[],lambda *_:("neutral",3))["status"]=="abstain"

def test_source_binding_does_not_override_scope():
    from app.bound_draft import quality_issue
    assert quality_issue(dict(requirement="Automatically upload files",acceptance="The system retains a file."),"No automatic upload.")
    assert quality_issue(dict(requirement="Save drafts",acceptance="Accepted"),"")
    assert quality_issue(dict(requirement="Save drafts",acceptance="Opening the file restores the draft."),"No automatic upload.") is None
