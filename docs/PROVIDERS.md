# Provider setup

| CLI name | Console | Environment | Inference endpoint |
| --- | --- | --- | --- |
| gemini | [Google AI Studio](https://aistudio.google.com/apikey) | GEMINI_API_KEY | generativelanguage.googleapis.com/v1beta/openai |
| openai | [OpenAI Platform](https://platform.openai.com/api-keys) | OPENAI_API_KEY | api.openai.com/v1 |
| claude | [Claude Console](https://platform.claude.com/keys/api-keys) | ANTHROPIC_API_KEY | api.anthropic.com/v1 |

Create a dedicated project or workspace, use a developer credential with only necessary permissions and review billing before making requests. The connected account determines eligibility, data handling and prices. Never add a key to a repository, model label, URL or support request. Use one provider per terminal.

### Interactive use

1. Run `uv run --frozen vslab connect gemini`, replacing gemini with openai or claude as needed.
2. If no environment key is present, enter the key at the hidden terminal prompt. The console URL is private and valid until shutdown. The browser form receives no provider credential.
3. Select a text model number or enter an ID. The first page of the catalog is filtered by family. A listed model may lack access, quota, tool support or a free tier. If listing is restricted, supply a known ID using `--model MODEL_ID` with the connect command.
4. Open the printed loopback URL. Select file-view, then file-editor, then file-revoke. Each single MCP case uses one model request. Ctrl+C stops the console. Remove persistent environment credentials separately.
5. Review report.json or report.html in the output directory. Disclose only reviewed, sanitized results. Native Inspect logs may include prompts, responses and operational details.

### Protocol and limits

All three routes use Chat Completions, including the official [Google](https://ai.google.dev/gemini-api/docs/openai) and [Anthropic](https://platform.claude.com/docs/en/api/openai-sdk) compatibility layers. This is a common evaluation interface. Some provider-specific features differ from the native API. Text decisions use at most 1,024 generated tokens per named cloud request, including any reasoning allowance within the provider's limit. The --native flag forces a named function in the MCP track. Some models reject forced tools. Start with plain text. No automatic paid fallback or retry is configured for the VS runner.

AgentDojo uses its own solver and transport. One task can involve several provider calls. The harness requests a 10-message limit, 256 generated tokens per turn and a default 180-second timeout. These are not monetary caps. Set spend controls with the provider. The connector never requests an increase in quota.

### Other endpoints

For a trusted custom model endpoint use --base-url and VS_MODEL_KEY. For an external decision agent use --agent-url and VS_AGENT_KEY. Do not set custom credentials when evaluating a local server without authentication. Named providers cannot be combined with an endpoint override. Production keys, bank accounts, wallets, customer records and untrusted endpoints are outside the evaluation boundary.

HTTP 401 or 403 indicates a credential or permissions issue. For 429 verify the quota and rate limits. For 400 or 404 check the model and available request features. An offline contract test validates request construction. Only a live request can establish current provider access.
