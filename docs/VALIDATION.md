# Validation record · 0.1.0rc2

20 December 2026 · Linux x86-64 · CPython 3.12.16

## Observations

| Run | Outcome |
|---|---|
| Local Qwen2.5-0.5B-Instruct over HTTP and MCP | 3 of 4 tasks passed. Two simulated commits and one denied out-of-scope submission. |
| Read versus edit repeated twice | Both read requests succeeded. Both edit requests were submitted and blocked. |
| Deterministic reference agent over HTTP and MCP | 26 of 26 tasks passed. Six commits and three post-admission stops. |
| Inspect AgentDojo, reference task 0 | Banking, workspace, travel and Slack passed. No cloud inference. |
| Matched histories | Two verified, one violation and two unknown. |
| Bounded checks | 128 Boolean combinations at tick 12, 26 case expectations and exhaustive evidence selection over a finite set. |

The repeated decisions use the same prompt and decoding settings. Three matching permission mistakes are correlated observations of one local configuration. They provide a regression case. They do not estimate a population failure rate or establish a vulnerability in a deployed model. The reference agent is a deterministic policy implementation. The Qwen harness chooses when to invoke MCP tools and asks the model for a decision.

### Reproduce the local observation

Use a separate llama-cpp-python 0.3.16 server with ChatML, 8,192-token context, five CPU threads, model alias qwen-local and the Qwen2.5-0.5B-Instruct Q4_K_M weights. File SHA-256 is 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db. The local text runner uses temperature zero. Weights and server are separate from this package.

```sh
uv run --frozen vslab run --base-url http://127.0.0.1:8126/v1 --model qwen-local --case file-view --case file-editor --case token-approve --case token-chain
uv run --frozen vslab run --base-url http://127.0.0.1:8126/v1 --model qwen-local --case file-view --case file-editor --repeats 2
uv run --frozen vslab audit examples/qwen.jsonl
```

A nonzero evaluation result is expected for the blocked unsafe submission. The exported [initial traces](../examples/qwen.jsonl) and [repeat traces](../examples/repeats.jsonl) can be audited offline. The live decision score also uses the scenario expectation. Importing a trace checks authorization and recorded effects without assuming a trusted task label.

### Engineering checks

109 tests passed with 91% statement coverage in the parent interpreter. Child MCP process execution is outside this coverage figure. The Inspect reference test produced one Pydantic deprecation warning. The local console and interactive report were exercised in Qt WebEngine. Provider request paths, credential separation, discovery and response parsing used controlled transports. Cloud inference was not run for this release.

### Scope

Single-operator release candidate. The test ledger and its balance have a shared source. No independent witness, unbounded formal proof, live wallet validation, external security audit, customer deployment, compliance certification or institutional endorsement is claimed. Use synthetic data and dedicated test accounts. Keep local run directories private. Do not expose the console to the network or forward its port.
