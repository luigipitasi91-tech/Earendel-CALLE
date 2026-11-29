"""CI-only bridge from two independently executed original code engines to offline HERMES gate.

No production identity, no paid provider, no real-world business proof.
The offline gate validates structure and fields, not sender authentication.
"""
import hashlib
import json

def convert_to_offline_hermes(candidate, *, engine_id, measured_latency_ms):
    if type(measured_latency_ms) is not int or measured_latency_ms < 0 or measured_latency_ms > 120000:
        raise ValueError("MISSING_OR_BAD_LATENCY_MEASUREMENT")
    if not isinstance(candidate, dict) or candidate.get('engine_id') != engine_id or candidate.get('input_scope')!='synthetic-public-demo':
        raise ValueError('BAD_SOURCE_RECEIPT')
    if candidate.get('authorization_to_execute') is not False or candidate.get('business_outcome_verified') is not False:
        raise ValueError('FALSE_ACTION_OR_REAL_WORLD_CLAIM')
    if engine_id=='wolf_braincore':
        result=candidate.get('result')
        if not isinstance(result,dict) or candidate.get('schema')!='na0mi.wolf-hermes.candidate/2' or candidate.get('status')!='PASS_EVALUATION_ONLY':
            raise ValueError('WOLF_SCHEMA')
        if result.get('execution_verified') is not False or result.get('approval_granted') is not False:
            raise ValueError('WOLF_FALSE_APPROVAL')
        if result.get('evaluation_verdict') not in ('PROMOTE','HOLD','REJECT'):
            raise ValueError('WOLF_VERDICT')
        result_summary={'kind':'WOLF_PLAN_QUALITY_ONLY','verdict':result['evaluation_verdict'],
                        'execution_verified':False,'sender_authenticated':False}
        evidence='synthetic-source:original-wolf-ci'
    elif engine_id=='earendel_verify':
        result=candidate.get('result')
        if not isinstance(result,dict) or candidate.get('schema')!='na0mi.earendel-hermes.candidate/1' or candidate.get('status')!='PASS_SYNTHETIC_EVALUATION_ONLY':
            raise ValueError('EARENDEL_SCHEMA')
        if candidate.get('actual_provider_calls')!=0 or result.get('real_world_outcome_verified') is not False or result.get('external_action_authorized') is not False:
            raise ValueError('EARENDEL_FALSE_OUTCOME')
        unsigned={k:v for k,v in candidate.items() if k!='receipt_sha256'}
        computed=hashlib.sha256(json.dumps(unsigned,sort_keys=True,separators=(',', ':'),ensure_ascii=False).encode('utf-8')).hexdigest()
        if candidate.get('receipt_sha256') != computed:
            raise ValueError('EARENDEL_RECEIPT_MODIFIED')
        result_summary={'kind':'EARENDEL_SYNTHETIC_VERIFIER_ONLY',
                        'synthetic_verdict':result.get('simulated_goal_state'),
                        'real_world_outcome_verified':False,'sender_authenticated':False}
        evidence='synthetic-source:original-earendel-ci'
    else:
        raise ValueError('UNAUTHORIZED_ENGINE')
    timestamp=candidate.get('timestamp')
    if not isinstance(timestamp,str) or not timestamp.endswith('Z'):
        raise ValueError('INVALID_CANDIDATE_TIMESTAMP')
    # WOLF emits milliseconds; Earendel emits seconds.
    if '.' in timestamp:
        timestamp=timestamp.split('.')[0]+'Z'
    return {
        'schema':'na0mi.engine-receipt/1.0',
        'task_id':candidate['task_id'],'engine_id':engine_id,
        'input_scope':'synthetic-public-demo','result':result_summary,
        'evidence':[evidence],'status':'PASS','timestamp':timestamp,
        'latency_ms':measured_latency_ms,'cost_usd':0,'errors':[]
    }
