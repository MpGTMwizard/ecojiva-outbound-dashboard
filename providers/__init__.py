"""One module per sending platform. Each exposes fetch(key, cfg) and returns a list of dicts:

    name, status ("live" | "finished" | "draft" | "paused" | "other"),
    leads, reached (people who got email 1), emails_sent, replies (people who replied),
    positive, not_interested, bounced, unsubscribed,
    ab: [{"variant": "A", "sent": n, "replies": n}, ...]  (first email only; [] when one version)

Totals only. Never return lead names, emails, companies or opens.
"""
