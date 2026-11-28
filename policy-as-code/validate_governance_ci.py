import json, yaml

docs = list(yaml.safe_load_all(open("policy-as-code/network-policies.yaml"))) + list(yaml.safe_load_all(open("policy-as-code/kyverno-loki-shipper.yaml")))
assert len(docs) >= 8, f"Expected >=8 manifests, got {len(docs)}"
for d in docs:
    lbls = d.get("metadata", {}).get("labels", {})
    assert lbls.get("owner") == "platform-security", f"Missing owner label: {d}"
    assert lbls.get("data-classification") == "internal-telemetry", f"Missing classification: {d}"

dash = json.load(open("ai-mcp-governance/grafana-mcp-governance-dashboard.json"))
db = dash.get("dashboard", dash)
ids = {p.get("id") for p in db.get("panels", ())}
assert {8, 9}.issubset(ids), f"Missing panels 8 & 9: {ids}"

al = yaml.safe_load(open("ai-mcp-governance/grafana-governance-alerting.yaml"))
assert len(al.get("contactPoints", ())) >= 1, "Missing contactPoints"
assert len(al.get("groups", ())) >= 1, "Missing alert rule groups"
print("All Phase 21-22 Governance, SIEM & Alerting CI Assertions Passed")
