from datetime import datetime, timezone
import hashlib
import json
import os
import urllib.request

def build_publish_payload(date_value, start, end, themes, pulse_text, fee_issue, fee_output):
    return {
        "date": str(date_value),
        "period": {"start": str(start), "end": str(end)},
        "top_themes": [t["theme"] for t in themes.get("top_themes", [])[:3]],
        "weekly_pulse": pulse_text,
        "identified_fee_issue": fee_issue.get("label") if fee_issue else None,
        "fee_evidence_count": fee_issue.get("evidence_count", 0) if fee_issue else 0,
        "explanation_bullets": fee_output.get("bullets", []) if fee_output.get("status")=="grounded" else [],
        "source_links": [s["url"] for s in fee_output.get("sources", [])] if fee_output.get("status")=="grounded" else [],
    }

def payload_fingerprint(payload):
    canonical=json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(",",":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

def approved_envelope(payload, approver="user"):
    return {
        "approval": {
            "approved": True,
            "approved_by": approver,
            "approved_at": datetime.now(timezone.utc).isoformat(),
            "payload_sha256": payload_fingerprint(payload),
            "scope": ["append_internal_note", "create_gmail_draft_only"],
            "email_auto_send": False,
        },
        "payload": payload,
    }

def _post_json(endpoint, data, timeout=15):
    req=urllib.request.Request(endpoint, data=json.dumps(data,ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type":"application/json","Accept":"application/json"}, method="POST")
    with urllib.request.urlopen(req,timeout=timeout) as response:
        body=response.read().decode("utf-8","replace")
        return {"http_status":response.status,"response":body[:4000],"status":"complete"}

def run_optional_actions(envelope, selected):
    """Execute only individually selected optional actions on an approved envelope. Never sends email."""
    if not envelope.get("approval",{}).get("approved"):
        raise ValueError("Explicit approval is required before external actions.")
    if envelope["approval"].get("payload_sha256") != payload_fingerprint(envelope.get("payload",{})):
        raise ValueError("Approval fingerprint does not match the exact payload.")
    results={}
    payload=envelope["payload"]
    if "notion_append" in selected:
        endpoint=os.getenv("KUVERA_NOTION_MCP_BRIDGE_URL","").strip()
        if not endpoint:
            results["notion_append"]={"mode":"simulation","status":"simulated","message":"Notion bridge URL is not configured; no external write occurred; no document was changed."}
        else:
            try:
                results["notion_append"]={"mode":"live_bridge",**_post_json(endpoint,{"action":"append_note","approval":envelope["approval"],"payload":payload})}
            except Exception as e:
                results["notion_append"]={"mode":"live_bridge","status":"error","message":str(e)}
    if "gmail_draft" in selected:
        endpoint=os.getenv("KUVERA_GMAIL_MCP_BRIDGE_URL","").strip()
        if not endpoint:
            results["gmail_draft"]={"mode":"simulation","status":"simulated","message":"Gmail bridge URL is not configured; no draft was created and nothing was sent."}
        else:
            subject=f'Weekly Product Pulse — {payload["period"]["end"]}'
            body=payload["weekly_pulse"]
            if payload.get("explanation_bullets"):
                body+="\\n\\nCustomer fee clarification (evidence-grounded):\\n"+"\\n".join("- "+x for x in payload["explanation_bullets"])
            if payload.get("source_links"):
                body+="\\n\\nSources:\\n"+"\\n".join(payload["source_links"])
            try:
                results["gmail_draft"]={"mode":"live_bridge",**_post_json(endpoint,{
                    "action":"create_draft_only","approval":envelope["approval"],
                    "subject":subject,"body":body,"send":False,"never_send":True})}
            except Exception as e:
                results["gmail_draft"]={"mode":"live_bridge","status":"error","message":str(e)}
    return results

def publish_approved(envelope):
    """Backward-compatible wrapper; optional actions remain independently selectable in UI."""
    return run_optional_actions(envelope, ["notion_append","gmail_draft"])

def append_audit_record(path, envelope, results):
    record={"timestamp_utc":datetime.now(timezone.utc).isoformat(),
            "payload_sha256":envelope["approval"]["payload_sha256"],
            "approval":envelope["approval"],"results":results}
    with open(path,"a",encoding="utf-8") as f:
        f.write(json.dumps(record,ensure_ascii=False)+"\\n")
    return record
