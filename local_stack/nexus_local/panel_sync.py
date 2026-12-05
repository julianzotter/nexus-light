"""NEXUS Control Panel live sync (local, single writer).

Collects the panel state from four sources and publishes one hashed snapshot:
  control   control-data JSON of the panel (local repo clone or generated file)
  github    open PRs + check runs, latest workflow run per workflow on main, blocker reason from the job log
  datapoint work-order index of the private Sites data point (GET only, ETag/304)
  ledger    report files still named *LEDGER-PENDING* in reports/ and WORK/REPORTS/

Rules
- Every source carries status OK | BLOCKED | UNKNOWN | STALE, reason, checked_at. Missing evidence is UNKNOWN (grey),
  never yellow or green.
- Overall light = worst source / blocker (RED > YELLOW > GREY > GREEN). A status projection, not a release.
- Single writer: only this task writes the snapshot. Runtime copy under %LOCALAPPDATA% (state), optional export copy
  (e.g. G:\\...\\USECASES\\CONTROL-PANEL) only when the content hash changed. Tokens never enter the snapshot.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .util import atomic_write_bytes, atomic_write_json, iso, sha256_bytes

log = logging.getLogger("nexus_local.panel_sync")

GH_API = "https://api.github.com"
RANK = {"RED": 3, "YELLOW": 2, "GREY": 1, "GREEN": 0}
SOURCE_LIGHT = {"OK": "GREEN", "STALE": "YELLOW", "UNKNOWN": "GREY", "BLOCKED": "RED"}
REASON_RE = re.compile(r'"(?:reason|state)":\s*"([A-Z0-9_]{6,80})"')
STATIC = Path(__file__).with_name("static")
EXPORT_FILES = ("panel.html", "panel.js", "panel.css")
# Known blocker reasons -> owner + fix (deterministic text, no LLM)
FIXES = {
    "OAUTH_HTTP_400_INVALID_GRANT": ("ID01", "Drive-OAuth erneuern: python tools/configure_drive_oauth.py --publish, dann Poll-Workflow manuell starten"),
    "DRIVE_POLL_NOT_OPERATIONAL": ("ID01", "Folge der Drive-OAuth-Blockade"),
    "MONITOR_NOT_COMPLETE": ("ID06", "Monitor-Evidenz und Coverage prüfen; keine automatische Kausalannahme"),
    "TARGET_VERSION_CONFLICT": ("ID06", "Metadatenänderung vor/nach Rohbyte-Readback diagnostizieren; Gate beibehalten"),
    "BLOCKED_INTERNAL_DATA_EXPORT_APPROVAL": ("ID01", "Entscheidung: Repo-Variable NEXUS_LLM_EXPORT_APPROVED setzen oder Schritt bewusst aus lassen"),
}


def now() -> datetime:
    return datetime.now(timezone.utc)


def age_s(stamp: str | None, ref: datetime | None = None) -> int | None:
    try:
        t = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return int(((ref or now()) - t).total_seconds())


def source(status: str, reason: str = "", data: Any = None, **extra: Any) -> dict:
    return {"status": status, "light": SOURCE_LIGHT[status], "reason": reason, "checked_at": iso(), "data": data, **extra}


def worst(lights: list[str]) -> str:
    return max(lights, key=lambda x: RANK.get(x, 1), default="GREY")


# ---------------------------------------------------------------- http
def http_get(url: str, headers: dict[str, str], timeout: float = 15.0, max_bytes: int = 2_000_000) -> tuple[int, dict, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": "nexus-local-panel", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - fixed https hosts from config
            return r.status, dict(r.headers), r.read(max_bytes)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), (e.read(65536) if e.fp else b"")


def read_secret(env_names: tuple[str, ...], file: Path | None) -> str:
    for name in env_names:
        if os.environ.get(name, "").strip():
            return os.environ[name].strip()
    if file and file.is_file():
        return file.read_text(encoding="utf-8").strip()
    return ""


def gh_cli_token() -> str:
    exe = shutil.which("gh")
    if not exe:
        return ""
    try:
        out = subprocess.run([exe, "auth", "token"], capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


# ---------------------------------------------------------------- control data
def collect_control(path: Path | None, stale_after_s: int) -> dict:
    if not path or not path.is_file():
        return source("UNKNOWN", "CONTROL_DATA_NOT_FOUND", path=str(path or ""))
    raw = path.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except ValueError:
        return source("BLOCKED", "CONTROL_DATA_INVALID_JSON", path=str(path))
    orders = [dict(zip(("id", "prio", "project", "title", "creator", "assignee", "state", "ack", "next"), row))
              for row in data.get("orders", []) if isinstance(row, list)]
    age = age_s(data.get("asOf"))
    status = "OK" if age is not None and age <= stale_after_s else "STALE"
    projects = [{k: p.get(k) for k in ("id", "title", "state", "release", "summary")} for p in data.get("projects", [])]
    return source(status, "" if status == "OK" else "DATA_OLDER_THAN_TTL", path=str(path), sha256=sha256_bytes(raw),
                  as_of=data.get("asOf"), age_s=age, data={"orders": orders, "projects": projects,
                  "panel_version": data.get("schemaVersion")})


# ---------------------------------------------------------------- github
class GitHub:
    """REST only (no GraphQL). Log reasons are cached per run id: a finished run never changes."""

    def __init__(self, repo: str, token: str, getter: Callable = http_get):
        self.repo, self.token, self.get = repo, token, getter
        self.reason_cache: dict[tuple[int, int], str] = {}

    def api(self, path: str) -> Any:
        hdr = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            hdr["Authorization"] = "Bearer " + self.token
        code, _, body = self.get(f"{GH_API}/repos/{self.repo}/{path}", hdr)
        if code != 200:
            raise PermissionError(f"GITHUB_HTTP_{code}")
        return json.loads(body.decode("utf-8"))

    def pulls(self) -> list[dict]:
        out = []
        for p in self.api("pulls?state=open&per_page=30"):
            checks = self.api(f"commits/{p['head']['sha']}/check-runs?per_page=50").get("check_runs", [])
            concl = [c.get("conclusion") or c.get("status") for c in checks]
            ci = "RED" if any(c in ("failure", "timed_out", "cancelled") for c in concl) else \
                 "YELLOW" if any(c in ("queued", "in_progress", None) for c in concl) else "GREEN" if checks else "GREY"
            out.append({"number": p["number"], "title": p["title"], "branch": p["head"]["ref"], "draft": p.get("draft"),
                        "url": p["html_url"], "ci": ci, "checks": len(checks), "updated_at": p.get("updated_at")})
        return out

    def workflows(self) -> list[dict]:
        latest: dict[str, dict] = {}
        for r in self.api("actions/runs?branch=main&per_page=50").get("workflow_runs", []):
            latest.setdefault(r["name"], r)  # API is newest first
        out = []
        for name, r in sorted(latest.items()):
            item = {"name": name, "status": r["status"], "conclusion": r.get("conclusion"), "url": r["html_url"],
                    "created_at": r["created_at"], "run_id": r["id"], "run_attempt": r.get("run_attempt", 1),
                    "head_sha": r.get("head_sha"), "reasons": []}
            if r.get("conclusion") == "failure":
                item["reasons"] = self.reasons(r["id"], r.get("run_attempt", 1))
            out.append(item)
        return out

    def reasons(self, run_id: int, attempt: int = 1) -> list[str]:
        key = (run_id, attempt)
        if key not in self.reason_cache:
            found: list[str] = []
            for job in self.api(f"actions/runs/{run_id}/jobs").get("jobs", []):
                if job.get("conclusion") != "failure":
                    continue
                hdr = {"Authorization": "Bearer " + self.token} if self.token else {}
                code, _, body = self.get(f"{GH_API}/repos/{self.repo}/actions/jobs/{job['id']}/logs", hdr, 20, 4_000_000)
                text = body.decode("utf-8", "replace") if code == 200 else ""
                hits = REASON_RE.findall(text) or [  # log needs a token; failed step names are public
                    "STEP: " + s["name"] for s in job.get("steps", []) if s.get("conclusion") == "failure"]
                found += [m for m in hits if m not in found]
            self.reason_cache[key] = "|".join(found) or "LOG_UNAVAILABLE"
        return [x for x in self.reason_cache[key].split("|") if x]


def collect_github(gh: GitHub) -> dict:
    try:
        pulls, flows = gh.pulls(), gh.workflows()
    except (PermissionError, OSError, ValueError, KeyError) as exc:
        return source("BLOCKED", str(exc)[:120], repo=gh.repo, authenticated=bool(gh.token))
    bad = [w for w in flows if w["conclusion"] == "failure"]
    return source("OK", "", repo=gh.repo, authenticated=bool(gh.token),
                  data={"pulls": pulls, "workflows": flows, "failing": len(bad)})


# ---------------------------------------------------------------- data point
class DataPoint:
    """GET-only reader of the private work-order index (Sites gate: OAI-Sites-Authorization)."""

    def __init__(self, url: str, token: str, getter: Callable = http_get):
        self.url, self.token, self.get = url.rstrip("/"), token, getter
        self.etag, self.cached = "", None

    def collect(self) -> dict:
        if not self.url:
            return source("UNKNOWN", "DATAPOINT_URL_NOT_CONFIGURED")
        if not self.token:
            return source("UNKNOWN", "NO_SITES_READ_TOKEN", url=self.url)
        hdr = {"OAI-Sites-Authorization": "Bearer " + self.token, "Accept": "application/json"}
        if self.etag:
            hdr["If-None-Match"] = self.etag
        try:
            code, headers, body = self.get(self.url + "/api/v1/work-orders", hdr)
        except OSError as exc:
            return source("BLOCKED", f"DATAPOINT_UNREACHABLE {type(exc).__name__}", url=self.url)
        if code == 304 and self.cached is not None:
            return source("OK", "", url=self.url, data=self.cached, not_modified=True)
        if code != 200:
            return source("BLOCKED", f"DATAPOINT_HTTP_{code}", url=self.url)
        try:
            self.cached = json.loads(body.decode("utf-8"))
        except ValueError:
            return source("BLOCKED", "DATAPOINT_INVALID_JSON", url=self.url)
        self.etag = {k.lower(): v for k, v in headers.items()}.get("etag", "")
        return source("OK", "", url=self.url, data=self.cached, not_modified=False)


# ---------------------------------------------------------------- ledger
def collect_ledger(repo: Path | None) -> dict:
    bases = [repo / name for name in ("reports", "WORK/REPORTS")] if repo else []
    available = [base for base in bases if base.is_dir()]
    if not available:
        return source("UNKNOWN", "REPO_REPORTS_NOT_FOUND", path="")
    pending = sorted({p.relative_to(repo).as_posix() for base in available
                      for p in base.rglob("*LEDGER-PENDING*") if p.is_file()})
    return source("OK" if not pending else "STALE", "" if not pending else "LEDGER_PENDING",
                  path="; ".join(map(str, available)),
                  data={"pending": pending, "count": len(pending), "scope": "LOCAL_REPO_FILENAMES_ONLY"})


# ---------------------------------------------------------------- blockers + state
def blockers(src: dict) -> list[dict]:
    out: list[dict] = []
    gh = src["github"].get("data") or {}
    for w in gh.get("workflows", []):
        if w["conclusion"] != "failure":
            continue
        reasons = w["reasons"] or ["UNKNOWN_REASON"]
        owner, fix = FIXES.get(reasons[0], ("ID01", "Job-Log prüfen"))
        out.append({"area": f"Workflow · {w['name']}", "light": "RED", "reason": ", ".join(reasons), "owner": owner,
                    "fix": fix, "since": w["created_at"], "url": w["url"]})
    for p in gh.get("pulls", []):
        if p["ci"] == "RED":
            out.append({"area": f"PR #{p['number']}", "light": "RED", "reason": "CI rot", "owner": "Autor des PR",
                        "fix": "Fehlgeschlagenen Check prüfen (oft Folge von rotem main)", "since": p["updated_at"], "url": p["url"]})
        elif p["ci"] == "GREEN" and not p["draft"]:
            out.append({"area": f"PR #{p['number']}", "light": "YELLOW", "reason": "CI grün, wartet auf Merge-Entscheid",
                        "owner": "ID01", "fix": "Review + Merge-Entscheid", "since": p["updated_at"], "url": p["url"]})
    led = src["ledger"].get("data") or {}
    if led.get("count"):
        out.append({"area": "Ledger", "light": "YELLOW", "reason": f"{led['count']} Reports LEDGER-PENDING",
                    "owner": "ID01", "fix": "Ledger-PR (Nummernvergabe) mergen", "since": None, "url": None})
    for name, s in src.items():
        if s["status"] in ("BLOCKED", "UNKNOWN"):
            out.append({"area": f"Quelle · {name}", "light": s["light"], "reason": s["reason"], "owner": "ID01",
                        "fix": "Quelle konfigurieren/freigeben (README local_stack, Abschnitt Control Panel)",
                        "since": None, "url": None})
    return sorted(out, key=lambda b: -RANK[b["light"]])


def build_state(src: dict, meta: dict) -> dict:
    block = blockers(src)
    lights = [s["light"] for s in src.values()] + [b["light"] for b in block]
    body = {"schema": "nexus-local-panel/1", "overall": worst(lights), "sources": src, "blockers": block, **meta}
    content = json.dumps({k: v for k, v in body.items() if k != "generated_at"}, sort_keys=True,
                         ensure_ascii=False, default=str)
    body["content_sha256"] = sha256_bytes(_strip_times(content).encode("utf-8"))
    return body


class PanelSync:
    """Periodic collector + single writer. `tick` is the supervisor's PeriodicTask function."""

    def __init__(self, cfg: dict, expand: Callable[[str | None], Path | None]):
        pc, rt = cfg.get("panel", {}), Path(cfg["_runtime"])
        repo = expand(cfg.get("paths", {}).get("repo"))
        self.repo = repo
        self.control_path = expand(pc.get("control_data"))
        self.stale_after_s = int(pc.get("stale_after_s", 86400))
        self.github_every_s = float(pc.get("github_interval_s", 120))
        gh_token = read_secret(("GITHUB_TOKEN", "GH_TOKEN"), rt / "github_token.txt") or gh_cli_token()
        self.gh = GitHub(pc.get("github_repo", "julianzotter/nexus-platform"), gh_token)
        self.dp = DataPoint(pc.get("datapoint_url", ""), read_secret(("NEXUS_SITES_READ_TOKEN",), rt / "sites_read_token.txt"))
        self.state_file = rt / "state" / "panel_state.json"
        self.journal = rt / "logs" / "panel_changes.ndjson"
        self.export_dir = expand(pc.get("export_dir"))
        self.state: dict = {}
        self.cond = threading.Condition()
        self._gh_cache: dict | None = None
        self._gh_at = 0.0

    def github(self) -> dict:
        if self._gh_cache is None or time.monotonic() - self._gh_at >= self.github_every_s:
            self._gh_cache, self._gh_at = collect_github(self.gh), time.monotonic()
        return self._gh_cache

    def resolved_control_path(self) -> Path | None:
        if self.control_path is not None or self.repo is None:
            return self.control_path
        base = self.repo / "apps/control-panel"
        generated = base / "dist/control-data.json"
        return generated if generated.is_file() else base / "data/control-data.base.json"

    def tick(self) -> dict:
        src = {"control": collect_control(self.resolved_control_path(), self.stale_after_s), "github": self.github(),
               "datapoint": self.dp.collect(), "ledger": collect_ledger(self.repo)}
        state = build_state(src, {"generated_at": iso(), "writer": "nexus-local-supervisor (single writer)"})
        changed = state["content_sha256"] != self.state.get("content_sha256")
        with self.cond:
            self.state = state
            self.cond.notify_all()
        atomic_write_json(self.state_file, state)
        if changed:
            self._journal(state)
            self._export(state)
        return {"overall": state["overall"], "blockers": len(state["blockers"]), "changed": changed,
                "sha256": state["content_sha256"][:12]}

    def _journal(self, state: dict) -> None:
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        line = {"at": state["generated_at"], "sha256": state["content_sha256"], "overall": state["overall"],
                "sources": {k: v["status"] for k, v in state["sources"].items()}, "blockers": len(state["blockers"])}
        with open(self.journal, "a", encoding="utf-8") as f:  # append-only change log
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

    def _export(self, state: dict) -> None:
        """Copy shell + snapshot to the export folder (Drive). Snapshot as JS so the file:// page can load it."""
        if not self.export_dir:
            return
        try:
            for name in EXPORT_FILES:
                data = (STATIC / name).read_bytes()
                dst = self.export_dir / ("NEXUS-CONTROL-PANEL.html" if name == "panel.html" else name)
                if not dst.is_file() or dst.read_bytes() != data:
                    atomic_write_bytes(dst, data)
            payload = json.dumps(state, ensure_ascii=False, default=str)
            atomic_write_bytes(self.export_dir / "panel_snapshot.js",
                               ("window.NEXUS_PANEL_SNAPSHOT = " + payload + ";\n").encode("utf-8"))
            digest = atomic_write_bytes(self.export_dir / "panel_state.json", payload.encode("utf-8"))
            atomic_write_bytes(self.export_dir / "panel_state.json.sha256", f"{digest}  panel_state.json\n".encode())
        except OSError as exc:  # Drive offline must not stop the live panel
            log.warning("panel export failed: %s", exc)

    def wait_change(self, known_sha: str, timeout: float) -> dict:
        with self.cond:
            self.cond.wait_for(lambda: self.state.get("content_sha256", "") != known_sha, timeout=timeout)
            return self.state

    def summary(self) -> dict:
        s = self.state
        if not s:
            return {"overall": "GREY", "reason": "NOT_COLLECTED_YET"}
        return {"overall": s["overall"], "generated_at": s["generated_at"], "content_sha256": s["content_sha256"],
                "sources": {k: {"status": v["status"], "reason": v["reason"]} for k, v in s["sources"].items()},
                "blockers": s["blockers"]}


def _strip_times(text: str) -> str:
    """Hash ignores pure timing fields so an unchanged world gives an unchanged hash (no churn on Drive)."""
    return re.sub(r'"(checked_at|age_s|not_modified)": [^,}]+', "", text)
