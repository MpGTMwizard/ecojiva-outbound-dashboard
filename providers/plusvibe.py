"""Plusvibe API v1. Key: a Plusvibe API key (workspace level). Set plusvibe_workspace_id in config.json.

GET /campaign/list-all?workspace_id=&limit=100&skip=N returns every campaign with its counters
(checked against a live workspace 30 Nov 2026). Mapping:
  leads          lead_count
  reached        lead_contacted_count (people who got email 1)
  emails_sent    sent_count
  replies        replied_count
  positive       positive_reply_count (only counts replies labelled positive in Plusvibe)
  not_interested negative_reply_count
  bounced        recipient_bounced_count (sender side bounces left out)
  unsubscribed   unsubscribed_count
Workspaces can be shared between clients, so only campaigns matching a config group are returned.
"""
import json, re, time, urllib.error, urllib.request

BASE = "https://api.plusvibe.ai/api/v1"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
STATUS = {"ACTIVE": "live", "COMPLETED": "finished", "DRAFT": "draft", "PAUSED": "paused"}


def _get(key, path):
    req = urllib.request.Request(BASE + path, headers={"x-api-key": key, "User-Agent": UA, "Accept": "application/json"})
    for i in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (i + 1)); continue
            raise RuntimeError(f"GET {path.split('?')[0]} -> {e.code}")


def fetch(key, cfg):
    ws = cfg.get("plusvibe_workspace_id")
    if not ws:
        raise RuntimeError("Set plusvibe_workspace_id in config.json")
    pats = [g["match"] for g in cfg["groups"]]
    camps, skip = [], 0
    while True:
        d = _get(key, f"/campaign/list-all?workspace_id={ws}&limit=100&skip={skip}")
        d = d if isinstance(d, list) else d.get("data", [])
        camps += d
        if len(d) < 100:
            break
        skip += 100
    out = []
    for c in camps:
        name = c.get("camp_name", "")
        if c.get("status") == "ARCHIVED" or not any(re.search(p, name) for p in pats):
            continue
        n = lambda k: int(c.get(k) or 0)
        out.append({
            "name": name, "status": STATUS.get(c.get("status"), "other"),
            "leads": n("lead_count"), "reached": n("lead_contacted_count"), "emails_sent": n("sent_count"),
            "replies": n("replied_count"), "positive": n("positive_reply_count"),
            "not_interested": n("negative_reply_count"), "bounced": n("recipient_bounced_count"),
            "unsubscribed": n("unsubscribed_count"), "ab": [],
        })
    return out
