"""Pull campaign totals from the sending platform named in config.json and write data.json + history.json.

Totals only: no lead names, emails, companies or opens ever leave this script.
The platform key comes from the PLATFORM_KEY environment variable (a GitHub Actions secret).
Optional LinkedIn section: set "linkedin" in config.json and the HEYREACH_KEY secret.
"""
import importlib, json, os, re
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = ("leads", "reached", "emails_sent", "replies", "positive", "bounced", "unsubscribed")


def main():
    cfg = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
    provider = importlib.import_module("providers." + cfg["platform"])
    rows = []
    for c in provider.fetch(os.environ["PLATFORM_KEY"], cfg):
        group = next((g for g in cfg["groups"] if re.search(g["match"], c["name"])), None)
        if not group:
            continue
        name = c["name"]
        for pat in cfg.get("strip", []):
            name = re.sub(pat, "", name)
        num = re.search(r"\d+", c["name"])
        rows.append({**c, "group": group["key"], "name": name.strip(), "order": int(num.group()) if num else 999})
    keys = [g["key"] for g in cfg["groups"]]
    rows.sort(key=lambda r: (keys.index(r["group"]), r["order"], r["name"]))
    primary = next((g["key"] for g in cfg["groups"] if g.get("primary")), keys[0])
    total = {k: sum(r[k] for r in rows if r["group"] == primary) for k in FIELDS}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    page_cfg = {k: cfg[k] for k in ("title", "subtitle", "goal_positive_pct")}
    page_cfg["groups"] = [{k: g.get(k) for k in ("key", "label", "primary", "drafts_as_waiting")} for g in cfg["groups"]]
    out = {"updated": now, "config": page_cfg, "total": total, "campaigns": rows}
    li_cfg = cfg.get("linkedin")
    if li_cfg and os.environ.get("HEYREACH_KEY"):
        from providers import heyreach
        li = heyreach.fetch(os.environ["HEYREACH_KEY"], li_cfg)
        out["linkedin"] = {"label": li_cfg.get("label", "LinkedIn"), "campaigns": li,
                           "total": {k: sum(r[k] for r in li) for k in ("invites", "accepted", "messaged", "replies", "interested")}}
    json.dump(out,
              open(os.path.join(HERE, "data.json"), "w"), indent=1)
    hp = os.path.join(HERE, "history.json")
    hist = json.load(open(hp)) if os.path.exists(hp) else []
    hist = [h for h in hist if h["date"] != now[:10]] + [{"date": now[:10], **total}]
    json.dump(hist, open(hp, "w"), indent=1)
    print(now, len(rows), "campaigns", json.dumps(total))


if __name__ == "__main__":
    main()
