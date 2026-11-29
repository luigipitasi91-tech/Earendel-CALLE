import { evaluateWolfForHermes, verifyCandidateReceipt } from '../../wolf/integrations/na0mi-hermes-candidate.mjs';
const result=evaluateWolfForHermes({
 task_id:'na0mi-dual-ci-001',trace_id:'trace-dual-ci-001',input_scope:'synthetic-public-demo',
 request:'Create an evidence-backed plan for verifying a synthetic appointment change with no additional charge, keeping authorization separate from outcome verification.'
},()=>new Date('2026-11-29T15:10:00.000Z'));
if(!verifyCandidateReceipt(result))throw Error('WOLF_RECEIPT_INVALID');
if(result.result.execution_verified!==false||result.authorization_to_execute!==false)throw Error('FALSE_AUTHORIZATION');
process.stdout.write(JSON.stringify(result));
