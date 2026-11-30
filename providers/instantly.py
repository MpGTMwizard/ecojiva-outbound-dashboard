"""Instantly API v2. Key: an Instantly API key with read access."""
import json, time, urllib.error, urllib.request

API = "https://api.instantly.ai/api/v2/"
STATUS = {0: "draft", 1: "live", 2: "paused", 3: "finished"}


def _call(key, method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                          "User-Agent": "Mozilla/5.0"})
    for i in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (i + 1)); continue
            raise RuntimeError(f"{method} {path} -> {e.code}")


def _pages(key, path, body=None):
    out, after = [], None
    while True:
        if body is None:
            d = _call(key, "GET", path + (f"&starting_after={after}" if after else ""))
        else:
            d = _call(key, "POST", path, {**body, **({"starting_after": after} if after else {})})
        out += d.get("items", [])
        after = d.get("next_starting_after")
        if not after or not d.get("items"):
            return out


def fetch(key, cfg):
    import re
    pats = [g["match"] for g in cfg["groups"]]
    camps = [c for c in _pages(key, "campaigns?limit=100") if any(re.search(p, c["name"]) for p in pats)]
    if not camps:
        return []
    stats = {a["campaign_id"]: a for a in _call(key, "GET", "campaigns/analytics?" + "&".join(f"ids={c['id']}" for c in camps))}
    out = []
    for c in camps:
        a = stats.get(c["id"], {})
        leads = _pages(key, "leads/list", {"campaign": c["id"], "limit": 100})
        replied = [l for l in leads if (l.get("email_reply_count") or 0) > 0]
        steps = _call(key, "GET", f"campaigns/analytics/steps?campaign_id={c['id']}")
        steps = steps if isinstance(steps, list) else []
        first = [s for s in steps if str(s.get("step")) == "0" and s.get("variant") not in (None, "null")]
        ab = [{"variant": "ABCDEFGH"[int(s["variant"])], "sent": s.get("sent") or 0, "replies": s.get("unique_replies") or 0} for s in first]
        out.append({
            "name": c["name"], "status": STATUS.get(c["status"], "other"),
            "leads": len(leads),
            # people who got email 1; Instantly's contacted_count double counts, so use step 1 sends
            "reached": sum(s.get("sent") or 0 for s in first),
            "emails_sent": a.get("emails_sent_count") or 0,
            "replies": len(replied),
            "positive": sum(1 for l in replied if l.get("lt_interest_status") in (1, 2, 3)),
            "not_interested": sum(1 for l in replied if l.get("lt_interest_status") == -1),
            "bounced": a.get("bounced_count") or 0,
            "unsubscribed": a.get("unsubscribed_count") or 0,
            "ab": ab if len(ab) > 1 else [],
        })
    return out
