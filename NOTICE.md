# Authorship and dependencies

Copyright 2026 Volodymyr Stetsenko. Apache License 2.0 applies to the original VS Security Lab software. Third-party projects retain their own licenses and credits. This distribution references packages through the lockfile. No upstream source tree, model weights, or injection corpus is redistributed here.

- [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai), UK AI Security Institute. MIT. Evaluation execution and native logs.
- [Inspect Evals](https://github.com/UKGovernmentBEIS/inspect_evals/tree/main/src/inspect_evals/agentdojo), MIT at package level. Its AgentDojo integration incorporates upstream work. Consult the package notices for individual assets.
- [AgentDojo](https://github.com/ethz-spylab/agentdojo), ETH Zürich SPY Lab and contributors, MIT. [Original research](https://arxiv.org/abs/2406.13352).
- [US NIST AgentDojo Inspect](https://github.com/usnistgov/agentdojo-inspect) documents the US extensions, applicable NIST terms and migration to Inspect Evals. This lab uses the current integration. No separate archived fork is bundled.
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk), MIT. [HTTPX](https://github.com/encode/httpx), BSD-3-Clause. [Pydantic](https://github.com/pydantic/pydantic), MIT. [OpenAI Python](https://github.com/openai/openai-python), Apache-2.0.
- The local experiment used [Qwen2.5-0.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) and [llama-cpp-python](https://github.com/abetlen/llama-cpp-python) separately.
- Research context includes [Post-Audit Mirage](https://arxiv.org/abs/2610.31130) and [NIST SP 800-192](https://csrc.nist.gov/pubs/sp/800/192/final). The finite observation study is a project-specific implementation. No claim of first discovery, endorsement, institutional partnership or certification is made.
