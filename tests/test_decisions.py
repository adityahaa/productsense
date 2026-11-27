from conftest import complete_demo
from app.claim_review import clause_check
from app.traceability import compare_versions

def test_partial_and_disagreement():
    infer=lambda source,claim: ('entailment' if source==claim else 'neutral',3)
    assert clause_check('Save drafts; Export logs',{'A':'Save drafts'},[],infer)['status']=='partially supported'
    assert clause_check('Save drafts',{'A':'yes','B':'no'},[],lambda s,c:('entailment' if s=='yes' else 'contradiction',3))['status']=='conflicting evidence'
    assert clause_check('Save drafts',{'A':'Save drafts'},[],lambda *_:('entailment',.1))['status']=='abstain'

def test_versioned_decisions_and_scenarios(client):
    state=complete_demo(client)
    base='/api/sessions/'+state['id']
    url=base+'/requirements/R1/decisions'
    basis=client.get(url).json()
    body=dict(version=basis['version'],analysis_revision=basis['analysis_revision'],previous_id=0,
              disposition='request correction',rationale='Scope incomplete',correction='Restrict the fixture.')
    assert client.post(url,json=body).status_code==201
    assert client.post(url,json=body).status_code==409
    assert client.get(url).json()['history'][0]['correction']==body['correction']
    scenario=client.get(base+'/priority-scenario').json()
    op=scenario['ranking'][0]['op']
    req=dict(reach=60,effort=2,confidence=50,impact=2,category='Could',rationale='Synthetic estimates',previous_id=0,analysis_revision=scenario['analysis_revision'])
    scored=client.post(base+'/priority-scenario/'+op,json=req)
    assert scored.status_code==201 and scored.json()['ranking'][0]['estimate']['score']==30
    assert client.post(base+'/priority-scenario/'+op,json=req).status_code==409
    assert any(w['id']==state['id'] for w in client.get('/api/workspaces').json()['workspaces'])
    client.cookies.clear()
    assert client.get('/api/workspaces').json()['workspaces']==[] and client.get(url).status_code==404

def test_criterion_only_change():
    a='## Requirements\n- R1: Keep draft. [Proposal]\n## Acceptance criteria\n- AC1 (R1): Given a draft when saved then it persists.'
    assert compare_versions(a,a.replace('persists','reopens'),[])['criteria_impact'][0]['text_changed']
