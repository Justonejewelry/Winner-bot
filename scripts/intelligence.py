"""Persistent public discovery intelligence. No user records, account access or submissions."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

MAX_STATE = 3000
MAX_HISTORY = 28
RETENTION_DAYS = 30
SOURCE_CACHE_DAYS = 7
SOURCE_CACHE_MAX = 250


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
    for k in ("entryUrl", "rulesUrl", "entryLinkStatus", "entryFrequency", "entryMethod", "entryLinkNote", "entryResetZone", "entryActionLimit", "entryClosesAt", "entryDrawingEntries", "sampleRoute", "sampleOfferUrl", "sampleEvidenceUrl", "sampleEvidenceType", "sampleCostEvidence", "sampleOfferNote", "sampleOfferDeadline"):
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


def retained_source_leads(index, previous, source_results):
    """Keep bounded, explicitly stale *references* separate from current items.
    Never copy entry, claim or profile fields; current results always win.
    """
    now = timestamp(index.get("generatedAt"))
    if not now:
        return []
    warnings = {x["name"] for x in source_results if x.get("status") in ("error","partial","empty","filtered")}
    live = {identity(x) for x in index.get("items", [])}
    prior = previous.get("intelligence") or {}
    candidates = list(previous.get("items", [])) + list(prior.get("retainedLeads", []))
    seen, kept = set(), []
    for row in candidates:
        if not isinstance(row, dict) or row.get("status") == "directory" or row.get("source") not in warnings:
            continue
        url = canonical_url(row.get("url"))
        key = identity(row)
        last_seen = timestamp(row.get("lastSeenAt") or previous.get("generatedAt"))
        if not key or not url.startswith("https://") or key in live or key in seen or not last_seen:
            continue
        if not now-timedelta(days=SOURCE_CACHE_DAYS) <= last_seen <= now:
            continue
        seen.add(key)
        kept.append({"url":url,"title":str(row.get("title") or "Previously seen lead")[:250],
                     "category":str(row.get("category") or "")[:150],"source":str(row["source"])[:200],
                     "lastSeenAt":last_seen.isoformat(),"closeDate":str(row.get("closeDate") or "")[:20],
                     "status":"stale-reference"})
    kept.sort(key=lambda x:x["lastSeenAt"],reverse=True)
    return kept[:SOURCE_CACHE_MAX]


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
    retained = retained_source_leads(index, previous, source_results)
    for result in sorted(source_results, key=lambda x: x["name"]):
        prior = old_health.get(result["name"], {})
        status = result["status"]
        warning = status in ("error", "partial", "empty", "filtered")
        healthy = status == "ok"
        health.append({
            **result,
            "lastCheckedAt": None if status == "directory" else prior.get("lastCheckedAt") if status == "paused" else now,
            "retainedCount":sum(x["source"] == result["name"] for x in retained),
            "lastHealthyAt": now if healthy else prior.get("lastHealthyAt"),
            "consecutiveWarnings": int(prior.get("consecutiveWarnings", 0) or 0) + 1 if warning else 0,
        })
    checked = [x for x in health if x["status"] not in ("directory","paused")]
    warnings = sum(x["status"] != "ok" for x in checked)
    summary = {"at": now, "records": len(index["items"]), **counts, "sourcesChecked": len(checked),
               "sourcesHealthy": len(checked) - warnings, "sourcesWithWarnings": warnings,
               "sourcesPaused":sum(x["status"]=="paused" for x in health),"retainedReferences":len(retained)}
    history = [x for x in old_meta.get("history", []) if isinstance(x, dict) and x.get("at") != now]
    history.append(summary)
    index["intelligence"] = {
        "schemaVersion": 1, "previousScanAt": previous.get("generatedAt"), "summary": summary,
        "sourceHealth": health, "history": history[-MAX_HISTORY:], "state": state, "retainedLeads":retained,
    }
    return index
