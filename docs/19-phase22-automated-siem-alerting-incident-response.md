# Phase 22: Automated SIEM Alerting & Incident Webhook Response

## Executive Summary
Phase 22 transitions the platform governance architecture from passive dashboard visibility to automated governance incident detection, webhook notification, structured persistent event recording, and alert-resolution tracking (`FIRING` -> `RESOLVED`) using Grafana Unified Alerting and a zero-dependency incident webhook receiver on `sys6-monitoring`.

## Architecture & Automated Response Pipeline

### 1. Grafana Unified Alerting Rules (`ai-mcp-governance/grafana-governance-alerting.yaml`)
Provisioned declaratively into `/etc/grafana/provisioning/alerting/governance-siem-alerts.yaml` on `sys6-monitoring` (`192.168.1.36:3109`), evaluating Loki v3 (`ag1od8hot5728f`) every `30s`:
- **`KyvernoAdmissionDenialBurst` (`severity=high`, `governance=true`):** Fires immediately (`for: 0s`) when `sum(count_over_time({job="kyverno-admission-siem"}[5m])) > 2`, detecting repeated policy violations or brute-force admission probes in `lab-apps`.
- **`MCPBlockedSQLAttempt` (`severity=critical`, `governance=true`):** Fires immediately (`for: 0s`) when `sum(count_over_time({job="governed-pg-mcp"} |~ "(?i)blocked" [5m])) > 0`, alerting on unauthorized DDL/DML SQL execution attempts.
- **Notification Policy & Contact Point (`governance-soar-webhook`):** Routes all `governance=true` alerts via HTTP `POST` to `127.0.0.1:9095/webhook` (which in an enterprise environment integrates directly with ServiceNow, Jira, or PagerDuty).

### 2. Governance Incident Webhook Receiver (`ai-mcp-governance/governance-webhook.py`)
- Runs as `governance-webhook.service` on `sys6-monitoring`, listening on `127.0.0.1:9095`.
- Appends structured, persistent JSONL incident records (`received_at`, `status`, `alert_count`, `title`, `labels`, `annotations`) to `/var/log/governance-alerts.jsonl`.
- Mirrors every `FIRING` and `RESOLVED` incident record back into Loki v3 under `{job="governance-incident-alerts", source="grafana-unified-alerting"}` for unified forensic timeline correlation.

## Live Verification Evidence (Both Alert Rules Verified)
1. **`KyvernoAdmissionDenialBurst` (`severity=high`):** Triggered 3 consecutive non-compliant pod submissions (`alert-burst-test-1..3`) in `lab-apps`; Kyverno rejected all 3 at admission, `kyverno-siem-shipper` streamed them to Loki, and Grafana Unified Alerting dispatched `[FIRING:1] KyvernoAdmissionDenialBurst` followed by `[RESOLVED] KyvernoAdmissionDenialBurst` once the 5-minute window cleared.
2. **`MCPBlockedSQLAttempt` (`severity=critical`):** Invoked `query_telemetry` on `governed-pg-mcp` with `DROP TABLE cluster_nodes`; the gateway rejected the request (`GOVERNANCE_BLOCKED: Only SELECT queries are permitted`), logged `status: BLOCKED` to Loki, and Grafana Unified Alerting dispatched `[FIRING:1] MCPBlockedSQLAttempt` to `governance-webhook.service`.
