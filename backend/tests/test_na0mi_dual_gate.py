from copy import deepcopy
import pytest
from app.na0mi_dual_gate import evaluate_synthetic_pair
def fixtures():
 a={"engine_id":"wolf_braincore","task_id":"dual-task-001","trace_id":"trace-dual-001","schema":"na0mi.wolf-hermes.candidate/2","input_scope":"synthetic-public-demo","status":"PASS_EVALUATION_ONLY","authorization_to_execute":False,"business_outcome_verified":False,"result":{"execution_verified":False}}
 b={"engine_id":"earendel_verify","task_id":"dual-task-001","trace_id":"trace-dual-001","schema":"na0mi.earendel-hermes.candidate/1","input_scope":"synthetic-public-demo","status":"PASS_SYNTHETIC_EVALUATION_ONLY","authorization_to_execute":False,"business_outcome_verified":False,"actual_provider_calls":0,"result":{"real_world_outcome_verified":False}}
 return [a,b]
def check(x):return evaluate_synthetic_pair(x,"dual-task-001")
def test_good_synthetic_pair_still_no_production_claim():
 r=check(fixtures())
 assert r["engine_count"]==2
 assert r["production_hermes_verified"] is False
 assert r["na0mi_windows_runtime_verified"] is False
 assert r["real_world_outcome_verified"] is False
@pytest.mark.parametrize("receipts",[[],[fixtures()[0]],[fixtures()[0],fixtures()[0]],[None,fixtures()[1]]])
def test_wrong_count_or_duplicate(receipts):
 with pytest.raises(ValueError):check(receipts)
def test_different_task_rejected():
 p=fixtures();p[1]["task_id"]="another-task"
 with pytest.raises(ValueError,match="TASK_BINDING_MISMATCH"):check(p)
def test_mixed_trace_rejected():
 p=fixtures();p[1]["trace_id"]="other-trace"
 with pytest.raises(ValueError,match="TRACE_LINK_MISMATCH"):check(p)
def test_false_external_auth_rejected():
 p=fixtures();p[0]["authorization_to_execute"]=True
 with pytest.raises(ValueError,match="SYNTHETIC_SCOPE_OR_AUTHORIZATION_INVALID"):check(p)
def test_false_business_success_rejected():
 p=fixtures();p[1]["business_outcome_verified"]=True
 with pytest.raises(ValueError,match="SYNTHETIC_SCOPE_OR_AUTHORIZATION_INVALID"):check(p)
def test_earendel_fake_real_outcome_rejected():
 p=fixtures();p[1]["result"]["real_world_outcome_verified"]=True
 with pytest.raises(ValueError,match="EARENDEL_EVALUATION_INVALID"):check(p)
def test_phone_call_count_nonzero_rejected():
 p=fixtures();p[1]["actual_provider_calls"]=1
 with pytest.raises(ValueError,match="EARENDEL_EVALUATION_INVALID"):check(p)
def test_wrong_schema_rejected():
 p=fixtures();p[0]["schema"]="fake"
 with pytest.raises(ValueError,match="WOLF_EVALUATION_INVALID"):check(p)
