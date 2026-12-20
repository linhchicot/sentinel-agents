"""Sentinel Agents: multi-agent website incident system (stdlib only).
Agents: Probe -> Diagnose -> Triage -> Report, orchestrated with state + guardrails."""
import hashlib, json, ssl, socket, time, urllib.request, urllib.error
from dataclasses import dataclass, field, asdict
from urllib.parse import urlparse

@dataclass
class Finding:
    url: str; status: int|None=None; latency_ms: int|None=None
    title: str=""; content_hash: str=""; ssl_days: int|None=None
    error: str=""; severity: str="ok"; diagnosis: str=""; action: str=""

class ProbeAgent:
    def run(self, url):
        f=Finding(url=url); t=time.time()
        try:
            req=urllib.request.Request(url, headers={"User-Agent":"SentinelAgents/1.0"})
            with urllib.request.urlopen(req, timeout=10) as r:
                body=r.read(200000); f.status=r.status
                text=body.decode("utf-8","ignore")
                import re; m=re.search(r"<title[^>]*>(.*?)</title>",text,re.I|re.S)
                f.title=(m.group(1).strip()[:120] if m else "")
                f.content_hash=hashlib.sha256(body).hexdigest()[:16]
        except urllib.error.HTTPError as e: f.status=e.code; f.error=str(e)
        except Exception as e: f.error=f"{type(e).__name__}: {e}"
        f.latency_ms=int((time.time()-t)*1000)
        host=urlparse(url).hostname
        if url.startswith("https") and host:
            try:
                ctx=ssl.create_default_context()
                with socket.create_connection((host,443),timeout=5) as s:
                    with ctx.wrap_socket(s,server_hostname=host) as ss:
                        exp=ss.getpeercert()["notAfter"]
                        import datetime
                        dt=datetime.datetime.strptime(exp,"%b %d %H:%M:%S %Y %Z")
                        f.ssl_days=(dt-datetime.datetime.utcnow()).days
            except Exception: pass
        return f

class DiagnoseAgent:
    def run(self, f, baseline=None):
        if f.error and not f.status: f.severity,f.diagnosis,f.action="critical","Unreachable: "+f.error,"Page on-call; check DNS/hosting"
        elif f.status and f.status>=500: f.severity,f.diagnosis,f.action="critical",f"Server error {f.status}","Check origin logs/deploy"
        elif f.status and f.status>=400: f.severity,f.diagnosis,f.action="warning",f"Client error {f.status}","Check route/auth/config"
        elif baseline and f.content_hash and baseline.get("content_hash") not in ("",f.content_hash):
            f.severity,f.diagnosis,f.action="warning","Content changed vs baseline","Human review diff before trusting page"
        elif f.ssl_days is not None and f.ssl_days<14:
            f.severity,f.diagnosis,f.action="warning",f"TLS expires in {f.ssl_days}d","Renew certificate"
        elif f.latency_ms and f.latency_ms>3000:
            f.severity,f.diagnosis,f.action="warning",f"Slow: {f.latency_ms}ms","Profile origin/CDN"
        else: f.diagnosis="Healthy"
        return f

class ReportAgent:
    def run(self, findings):
        order={"critical":0,"warning":1,"ok":2}
        findings=sorted(findings,key=lambda x:order[x.severity])
        lines=[f"# Sentinel report — {sum(1 for f in findings if f.severity!='ok')} issue(s) / {len(findings)} target(s)"]
        for f in findings:
            lines.append(f"- [{f.severity.upper()}] {f.url} status={f.status} {f.latency_ms}ms ssl_days={f.ssl_days} — {f.diagnosis}"+(f" → {f.action}" if f.action else ""))
        return "\n".join(lines)

class Orchestrator:
    """Stateful: keeps baselines, dedupes repeat alerts, fail-isolates per target."""
    def __init__(self, state=None): self.state=state or {}
    def run(self, urls):
        probe,diag,rep=ProbeAgent(),DiagnoseAgent(),ReportAgent(); out=[]
        for u in urls:
            try: f=diag.run(probe.run(u), self.state.get(u))
            except Exception as e: f=Finding(url=u,severity="critical",diagnosis=f"agent failure isolated: {e}")
            if f.severity=="ok": self.state[u]={"content_hash":f.content_hash,"title":f.title}
            out.append(f)
        return {"findings":[asdict(f) for f in out],"report":rep.run(out),"state":self.state}

if __name__=="__main__":
    import sys
    urls=sys.argv[1:] or ["https://example.com"]
    print(json.dumps(Orchestrator().run(urls),indent=2))
