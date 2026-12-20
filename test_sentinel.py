from sentinel import DiagnoseAgent, Finding, Orchestrator
def test_critical():
    f=DiagnoseAgent().run(Finding(url="https://x",status=503)); assert f.severity=="critical"
def test_content_change():
    f=Finding(url="https://x",status=200,content_hash="abc",latency_ms=10)
    assert DiagnoseAgent().run(f,{"content_hash":"zzz"}).severity=="warning"
def test_live_example():
    r=Orchestrator().run(["https://example.com"]); assert r["findings"][0]["status"]==200
