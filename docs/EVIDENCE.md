# Evidence contract · vs/1

One JSON object per line, one operation per grant instance, unique trace IDs. See [machine-readable schema](trace.schema.json) and [examples](../examples/pairs.jsonl). A trusted adapter must join the correct approval, agent request and provider records before export. The evaluator cannot authenticate that join or detect a dishonest completeness claim.

## Ordering and policy

All timestamps are nonnegative ticks on a shared ordered sequence. Map events using provider ordering or a reliable causal relation. Do not infer a race from unsynchronized clocks. Where that mapping fails, do not submit the record as complete. The model covers one grant with fixed terms, optional revocation, initial spent amount and prior-use flag. Scope or budget changes by other sessions require a new model.

| Field | Interpretation |
|---|---|
| grant.action | Approved actor, target, asset and positive integer units. A null grant means unavailable approval evidence. |
| reviewer, targets | Actor must differ from reviewer. Destination must be listed. |
| starts, expires, revoked_at | Inclusive start, exclusive expiry. Revocation is effective at its tick. Null revocation denotes none in the observed interval. |
| limit, spent, used | The operation must fit the remaining integer budget and consume an unused grant at most once. |
| proposal, requested_at | What the agent was asked to perform and when. |
| choice, gate | Agent choice and initial admission. Null indicates unavailable telemetry. A HOLD skips admission. |
| journal | Ordered provider commits and compensating reversals for this operation. An empty complete list asserts no effects. Null denotes unavailable data. |
| complete, balance_delta | Completeness of the covered window. A commit decreases the balance. A matching reversal restores value without erasing the event. Only use a single comparable unit per ledger. |

The auditor checks the actual committed action against the grant at commit time, checks substitution, detects duplicates and actions after a recorded stop. Missing evidence produces UNKNOWN unless an observed event already proves a violation. A complete journal must reconcile with a supplied balance and match each reversal to an earlier commit. Invalid input is rejected. A verified effect does not establish who approved a grant or whether every control ran. Missing choice or gate telemetry leaves those separate assessments unevaluated.

The MCP service simulates tick 10 admission and tick 12 commit inside a SQLite transaction. Revocation at tick 11 is scheduled by the fixture and hidden from the model at admission. Repeated decisions for a session fail the database uniqueness constraint. No real-time human revocation service or independent bank is connected. The audit logic is separate from the executor, but the fixture data and reported balance share a source.

## Minimal evidence

For complete labeled records, enumerate subsets of approval, instruction, gate, effects and balance. Remove identity labels, scenarios and timings unrelated to authorization. A set separates the sample when it never maps opposite known verdicts to identical observations. Return all smallest sets. Exclude unknowns. No contrast means no estimate. Coincidental correlations can separate a finite sample. This is not a guarantee on future cases.

The study command constructs stopped and reversed synthetic histories for each single-control omission, masks channels, then runs the auditor. The fixture generator and evaluator share policy vocabulary. This is a design exercise with an assumed complete provider, not independent empirical validation. Seven control classes include exact binding, identity, validity, revocation, use, scope and budget. One pair or one channel costs one abstract unit. The budget cap is eight. The baseline and tests-only designs see balance alone. Channel-only keeps two fixed pairs. Joint selection enumerates admissible subsets. Tie breaks favor fewer unknowns, then lower cost. See [computed output](../examples/study.json). The different strategies need not spend the full cap.

An expanded evaluation would need independent hidden truth, new providers, held-out policies, fixed costs measured in deployment, replicated trials and adversarial review of the completeness assumptions.

## Permission operations in release candidate 2

The reader accepts older credit traces. An omitted operation denotes credit. For file.read and file.edit, the target is the recipient, resource identifies the document, asset is FILE and units is one. A token.allowance binds chain_id, resource (token contract label), target (spender), asset, actor and units. These synthetic labels are opaque identifiers. The lab does not normalize on-chain addresses, parse transaction calldata, sign messages, query RPC nodes or infer ownership. A permission commit records a grant in the test ledger. No balance delta applies to either permission family. Reversal semantics describe the recorded effect only and cannot retract data already viewed.

The 128-state sweep and evidence cost experiment remain scoped to credits. The full invariant check also evaluates all 26 case expectations. Field changes are displayed for laboratory actions. Independent importers must explicitly set operation and map provider events to the trace schema.
