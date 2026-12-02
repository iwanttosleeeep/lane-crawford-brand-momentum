# Brand Momentum Watchlist (static dashboard)

`index.html` is a static copy of the group's dashboard. It reads `data.js`, which
`src/dashboard/build_dashboard_data.py` generates from committed outputs (no model is
fitted there). It also opens directly from disk, without a web server.

Rebuild after any upstream output changes:

```bash
python src/dashboard/build_dashboard_data.py
```

Publish with GitHub Pages: repository Settings → Pages → Build and deployment →
Source "Deploy from a branch", branch `main`, folder `/docs`. The page is then at
`https://<owner>.github.io/<repo>/dashboard/`.

Notes on what the page shows:
- Watchlist groups split at zero on both axes: search vs the same three months last
  year (x) and the Trends-only forecast for the next three months (y).
- "Seasonal caution" marks brands where the post-hoc seasonal Ridge
  (`outputs/models/seasonal/`) reverses the forecast direction (6 brands). The index's
  own flag (`outputs/index/`, 18 brands) also counts the seasonal-naive benchmark,
  whose test error was much higher; both flags are kept in `outputs/dashboard/watchlist.json`.
- "‡" (`topic_shift_unconfirmed`) marks brands whose reading rests on a Google Trends
  topic shift that plain-name searches do not confirm
  (`outputs/trends/level_shift_check/verdicts.csv`: Aesop, Artemide, Jo Malone London).
  The page tells buyers not to act on their group. The underlying forecasts are unchanged.
- Faded dots: Chronos interval width in the widest third (`outputs/trends/chronos_quantiles/`).
  These intervals under-cover (49% of test outcomes inside nominal 80%), so they are
  used only as a relative ranking.
