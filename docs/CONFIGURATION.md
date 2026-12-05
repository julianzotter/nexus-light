# Konfiguration

Es werden nur Namen geführt, keine Werte. Geheimnisse gehören in den Secret Store des
Betriebssystems oder in GitHub Secrets, nie in das Repository. Eine `.env` wird nicht eingecheckt.

## Umgebungsvariablen im Code

| Name | Art | Verwendet in |
|---|---|---|
| `DEEPSEEK_API_KEY` | Geheimnis | `rfem_parametric/preflight.py` |
| `DSH_HOME` | Einstellung | `tools/windows/nexus_dsh_preflight.py` |
| `GEMINI_API_KEY` | Geheimnis | `prototypes/design-gallery/designs.manifest.js`, `prototypes/gemini-chat/server.mjs` |
| `GEMINI_BASE_URL` | Einstellung | `prototypes/gemini-chat/server.mjs` |
| `GEMINI_MODEL` | Einstellung | `prototypes/design-gallery/designs.manifest.js`, `prototypes/gemini-chat/server.mjs` |
| `NEXUS_ACB_ROOT` | Einstellung | `tools/nexus_acb.py` |
| `NEXUS_DSH_WORKDIR` | Einstellung | `orchestrator/nexus_orch/dsh.py` |
| `NEXUS_FEED_MACHINE_KEY` | Geheimnis | `tools/nexus_p2_evidence.py` |
| `NEXUS_GOVERNANCE_FILES_JSON` | Einstellung | `mcp_bridge/ctx_router.py`, `mcp_bridge/nexus_mcp_server.py` |
| `NEXUS_LLM_EXPORT_APPROVED` | Einstellung | `tools/monitor_llm.py` |
| `NEXUS_MCP_ROOT` | Einstellung | `mcp_bridge/ctx_router.py` |
| `NEXUS_MCP_WRITE` | Einstellung | `mcp_bridge/nexus_mcp_server.py` |
| `NEXUS_P2_WEBDRIVER_PORT` | Einstellung | `tools/nexus_p2_evidence.py` |
| `NEXUS_P2_WEBDRIVER_SESSION` | Einstellung | `tools/nexus_p2_evidence.py` |
| `NEXUS_REPO_ROOT` | Einstellung | `mcp_bridge/nexus_mcp_server.py` |
| `NEXUS_SSOT_ROOT` | Einstellung | `mcp_bridge/ctx_router.py` |
| `NEXUS_WORK_ROOT` | Einstellung | `mcp_bridge/nexus_mcp_server.py` |
| `OPENAI_API_KEY` | Geheimnis | `tools/monitor_llm.py` |
| `OPENAI_MODEL` | Einstellung | `tools/monitor_llm.py` |
| `RESUME_DELIVERY_RUN_ID` | Einstellung | `tools/restore_delivery_state.py` |
| `RFEM6_API_KEY` | Geheimnis | `rfem_parametric/rfem6_collision.py`, `rfem_parametric/rfem6_readback.py` |

## GitHub Actions

| Name | Art | Workflow |
|---|---|---|
| `NEXUS_OPERATIONS` | Repository-Variable, Wert `enabled` schaltet automatische Läufe ein | `nexus-monitor.yml`, `nexus-drive-poll.yml`, `nexus-delivery.yml` |
| `NEXUS_GOOGLE_CLIENT_ID`, `NEXUS_GOOGLE_CLIENT_SECRET`, `NEXUS_GOOGLE_REFRESH_TOKEN` | Secrets | `nexus-delivery.yml`, `nexus-drive-poll.yml`, `nexus-register-repair.yml`, `nexus-registry-append.yml` |
| `OPENAI_API_KEY` | Secret | `nexus-monitor.yml` |

Die CI (`ci.yml`) braucht weder Secrets noch Netzwerkzugriff auf Dienste.
Stand der Liste: 05.12.2026, erzeugt per Mustersuche über `.py`, `.mjs`, `.js`, `.ps1` ohne Tests.
