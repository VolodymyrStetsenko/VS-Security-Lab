# Security policy

VS Security Lab is a single-operator research tool. The current release candidate is the maintained line. There is no support commitment for earlier snapshots.

## Reporting a concern

Use the repository's private vulnerability reporting option if available. Otherwise [contact the maintainer](https://www.linkedin.com/in/volodymyrstetsenko/) with a brief request for a private reporting channel. Keep technical details, credentials, personal information and customer records out of public issues and introductory messages.

After agreeing on a channel, provide the affected revision, platform, expected and observed behavior, impact, and a minimal reproduction using synthetic data. Do not test third-party services or access data outside the authorized scope.

## Deployment boundary

- Bind the console to loopback. Never publish its address, forward its port or expose it through a shared proxy. The public report is a static snapshot.
- Use dedicated test accounts and provider-side spend limits. Keep credentials outside the repository. Rotate exposed keys through the provider.
- Treat the agent, its tools and its network environment as separate trust boundaries. A local MCP subprocess does not isolate a remote service. Disable external effects and restrict network access independently.
- Protect the SQLite databases, traces, reports and Inspect logs. Review all exported material before sharing. Redact source identifiers and remove unrelated content.
- Verify exporter integrity, order and completeness before interpreting an imported trace. The auditor cannot authenticate upstream witnesses. A missing event is meaningful only with a complete record of the relevant interval.

The lab does not provide a production authorization gateway or a compliance certificate.
