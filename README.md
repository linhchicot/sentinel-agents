# Sentinel Agents
Multi-agent website incident system: **Probe → Diagnose → Report** agents orchestrated with persistent baselines, per-target failure isolation, and human-review guardrails. Stdlib-only Python, zero dependencies.
## Run
`python3 sentinel.py https://example.com https://your-site.com`
## Architecture
- ProbeAgent: status, latency, title, content hash, TLS expiry
- DiagnoseAgent: severity + root-cause hypothesis + recommended action (5xx, 4xx, content drift vs baseline, TLS expiry, slowness, unreachable)
- ReportAgent: severity-sorted incident report
- Orchestrator: state/baselines, fail-isolation so one bad target never kills the run
Built during Zyrelyx Global AI Hackathon (Dec 2026) by Lính Chí Cốt. MIT.

---
More tools & bundles by Lính Chí Cốt: https://chicotlinh.gumroad.com/ · SiteWatch pilot: https://chicotlinh.gumroad.com/l/tntxy

---

🐱 **Cat Dev** by Lính Chí Cốt · [Store](https://chicotlinh.gumroad.com/) · [GitHub](https://github.com/linhchicot)
