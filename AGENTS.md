Aktiver Release-Stand: [AGB v007.3](governance/current/_AGBS.md) (Claude = ID06) und [Baseline r3 vom 27.11.2026](governance/current/00_NEXUS_BASELINE_INSTRUCTIONS__CURRENT__2026-11-27_r3.md). Die September-Fassung ist historisch. Die öffentliche r3-Lesefassung kürzt interne Dateiverweise; maßgeblich sind die Drive-Rohbytes (SHA-256 edd53ac17fb61fc18f793972726d5853cf30193bf01350e6c16992d48380110b).

> **ID01 OVERRIDE – 2026-11-24 – NEXUS-ROLES-v1.2 (CURRENT)**  
> ID01 Julian Zotter: höchste Entscheidungs- und Freigabeinstanz.  
> ID02 = **ChatGPT Business**, gleichberechtigter NEXUS AI Knowledge System Engineer und Administrator.  
> ID03 = **ChatGPT Private**, gleichberechtigter NEXUS AI Knowledge System Engineer und Administrator; zusätzlich **Chief Orchestrator**.  
> Beide assistieren ID01; die Chief-Orchestrator-Funktion hebt die administrative Gleichberechtigung nicht auf.  
> **ID93 ist ein Tippfehler für ID03 und keine gültige Rolle.**  
> Widersprechende ältere Rollenangaben sind historisch und durch diese explizite ID01-Entscheidung ersetzt. Andere Governance-Gates, unabhängige Prüfung, ACK/Protokollierung und technische Berechtigungsgrenzen bleiben bestehen.  
> [Entscheidungsnachweis](https://github.com/julianzotter/nexus-platform/blob/main/governance/2026-11-24-ID01-ROLES-v1.2-BASELINE-v2.2-AMENDMENT.md).  

# NEXUS repository agent entrypoint — review candidate

`AGENTS.md` is a stable-name entrypoint exception to the report timestamp rule.
These instructions do not authenticate agents or constrain tools outside this repository.

1. Read the complete current WORK `Folder.md` before action: https://drive.google.com/file/d/1nDjF78dq3l8PGpXsauzBz1bzHescDSwv/view (current file discovered 2026-11-16; predecessor `11Z66aRKzFHfPp2rgUYl26Yd_kA46HWgH` is SUPERSEDED). Resolve the exact current `Folder.md` in WORK before each run; a renamed historical file is not current authority. Follow its registry and current requirement links; read relevant original Work Orders, not memory snippets.
2. If live WORK access is unavailable, report that limitation immediately. A repository snapshot permits explicitly scoped local investigation; it is not evidence of current cloud-governance compliance.
3. Establish shared scope, terminology, boundaries and observable acceptance criteria. Prefer one small executable slice and tests of behaviour.
4. Publish WORK communication as actual UTF-8 Markdown, never a new Google Doc. Report names use `YY_MM_DD_HHMM_ID##_THEMA_###.md` (Europe/Vienna; artifact number from the ID ledger `registry/report-ledger.jsonl` via `python tools/report_ledger.py allocate`, never inferred from filenames); `Folder.md` and its stable log are documented exceptions.
5. Preserve previous folder states and stable idea tickets. There is one AIM concept list; do not create an independently maintained second master. Drive is document SSOT, repository documents are review snapshots.
6. Use only verified runtime capabilities and authorized destinations. Unknown account mapping, quotas, tool rights and acknowledgments remain UNKNOWN or BLOCKED.
7. After execution, save an evidence-linked report, reread the saved artifact, compare bytes/hash, and record actual status, changes, tests and blockers. Sent is not acknowledged; an enabled schedule is not a successful run.
8. Before a contract or production release, require three separate review perspectives (software architecture, AI governance audit, systems/innovation), consolidation, delta correction, re-review and an explicit human decision on the final version. Never substitute fixture identities or LLM self-approval.
9. Run relevant checks on the actual code revision. A previous green CI or review does not certify later code. Preserve failed findings and their correction evidence.
10. Do not claim universal completion, production readiness, global sync or notifications without the corresponding current receipts. Escalate missing access or decisions and continue independent authorized work.

11. Before local bridge writes, require the complete `_AGBS.md` from WORK, Manifest, Baseline and WORK/Folder.md; missing/native/unreadable/oversized policies block the write. Local hashes prove bytes, not authorization. Stable source-code, host-entry and runtime-state filenames retain their contracts.

## Historical role designation 2026-11-11 — SUPERSEDED
The 2026-11-11 mapping (NEXUS-ROLES-v1.1) is historical and replaced by NEXUS-ROLES-v1.2 above; original text kept in `governance/roles-v1.1/`. Capability view: `governance/ROLE-ID-CAPABILITY-MATRIX-v1.2.md`.

## NEXUS Control Panel / WORK startup gate — ID01 2026-11-23

1. At every NEXUS chat/task start and after context loss, read the current canonical WORK governance plus the latest Control Panel receipt. Record `panel_version`, `source_commit`, `as_of`, runtime identity and connector status in a `BOOTSTRAP_ACK`.
2. If that read or identity check fails, report `BOOTSTRAP_BLOCKED`; do not infer current project, watcher, ACK, registry or release status from memory.
3. The live panel is a status projection, not an engineering or registry authority. Its 10-s browser refresh only detects a newly published panel snapshot; Drive/GitHub watcher receipts and local watchdog evidence remain separate gates.
4. After every material authorized NEXUS status change, the designated single writer MUST persist a UTF-8 Markdown status report in the Drive communication folder `WORK`, mirror the reviewed report and panel manifest/archive in GitHub, then perform readback/hash verification. Read-only agents submit content to the designated writer; they do not bypass write authorization.
5. Publication, delivery, readback, agent ACK, independent review, registry reconciliation and ID01 technical approval are separate states. Absence of any required receipt remains `UNKNOWN` or `BLOCKED`.
6. Canonical panel: https://nexus-sync-diagnose.julianzotter.chatgpt.site · Drive WORK: https://drive.google.com/drive/folders/1HEcfQaf0JlsMPKXlDOz-z6yrVL72ifgP · GitHub: https://github.com/julianzotter/nexus-platform

