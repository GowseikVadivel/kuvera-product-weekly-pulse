from src.publishing import payload_fingerprint, approved_envelope, publish_approved

def test_payload_is_structured_and_approval_fingerprint_bound():
    payload={"date":"2026-12-07","period":{"start":"2026-11-23","end":"2026-12-07"},
             "top_themes":["fees"],"weekly_pulse":"pulse","identified_fee_issue":"FX",
             "fee_evidence_count":1,"explanation_bullets":["clear"],"source_links":["https://kuvera.in/a","https://kuvera.in/b"]}
    env=approved_envelope(payload)
    assert env["approval"]["approved"] is True
    assert env["approval"]["payload_sha256"]==payload_fingerprint(payload)
    assert env["approval"]["email_auto_send"] is False
    assert env["approval"]["scope"]==["append_internal_note","create_gmail_draft_only"]

def test_unconfigured_connectors_are_marked_simulated(monkeypatch):
    monkeypatch.delenv("KUVERA_NOTION_MCP_BRIDGE_URL",raising=False)
    monkeypatch.delenv("KUVERA_GMAIL_MCP_BRIDGE_URL",raising=False)
    env=approved_envelope({"period":{"end":"2026-12-07"},"weekly_pulse":"p",
        "explanation_bullets":[],"source_links":[]})
    result=publish_approved(env)
    assert result["notion_append"]["mode"]=="simulation"
    assert result["gmail_draft"]["mode"]=="simulation"
    assert "no external write" in result["notion_append"]["message"]


def test_optional_action_runs_only_selected_destination(monkeypatch):
    from src.publishing import run_optional_actions
    monkeypatch.delenv("KUVERA_NOTION_MCP_BRIDGE_URL",raising=False)
    monkeypatch.delenv("KUVERA_GMAIL_MCP_BRIDGE_URL",raising=False)
    env=approved_envelope({"period":{"end":"2026-12-07"},"weekly_pulse":"p",
        "explanation_bullets":[],"source_links":[]})
    result=run_optional_actions(env,["notion_append"])
    assert list(result)==["notion_append"]
    assert result["notion_append"]["status"]=="simulated"

def test_optional_action_rejects_tampered_payload():
    from src.publishing import run_optional_actions
    env=approved_envelope({"period":{"end":"2026-12-07"},"weekly_pulse":"approved"})
    env["payload"]["weekly_pulse"]="changed after approval"
    try:
        run_optional_actions(env,["gmail_draft"])
    except ValueError as exc:
        assert "fingerprint" in str(exc)
    else:
        raise AssertionError("tampered payload must not execute")
