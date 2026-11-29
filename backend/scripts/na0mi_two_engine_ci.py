"""CI only: executes actual checked-out WOLF Node and Earendel Python code."""
import json
from pathlib import Path
import subprocess
from app.na0mi_hermes_adapter import evaluate_earendel_fixture
from app.na0mi_dual_gate import evaluate_synthetic_pair
from app.na0mi_hermes_offline_bridge import convert_to_offline_hermes
import sys
import time
from copy import deepcopy

root=Path(__file__).resolve().parents[2]
script=root/"backend"/"scripts"/"na0mi_wolf_runner.mjs"
wolf= root/"wolf"/"integrations"/"na0mi-hermes-candidate.mjs"
if not wolf.is_file():
    raise SystemExit("NOT_RUN: PINNED_WOLF_SOURCE_MISSING")
start_wolf=time.perf_counter_ns()
p=subprocess.run(["node",str(script)],capture_output=True,text=True,timeout=20,check=True)
latency_wolf=max(0,(time.perf_counter_ns()-start_wolf)//1_000_000)
wolf_receipt=json.loads(p.stdout)
evidence={
 "task_id":"na0mi-dual-ci-001","trace_id":"trace-dual-ci-001",
 "input_scope":"synthetic-public-demo",
 "contract":{"objective":"Synthetic appointment verification fixture",
   "success_conditions":[
      {"key":"date","description":"Fictional appointment is changed","required":True},
      {"key":"fee","description":"Fictional appointment has no extra charge","required":True}
   ]},
 "evidence":[
    {"requirement_key":"date","text":"Test fixture: date confirmed","source":"synthetic_fixture","classification":"SUPPORTING","explicit":True},
    {"requirement_key":"fee","text":"Test fixture: no fee confirmed","source":"synthetic_fixture","classification":"SUPPORTING","explicit":True}
 ],
 "simulated_transport_completed":True
}
start_earendel=time.perf_counter_ns()
earendel=evaluate_earendel_fixture(evidence,timestamp="2026-11-29T15:10:00Z")
latency_earendel=max(0,(time.perf_counter_ns()-start_earendel)//1_000_000)
summary=evaluate_synthetic_pair([wolf_receipt,earendel],"na0mi-dual-ci-001")
if summary["status"]!="PASS_SYNTHETIC_CODE_EXECUTION_ONLY":
    raise SystemExit("CI_FAIL")

# Load *historical offline policy snapshot*, NOT production HERMES.
sys.path.insert(0,str(root/"backend"/"tests"/"fixtures"))
from receipt_gate_v2_snapshot import verify_bundle

engine_order=["wolf_braincore","earendel_verify"]
receipts=[
 convert_to_offline_hermes(wolf_receipt,engine_id=engine_order[0],measured_latency_ms=latency_wolf),
 convert_to_offline_hermes(earendel,engine_id=engine_order[1],measured_latency_ms=latency_earendel)
]
bundle={"task_id":"na0mi-dual-ci-001","expected_engines":engine_order,"receipts":receipts}
policy=dict(permitted_engines=engine_order,expected_task="na0mi-dual-ci-001",now="2026-11-29T15:10:00Z",max_age_seconds=300,max_cost_usd=0)
actual=verify_bundle(bundle,**policy)
if actual["status"]!="PASS" or actual["receipts_verified"]!=2:
    raise SystemExit("OFFLINE_HERMES_GATE_REJECTED:"+",".join(actual["errors"]))
negative={}
bad_cases={
 "missing_second": {"task_id":bundle["task_id"],"expected_engines":engine_order,"receipts":receipts[:1]},
 "duplicate_engine": {"task_id":bundle["task_id"],"expected_engines":engine_order,"receipts":[receipts[0],receipts[0]]},
 "wrong_task": {"task_id":bundle["task_id"],"expected_engines":engine_order,"receipts":[dict(receipts[0],task_id="other-task"),receipts[1]]},
 "wrong_scope": {"task_id":bundle["task_id"],"expected_engines":engine_order,"receipts":[dict(receipts[0],input_scope="production-private"),receipts[1]]},
 "wrong_time": {"task_id":bundle["task_id"],"expected_engines":engine_order,"receipts":[dict(receipts[0],timestamp="2026-11-28T15:10:00Z"),receipts[1]]},
 "secret_like": {"task_id":bundle["task_id"],"expected_engines":engine_order,"receipts":[dict(receipts[0],evidence=["synthetic-source:password=should-not-pass"]),receipts[1]]},
 "cost_violation": {"task_id":bundle["task_id"],"expected_engines":engine_order,"receipts":[dict(receipts[0],cost_usd=1),receipts[1]]},
}
for name,case in bad_cases.items():
    outcome=verify_bundle(case,**policy)
    if outcome["status"]!="FAIL":
        raise SystemExit("FAIL_OPEN_NEGATIVE:"+name)
    negative[name]="FAIL_CLOSED"
summary["offline_hermes_gate_snapshot"]="PASS"
summary["offline_hermes_receipts_verified"]=2
summary["offline_hermes_negative_cases"]=negative
summary["measured_ci_latencies_ms"]={"wolf_subprocess":latency_wolf,"earendel_verifier":latency_earendel}
summary["production_hermes_verified"]=False
print(json.dumps(summary,sort_keys=True))

