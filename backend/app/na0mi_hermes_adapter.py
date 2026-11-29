"""Experimental NA0MI adapter to EXISTING Earendel verify_goal. Synthetic fixtures only.

DO NOT use this module to place calls, authenticate a sender, or claim real goal success.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import re
from typing import Any

from .models import GoalContract, EvidenceItem
from .verify import verify_goal

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,99}$")
_SECRET = re.compile(r"(?:sk-[A-Za-z0-9_-]{10,}|Bearer\s+[A-Za-z0-9._~+/-]{8,}|(?:password|client_secret|api[_-]?key)\s*[=:]\s*[^\s;,]+)", re.I)

def _digest(obj: dict[str, Any]) -> str:
    return sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf8")).hexdigest()

def _text(v: Any, max_len: int = 400) -> bool:
    return isinstance(v,str) and 0 < len(v.strip()) <= max_len and _SECRET.search(v) is None

def evaluate_earendel_fixture(task: dict[str, Any], *, timestamp: str | None = None) -> dict[str, Any]:
    """Perform a zero-provider-call simulated verification; produce one candidate receipt.

    The caller supplies an explicit synthetic fixture. All evidence is UNTRUSTED test
    input and cannot establish any real-world fact, regardless of the verdict.
    """
    if not isinstance(task,dict) or set(task)!={"task_id","trace_id","input_scope","contract","evidence","simulated_transport_completed"}:
        raise ValueError("INVALID_INPUT_SCHEMA")
    if any(not isinstance(task[k],str) or not _ID.fullmatch(task[k]) for k in ("task_id","trace_id")):
        raise ValueError("INVALID_IDENTIFIERS")
    if task["input_scope"]!="synthetic-public-demo" or type(task["simulated_transport_completed"]) is not bool:
        raise ValueError("SCOPE_OR_TRANSPORT_DENIED")
    raw_contract=task["contract"]
    raw_evidence=task["evidence"]
    if not isinstance(raw_contract,dict) or set(raw_contract)!={"objective","success_conditions"}:
        raise ValueError("INVALID_CONTRACT_SCHEMA")
    if not _text(raw_contract["objective"],500):
        raise ValueError("INVALID_OBJECTIVE")
    reqs=raw_contract["success_conditions"]
    if not isinstance(reqs,list) or not 1<=len(reqs)<=10:
        raise ValueError("INVALID_REQUIREMENTS")
    if any(not isinstance(x,dict) or set(x)!={"key","description","required"} or not _text(x["key"],60) or not _ID.fullmatch(x["key"]) or not _text(x["description"],250) or type(x["required"]) is not bool for x in reqs):
        raise ValueError("INVALID_REQUIREMENT_FIELDS")
    keys=[x["key"] for x in reqs]
    if len(set(keys))!=len(keys) or not any(x["required"] for x in reqs):
        raise ValueError("INVALID_REQUIRED_KEYS")
    if not isinstance(raw_evidence,list) or len(raw_evidence)>30:
        raise ValueError("INVALID_EVIDENCE")
    for x in raw_evidence:
        if not isinstance(x,dict) or set(x)!={"requirement_key","text","source","classification","explicit"}:
            raise ValueError("INVALID_EVIDENCE_SCHEMA")
        if x["requirement_key"] not in keys or x["source"]!="synthetic_fixture" or not _text(x["text"],500) or type(x["explicit"]) is not bool or x["classification"] not in ("SUPPORTING","CONTRADICTING","NEUTRAL_OR_INSUFFICIENT"):
            raise ValueError("UNTRUSTED_EVIDENCE_REJECTED")
    contract=GoalContract(objective=raw_contract["objective"],success_conditions=reqs)
    evidence=[EvidenceItem(**x) for x in raw_evidence]
    result=verify_goal(contract,evidence,task["simulated_transport_completed"])
    if timestamp is None:
        timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
    if not isinstance(timestamp,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",timestamp):
        raise ValueError("INVALID_TIMESTAMP")
    # No input evidence text is retained in receipt; no external provider call is made.
    data={
        "schema":"na0mi.earendel-hermes.candidate/1",
        "task_id":task["task_id"],"trace_id":task["trace_id"],
        "engine_id":"earendel_verify","input_scope":"synthetic-public-demo",
        "status":"PASS_SYNTHETIC_EVALUATION_ONLY","timestamp":timestamp,
        "result":{"simulated_goal_state":result.state.value,
                  "verified_required_keys":result.verified,
                  "missing_required_keys":result.missing,
                  "contradicted_keys":result.contradicted,
                  "real_world_outcome_verified":False,
                  "external_action_authorized":False},
        "evidence":["synthetic-fixture:earendel-original-verifier"],
        "cost_usd":None,"actual_provider_calls":0,
        "authorization_to_execute":False,"business_outcome_verified":False,
        "input_sha256":_digest(task)
    }
    return {**data,"receipt_sha256":_digest(data)}
