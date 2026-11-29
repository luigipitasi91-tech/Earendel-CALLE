"""CI only: executes actual checked-out WOLF Node and Earendel Python code."""
import json
from pathlib import Path
import subprocess
from app.na0mi_hermes_adapter import evaluate_earendel_fixture
from app.na0mi_dual_gate import evaluate_synthetic_pair

root=Path(__file__).resolve().parents[2]
script=root/"backend"/"scripts"/"na0mi_wolf_runner.mjs"
wolf= root/"wolf"/"integrations"/"na0mi-hermes-candidate.mjs"
if not wolf.is_file():
    raise SystemExit("NOT_RUN: PINNED_WOLF_SOURCE_MISSING")
p=subprocess.run(["node",str(script)],capture_output=True,text=True,timeout=20,check=True)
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
earendel=evaluate_earendel_fixture(evidence,timestamp="2026-11-29T15:10:00Z")
summary=evaluate_synthetic_pair([wolf_receipt,earendel],"na0mi-dual-ci-001")
if summary["status"]!="PASS_SYNTHETIC_CODE_EXECUTION_ONLY":
    raise SystemExit("CI_FAIL")
print(json.dumps(summary,sort_keys=True))
