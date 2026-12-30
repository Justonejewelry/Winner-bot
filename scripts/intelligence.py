"""Persistent public discovery intelligence. No user records, account access or submissions."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

MAX_STATE = 3000
MAX_HISTORY = 28
RETENTION_DAYS = 30


def canonical_url(url):
    """Deduplicate known tracking variants without conflating case-sensitive paths or IDs."""
    try:
        p = urlsplit(str(url or ""))
        if p.scheme.lower() not in ("http", "https") or not p.hostname or p.username or p.password:
            return ""
        host = p.hostname.lower()
        if ":" in host:
            host = "[" + host + "]"
        port = p.port
        if port and (p.scheme.lower(), port) not in (("http", 80), ("https", 443)):
            host += ":" + str(port)
        pairs = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
                 if not k.lower().startswith("utm_") and k.lower() not in ("fbclid", "gclid", "mc_cid", "mc_eid")]
        # Preserve significant query ordering and trailing slashes. Some endpoints distinguish them.
        return urlunsplit((p.scheme.lower(), host, p.path or "/", urlencode(pairs), ""))
    except (TypeError, ValueError):
        return ""


def identity(item):
    url = canonical_url(item.get("url"))
    return hashlib.sha256(url.encode()).hexdigest()[:32] if url else ""


def fingerprint(item):
    fields = ("title", "category", "summary", "status", "closeDate", "agency", "verification")
    material = {k: " ".join(str(item.get(k) or "").split()) for k in fields}
    for k in ("entryUrl", "rulesUrl", "entryLinkStatus", "entryFrequency", "entryMethod", "entryLinkNote", "sampleRoute", "sampleOfferUrl", "sampleEvidenceUrl", "sampleEvidenceType", "sampleCostEvidence", "sampleOfferNote", "sampleOfferDeadline"):
        if item.get(k):
            material[k] = str(item[k])
    return hashlib.sha256(json.dumps(material, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:24]


def timestamp(value):
    try:
        x = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return x if x.tzinfo else x.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None


def state_from_previous(previous):
    old = previous.get("intelligence") or {}
    entries = old.get("state")
    if isinstance(entries, dict):
        return {k: dict(v) for k, v in entries.items() if isinstance(v, dict)}
    state = {}
    for item in previous.get("items", []):
        if not isinstance(item, dict):
            continue
        key = identity(item)
        if not key:
            continue
        seen = item.get("firstSeenAt") or item.get("discoveredAt") or previous.get("generatedAt")
        state[key] = {"firstSeenAt": seen, "lastSeenAt": item.get("lastSeenAt") or previous.get("generatedAt") or seen,
                      "fingerprint": fingerprint(item), "active": True}
    return state


def enrich(index, previous, source_results):
    """Compare consecutive scans without inferring availability, eligibility or earnings."""
    previous = previous if isinstance(previous, dict) else {}
    old_meta = previous.get("intelligence") or {}
    now = index["generatedAt"]
    cutoff = (timestamp(now) or datetime.now(timezone.utc)) - timedelta(days=RETENTION_DAYS)
    old_state = state_from_previous(previous)
    baseline = not bool(previous.get("generatedAt"))
    seen = set()
    state = {}
    counts = dict(new=0, updated=0, reappeared=0, unchanged=0, baseline=0, notReturned=0, absent=0)
    for item in index["items"]:
        key = identity(item)
        if not key or key in seen:
            continue
        seen.add(key)
        prior = old_state.get(key)
        fp = fingerprint(item)
        status = ("baseline" if baseline else "new") if not prior else (
            "reappeared" if not prior.get("active", True) else "updated" if prior.get("fingerprint") != fp else "unchanged")
        first = (prior or {}).get("firstSeenAt") or now
        item.update(firstSeenAt=first, lastSeenAt=now, discoveredAt=first, changeStatus=status)
        state[key] = {"firstSeenAt": first, "lastSeenAt": now, "fingerprint": fp, "active": True}
        counts[status] += 1
    missing = []
    for key, prior in old_state.items():
        if key in seen:
            continue
        if prior.get("active", True):
            counts["notReturned"] += 1
        last = timestamp(prior.get("lastSeenAt"))
        if not last or last < cutoff:
            continue
        missing.append((key, {**prior, "active": False, "missingSince": prior.get("missingSince") or now}))
    missing.sort(key=lambda pair: pair[1].get("lastSeenAt") or "", reverse=True)
    # Always preserve current identities; only bound retained absent records.
    for key, prior in missing[:max(0, MAX_STATE - len(state))]:
        state[key] = prior
    counts["absent"] = len(missing)
    old_health = {x.get("name"): x for x in old_meta.get("sourceHealth", []) if isinstance(x, dict)}
    health = []
    for result in sorted(source_results, key=lambda x: x["name"]):
        prior = old_health.get(result["name"], {})
        status = result["status"]
        warning = status in ("error", "partial", "empty")
        healthy = status == "ok"
        health.append({
            **result,
            "lastCheckedAt": None if status == "directory" else now,
            "lastHealthyAt": now if healthy else prior.get("lastHealthyAt"),
            "consecutiveWarnings": int(prior.get("consecutiveWarnings", 0) or 0) + 1 if warning else 0,
        })
    checked = [x for x in health if x["status"] != "directory"]
    warnings = sum(x["status"] != "ok" for x in checked)
    summary = {"at": now, "records": len(index["items"]), **counts, "sourcesChecked": len(checked),
               "sourcesHealthy": len(checked) - warnings, "sourcesWithWarnings": warnings}
    history = [x for x in old_meta.get("history", []) if isinstance(x, dict) and x.get("at") != now]
    history.append(summary)
    index["intelligence"] = {
        "schemaVersion": 1, "previousScanAt": previous.get("generatedAt"), "summary": summary,
        "sourceHealth": health, "history": history[-MAX_HISTORY:], "state": state,
    }
    return index
