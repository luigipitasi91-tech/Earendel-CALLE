import copy
import pytest
from app.na0mi_hermes_adapter import evaluate_earendel_fixture

STAMP="2026-11-29T15:10:00Z"
def fixture():
    return {
        "task_id":"na0mi-proof-001",
        "trace_id":"trace-proof-001",
        "input_scope":"synthetic-public-demo",
        "contract":{
            "objective":"Synthetic appointment confirmation demonstration",
            "success_conditions":[
                {"key":"date","description":"Synthetic correct day","required":True},
                {"key":"fee","description":"Synthetic no additional fee","required":True}
            ]
        },
        "evidence":[
            {"requirement_key":"date","text":"Fictional source confirms the requested date","source":"synthetic_fixture","classification":"SUPPORTING","explicit":True},
            {"requirement_key":"fee","text":"Fictional source confirms no extra fee","source":"synthetic_fixture","classification":"SUPPORTING","explicit":True}
        ],
        "simulated_transport_completed":True
    }

def run(x): return evaluate_earendel_fixture(x,timestamp=STAMP)

def test_original_verifier_synthetic_success_not_real_success():
    r=run(fixture())
    assert r["result"]["simulated_goal_state"]=="VERIFIED_SUCCESS"
    assert r["result"]["real_world_outcome_verified"] is False
    assert r["result"]["external_action_authorized"] is False
    assert r["business_outcome_verified"] is False
    assert r["actual_provider_calls"]==0
    assert r["cost_usd"] is None
    assert r["status"]=="PASS_SYNTHETIC_EVALUATION_ONLY"
    assert r["engine_id"]=="earendel_verify"
    assert r["schema"]=="na0mi.earendel-hermes.candidate/1"
    assert "Fictional source" not in str(r)
def test_original_verifier_partial():
    f=fixture();f["evidence"].pop()
    assert run(f)["result"]["simulated_goal_state"]=="PARTIAL"
def test_original_verifier_unknown():
    f=fixture();f["evidence"]=[]
    assert run(f)["result"]["simulated_goal_state"]=="UNKNOWN"
def test_original_verifier_failed_on_contradiction():
    f=fixture();f["evidence"][1]["classification"]="CONTRADICTING"
    assert run(f)["result"]["simulated_goal_state"]=="FAILED"
def test_original_verifier_incomplete_transport_never_success():
    f=fixture();f["simulated_transport_completed"]=False
    assert run(f)["result"]["simulated_goal_state"]=="PARTIAL"
def test_trace_and_hash_binding():
    a=run(fixture());f=fixture();f["trace_id"]="trace-proof-002";b=run(f)
    assert a["receipt_sha256"]!=b["receipt_sha256"]
    assert a["input_sha256"]!=b["input_sha256"]
def test_determinism_with_fixed_timestamp():
    assert run(fixture())==run(fixture())
@pytest.mark.parametrize("wrong", [None,123,{},[], "123", True])
def test_no_false_identity_type(wrong):
    f=fixture();f["trace_id"]=wrong
    with pytest.raises(ValueError,match="INVALID_IDENTIFIERS"):run(f)
def test_no_extra_fields():
    f=fixture();f["approved"]=True
    with pytest.raises(ValueError,match="INVALID_INPUT_SCHEMA"):run(f)
def test_no_real_scope():
    f=fixture();f["input_scope"]="private-production-data"
    with pytest.raises(ValueError,match="SCOPE_OR_TRANSPORT_DENIED"):run(f)
def test_no_untrusted_evidence_source():
    f=fixture();f["evidence"][0]["source"]="real_transcript"
    with pytest.raises(ValueError,match="UNTRUSTED_EVIDENCE_REJECTED"):run(f)
def test_no_unknown_requirement_key():
    f=fixture();f["evidence"][0]["requirement_key"]="another-key"
    with pytest.raises(ValueError,match="UNTRUSTED_EVIDENCE_REJECTED"):run(f)
def test_no_secret_in_evidence():
    f=fixture();f["evidence"][0]["text"]="Please send api_key=confidentialvalue"
    with pytest.raises(ValueError,match="UNTRUSTED_EVIDENCE_REJECTED"):run(f)
def test_empty_required_rejected():
    f=fixture();f["contract"]["success_conditions"]=[]
    with pytest.raises(ValueError,match="INVALID_REQUIREMENTS"):run(f)
def test_optional_only_rejected():
    f=fixture();f["contract"]["success_conditions"][0]["required"]=False;f["contract"]["success_conditions"][1]["required"]=False
    with pytest.raises(ValueError,match="INVALID_REQUIRED_KEYS"):run(f)
def test_duplicate_keys_rejected():
    f=fixture();f["contract"]["success_conditions"][1]["key"]="date"
    with pytest.raises(ValueError,match="INVALID_REQUIRED_KEYS"):run(f)
def test_fake_explicit_string_rejected():
    f=fixture();f["evidence"][0]["explicit"]="false"
    with pytest.raises(ValueError,match="UNTRUSTED_EVIDENCE_REJECTED"):run(f)
def test_nonboolean_transport_rejected():
    f=fixture();f["simulated_transport_completed"]=1
    with pytest.raises(ValueError,match="SCOPE_OR_TRANSPORT_DENIED"):run(f)
def test_zero_provider_calls_is_distinct_from_billed_cost():
    r=run(fixture())
    assert r["actual_provider_calls"]==0 and r["cost_usd"] is None
