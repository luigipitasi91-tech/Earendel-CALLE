"""NA0MI experimental hardened *offline* receipt policy.
Not a runtime HERMES integration, source verifier, or general DLP guarantee.
Snapshot of local standalone artifact for CROSS-REPO CI ONLY. Never deploy.
"""
import hashlib
import json
import math
import re
from datetime import datetime, timedelta, timezone

SCHEMA = 'na0mi.engine-receipt/1.0'
FIELDS = frozenset({'schema', 'task_id', 'engine_id', 'input_scope', 'result',
                    'evidence', 'status', 'timestamp', 'latency_ms', 'cost_usd', 'errors'})
ALLOWED = {'PASS', 'FAIL', 'NOT_RUN'}
SECRETS = re.compile(r'(?i)(?:sk-[a-z0-9_-]{10,}|bearer\s+[a-z0-9._~+/-]{8,}|(?:password|client_secret|api[_-]?key)\s*[=:]\s*[^\s;,]+|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)')

def as_json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)

def digest(obj):
    return hashlib.sha256(as_json(obj).encode('utf8')).hexdigest()

def verify_bundle(bundle, *, permitted_engines=('research', 'quality'), expected_task='synthetic-task-001',
                  now='2026-11-29T12:00:00Z', max_age_seconds=300, max_cost_usd=0):
    """Fail closed, result contains only generic error codes and safe receipts hashes."""
    errors = []
    if not isinstance(bundle, dict) or set(bundle) != {'task_id', 'expected_engines', 'receipts'}:
        return {'status':'FAIL', 'errors':['BAD_BUNDLE_SCHEMA']}
    if bundle.get('task_id') != expected_task or type(bundle.get('task_id')) is not str:
        return {'status':'FAIL','errors':['WRONG_TASK_ID']}
    expected = list(permitted_engines)
    if not expected or len(set(expected)) < 2:
        return {'status':'FAIL','errors':['INVALID_POLICY']}
    actual_expected=bundle.get('expected_engines')
    if not isinstance(actual_expected,list) or actual_expected != expected:
        return {'status':'FAIL','errors':['UNAUTHORIZED_ENGINE_SET']}
    receipts=bundle.get('receipts')
    if not isinstance(receipts,list) or len(receipts)!=len(expected):
        return {'status':'FAIL','errors':['INCOMPLETE_RECEIPTS']}
    try:
        now_dt = datetime.fromisoformat(now.replace('Z', '+00:00'))
        assert now_dt.tzinfo is not None
    except (ValueError, AssertionError):
        raise ValueError('invalid local policy clock')
    seen=set(); hashes=[]
    for i,r in enumerate(receipts):
        if not isinstance(r,dict) or set(r)!=FIELDS:
            errors.append('RECEIPT_SCHEMA');continue
        try:
            payload=as_json(r)
        except (TypeError,ValueError):
            errors.append('NON_JSON_DATA');continue
        if SECRETS.search(payload):
            errors.append('SENSITIVE_DATA');continue
        engine=r.get('engine_id')
        if not isinstance(engine,str) or engine not in expected:
            errors.append('UNKNOWN_ENGINE');continue
        if engine in seen:
            errors.append('DUPLICATE_ENGINE');continue
        seen.add(engine)
        if r.get('schema')!=SCHEMA or r.get('task_id')!=expected_task:
            errors.append('WRONG_SCHEMA_OR_TASK')
        if r.get('input_scope')!='synthetic-public-demo':
            errors.append('UNAPPROVED_INPUT_SCOPE')
        status=r.get('status')
        if status not in ALLOWED:
            errors.append('UNKNOWN_STATUS')
        if status != 'PASS':
            errors.append('NOT_ALL_ENGINES_PASS')
        if not isinstance(r.get('result'),dict) or not r.get('result'):
            errors.append('EMPTY_RESULT')
        evidence=r.get('evidence')
        if not isinstance(evidence,list) or not evidence or any(not isinstance(e,str) or not e.startswith('synthetic-source:') or len(e)>256 for e in evidence):
            errors.append('EVIDENCE_MISSING_OR_WRONG_SCOPE')
        if not isinstance(r.get('errors'),list) or r['errors']:
            errors.append('ERROR_LIST_NOT_EMPTY')
        cost=r.get('cost_usd');latency=r.get('latency_ms')
        if type(cost) not in (int,float) or not math.isfinite(cost) or cost < 0 or cost > max_cost_usd:
            errors.append('COST_POLICY')
        if type(latency) is not int or latency < 0 or latency > 120000:
            errors.append('LATENCY_POLICY')
        ts=r.get('timestamp')
        try:
            if type(ts) is not str or not ts.endswith('Z'): raise ValueError()
            d=datetime.fromisoformat(ts.replace('Z','+00:00'))
            if d.tzinfo is None or d > now_dt + timedelta(seconds=5) or d < now_dt - timedelta(seconds=max_age_seconds):
                errors.append('STALE_OR_FUTURE_TIMESTAMP')
        except ValueError:
            errors.append('INVALID_TIMESTAMP')
        hashes.append(digest(r))
    if seen != set(expected):
        errors.append('ENGINE_REPLIES_MISMATCH')
    errors=sorted(set(errors))
    return {'status':'PASS' if not errors else 'FAIL','errors':errors,'receipts_verified':len(hashes) if not errors else 0,
            'receipt_digests':hashes if not errors else [], 'scope':'SYNTHETIC_OFFLINE_CONTRACT_ONLY'}
