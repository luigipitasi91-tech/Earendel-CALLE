"""Strict two-engine synthetic *CI* gate. Not production HERMES authorization."""
from __future__ import annotations
from typing import Any
import re

def evaluate_synthetic_pair(receipts: list[dict[str, Any]], expected_task_id: str) -> dict[str, Any]:
    if not isinstance(expected_task_id,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{2,99}",expected_task_id):
        raise ValueError("TASK_ID_REQUIRED")
    if not isinstance(receipts,list) or len(receipts)!=2 or not all(isinstance(x,dict) for x in receipts):
        raise ValueError("TWO_DISTINCT_RECEIPTS_REQUIRED")
    engine_ids=[x.get("engine_id") for x in receipts]
    if set(engine_ids)!={"wolf_braincore","earendel_verify"} or len(set(engine_ids))!=2:
        raise ValueError("ENGINE_IDENTITY_MISMATCH")
    if any(x.get("task_id")!=expected_task_id for x in receipts):
        raise ValueError("TASK_BINDING_MISMATCH")
    if any(x.get("input_scope")!="synthetic-public-demo" or x.get("authorization_to_execute") is not False or x.get("business_outcome_verified") is not False for x in receipts):
        raise ValueError("SYNTHETIC_SCOPE_OR_AUTHORIZATION_INVALID")
    by_engine={x["engine_id"]:x for x in receipts}
    wolf=by_engine["wolf_braincore"];ear=by_engine["earendel_verify"]
    if wolf.get("schema")!="na0mi.wolf-hermes.candidate/2" or wolf.get("status")!="PASS_EVALUATION_ONLY" or wolf.get("result",{}).get("execution_verified") is not False:
        raise ValueError("WOLF_EVALUATION_INVALID")
    if ear.get("schema")!="na0mi.earendel-hermes.candidate/1" or ear.get("status")!="PASS_SYNTHETIC_EVALUATION_ONLY" or ear.get("result",{}).get("real_world_outcome_verified") is not False or ear.get("actual_provider_calls")!=0:
        raise ValueError("EARENDEL_EVALUATION_INVALID")
    if wolf.get("trace_id")!=ear.get("trace_id"):
        raise ValueError("TRACE_LINK_MISMATCH")
    # This is NOT an authenticated receipt verifier: source CI independently validates
    # WOLF's receipt integrity, and Earendel hashes its receipt; no issuer keys.
    return {"test_task_id":expected_task_id,"status":"PASS_SYNTHETIC_CODE_EXECUTION_ONLY",
            "engines":engine_ids,"engine_count":2,"provider_calls":0,
            "real_world_outcome_verified":False,"external_action_authorized":False,
            "production_hermes_verified":False,"na0mi_windows_runtime_verified":False}
