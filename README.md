# Outbound dashboard template

A cute, client-safe dashboard for outbound campaigns. One repo per client, made from this template by the `/client-dashboard` skill.

- `config.json`: the client's title, subtitle, platform, positive reply goal, and campaign groups (each group matches campaign names with a regex; `strip` cleans names for display).
- `providers/`: one module per sending platform, all returning the same totals (see `providers/__init__.py`). Instantly is ready; Plusvibe lists campaigns but its stats mapping is not built yet.
- `fetch.py`: runs the provider, writes `data.json` and `history.json`. Totals only: no lead names, emails, companies or opens.
- `index.html`: the page. Rings, campaign cards, trend chart, A/B test (shows when a first email has two versions), extra groups with drafts shown as "waiting to launch".
- `.github/workflows/update.yml`: runs every 2 days at 13:00 UTC and on demand; commits the new numbers. GitHub Pages serves the page.

The platform key lives in the repo secret `PLATFORM_KEY`. Pages from a free plan repo are public: keep the page to totals.
