"""HeyReach public API (LinkedIn). Key: a HeyReach API key, from the HEYREACH_KEY environment variable.

POST /campaign/GetAll            campaigns with status and progressStats (list size)
POST /stats/GetOverallStats      per campaign totals: connectionsSent, connectionsAccepted,
                                 totalMessageStarted, totalMessageReplies, autoTaggedInterested
(checked against the Ecojiva workspace 14 Dec 2026). Totals only, no names or profiles.
"""
import json, re, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

BASE = "https://api.heyreach.io/api/public"
STATUS = {"IN_PROGRESS": "live", "FINISHED": "finished", "DRAFT": "draft", "PAUSED": "paused", "STARTING": "live"}


def _post(key, path, body):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"X-API-KEY": key, "Content-Type": "application/json", "Accept": "application/json"})
    for i in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (i + 1)); continue
            raise RuntimeError(f"POST {path} -> {e.code}")


def fetch(key, cfg):
    skip = re.compile(cfg.get("skip", "^$"), re.I)
    camps, off = [], 0
    while True:
        d = _post(key, "/campaign/GetAll", {"offset": off, "limit": 100})
        camps += d.get("items", [])
        off += 100
        if off >= d.get("totalCount", 0):
            break
    end = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT00:00:00Z")
    out = []
    for c in camps:
        if skip.search(c["name"]) or c.get("status") == "ARCHIVED":
            continue
        s = {}
        if c.get("status") != "DRAFT":
            s = _post(key, "/stats/GetOverallStats", {"accountIds": [], "campaignIds": [c["id"]],
                      "startDate": cfg.get("since", "2026-01-01T00:00:00Z"), "endDate": end}).get("overallStats", {})
        n = lambda k: int(s.get(k) or 0)
        p = c.get("progressStats") or {}
        out.append({
            "name": c["name"], "status": STATUS.get(c.get("status"), "other"),
            "people": int(p.get("totalUsers") or 0) or None,
            "invites": n("connectionsSent"), "accepted": n("connectionsAccepted"),
            "messaged": n("totalMessageStarted"), "replies": n("totalMessageReplies"),
            "interested": n("autoTaggedInterested"), "started": c.get("startedAt"),
        })
    out.sort(key=lambda r: r["started"] or "9999")
    return out
