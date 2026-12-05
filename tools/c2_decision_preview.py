"""Read-only C2 decision preview; not an authorization or release engine.

Consumes already verified evidence descriptors from the existing supervisor/CI
adapter. It checks structural consistency, revision binding, freshness and
review separation. It cannot authenticate receipts, write state or grant release.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

GATES = ("provenance", "integrity", "tests", "sync", "registration", "consumer_ack")
PERSPECTIVES = ("software_architecture", "ai_governance", "systems_innovation")
ENTITIES = ("SYSTEM", "ACTORS", "WORK", "EVIDENCE", "KNOWLEDGE", "NEXT")
ROLES = {"ID01", "ID02", "ID03", "ID04", "ID05", "ID06", "ID07", "ID08"}


def _stamp(value: Any) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp missing")
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.utcoffset() is None:
        raise ValueError("timezone missing")
    return t.astimezone(timezone.utc)


def _digest(value: Any, length: int) -> bool:
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{length}}}", value) is not None


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def preview(subject: dict, receipts: list, reviews: list, *, now: datetime, max_age_s: int) -> dict:
    """Evaluate one exact subject revision; never emit RELEASED.

    Evidence descriptors must come from the caller's authenticated adapter, not
    imported arbitrary JSON. This function only checks their shape and agreement.
    `now` and TTL are explicit so evaluation can be deterministically replayed.
    """
    result = {"schema": "nexus-c2-decision-preview/1", "state": "BLOCKED",
              "release_status": "NO_RELEASE", "human_gate": "ID01_REQUIRED",
              "authentication": "NOT_PERFORMED_BY_PREVIEW", "gates": {}, "reasons": []}
    reasons = result["reasons"]
    if not isinstance(now, datetime) or now.utcoffset() is None or type(max_age_s) is not int or max_age_s <= 0:
        reasons.append("INVALID_EVALUATION_WINDOW"); return result
    if not isinstance(subject, dict) or not _nonempty(subject.get("subject_id")) or not _digest(subject.get("revision"), 40) or not _digest(subject.get("sha256"), 64):
        reasons.append("SUBJECT_ID_REVISION_HASH_REQUIRED"); return result
    authors = subject.get("author_roles")
    if not isinstance(authors, list) or not authors or any(not isinstance(a, str) or a not in ROLES for a in authors) or len(set(authors)) != len(authors):
        reasons.append("AUTHOR_ROLES_REQUIRED"); return result
    if not isinstance(receipts, list) or not isinstance(reviews, list) or any(not isinstance(x, dict) for x in receipts + reviews):
        reasons.append("INVALID_EVIDENCE_COLLECTION"); return result
    result["subject_id"] = subject["subject_id"]
    result["revision"] = subject["revision"]
    result["sha256"] = subject["sha256"]
    def valid(r: dict, expected: str) -> bool:
        if any(r.get(k) != subject[k] for k in ("subject_id", "revision", "sha256")):
            return False
        if r.get("status") != expected or r.get("verification_status") != "VERIFIED_BY_CALLER" or not _nonempty(r.get("evidence_id")) or not _nonempty(r.get("evidence_uri")):
            return False
        try:
            age = (now - _stamp(r.get("observed_at"))).total_seconds()
            return 0 <= age <= max_age_s
        except (ValueError, TypeError, OverflowError):
            return False
    ids = [r.get("evidence_id") for r in receipts + reviews]
    if any(not _nonempty(i) for i in ids) or len(set(ids)) != len(ids):
        reasons.append("DUPLICATE_OR_MISSING_EVIDENCE_ID"); return result
    for gate in GATES:
        candidates = [r for r in receipts if r.get("gate") == gate]
        status = "PASS" if len(candidates) == 1 and valid(candidates[0], "PASS") else "BLOCKED"
        result["gates"][gate] = status
        if status != "PASS": reasons.append(f"{gate.upper()}_EVIDENCE_MISSING_STALE_CONFLICTING_OR_UNVERIFIED")
    actors = []
    for perspective in PERSPECTIVES:
        candidates = [r for r in reviews if r.get("perspective") == perspective]
        if len(candidates) != 1:
            reasons.append(f"REVIEW_{perspective.upper()}_MISSING_OR_CONFLICTING"); continue
        r = candidates[0]; role = r.get("reviewer_role")
        if not isinstance(role, str) or role not in ROLES - {"ID01"} or role in authors or not valid(r, "PASS"):
            reasons.append(f"REVIEW_{perspective.upper()}_NOT_INDEPENDENT_OR_INVALID"); continue
        actors.append(role)
    if len(actors) == len(PERSPECTIVES) and len(set(actors)) != len(actors):
        reasons.append("REVIEW_PERSPECTIVES_NOT_DISTINCT")
    result["gates"]["review"] = "PASS" if len(actors) == len(PERSPECTIVES) and len(set(actors)) == len(actors) else "BLOCKED"
    if not reasons:
        result["state"] = "READY_FOR_ID01_DECISION_PREVIEW"
    return result
