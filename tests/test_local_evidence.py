import pytest
from fastapi.testclient import TestClient
from app.local_evidence import LocalIndex, suggested_groups
from app.main import create_app
from app.nli import LocalNLI
from conftest import complete_demo

DATA = [{"id":"F1","text":"Please remove invoice alerts."},{"id":"F2","text":"Delete invoice notifications."},
        {"id":"F3","text":"The archive must retain invoices for 30 days."}]


def test_normalization_grouping_order_and_unknowns():
    assert suggested_groups(DATA) == [["F1","F2"],["F3"]]
    assert suggested_groups(list(reversed(DATA))) == suggested_groups(DATA)
    assert suggested_groups([]) == []
    assert suggested_groups([{"id":"A","text":"I would like to"},{"id":"B","text":"I want"}]) == [["A"],["B"]]


def test_retrieval_offsets_and_conflicts():
    check = LocalIndex(DATA).inspect("Do not remove invoice notifications.",["F1"])
    hit = check["citations"][0]
    assert hit["warnings"] and "negation" in hit["warnings"][0]
    m = hit["match"]
    assert DATA[0]["text"][m["start"]:m["end"]] == m["excerpt"]
    check = LocalIndex(DATA).inspect("The archive must retain invoices for 30 hours.",["F3"])
    assert "30 hour" in " ".join(check["citations"][0]["warnings"])
    check = LocalIndex(DATA).inspect("Delete invoice notifications.",["F3"])
    assert check["alternative"]["id"] in ("F1","F2")
    assert LocalIndex(DATA).inspect("渠道",[])["alternative"] is None


def test_saved_source_review_and_isolation(client):
    state = complete_demo(client)
    sid = state["id"]
    with_link = state["prd_markdown"].replace("- R1 —",'- R1 — "invented sentence" ')
    assert client.patch(f"/api/sessions/{sid}/prd",json={"markdown":with_link,"scope_approved":True}).status_code==200
    path=f"/api/sessions/{sid}/requirements/R1/evidence-review"
    check=client.get(path).json()
    assert check["citations"] and check["citations"][0]["quotations"][0]["tier"]=="none"
    assert client.get(path.replace("/R1/","/BAD/")).status_code==404
    client.cookies.clear()
    assert client.get(path).status_code==404


def test_span_tiers_and_corruption(tmp_path):
    from app.span_validation import locate
    for quote,source,tier in [("a b","xx a b","exact"),("a b","xx a\nb","whitespace"),("bold term","**bold** term","markdown")]:
        span=locate(quote,source)
        assert span["tier"]==tier and span["end"]>span["start"]
    pytest.importorskip("onnxruntime")
    (tmp_path/"model_quantized.onnx").write_bytes(b"corrupt")
    with pytest.raises(ValueError,match="integrity"):
        LocalNLI(tmp_path,"mobilebert")


def test_model_route_local_and_optional(tmp_path,monkeypatch):
    monkeypatch.setenv("PRODUCTSENSE_LOCAL_NLI_DIR",str(tmp_path/"missing"))
    with TestClient(create_app(data_dir=tmp_path/"private")) as client:
        state=complete_demo(client)
        base=f"/api/sessions/{state['id']}/requirements/R1"
        check=client.get(base+"/evidence-review").json()
        assert check["nli_enabled"]
        assert client.post(base+"/nli/"+check["citations"][0]["id"]).status_code==503
        assert client.post(base+"/nli/madeup").status_code==404
    with TestClient(create_app(data_dir=tmp_path/"public",public_demo=True)) as client:
        assert all("/nli/" not in r.path for r in client.app.routes)


def test_literal_button_label_preserved_in_claim():
    from app.evidence import inference_claim
    line = '- R2 — Choose [Delete] from the toolbar. [F1, F2] [Proposal]'
    assert inference_claim(line, 'R2', {'F1','F2'}) == 'Choose [Delete] from the toolbar.'


def test_markdown_offset_after_unicode_lowercase_expansion():
    from app.span_validation import locate
    source = 'İ **Alpha Beta**'
    span = locate('alpha beta', source)
    assert span['tier'] == 'markdown'
    assert source[span['start']:span['end']] == 'Alpha Beta'
    assert 'best_ratio' not in locate('other', source, fuzzy_diagnostic=False)
