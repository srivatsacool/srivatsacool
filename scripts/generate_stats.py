#!/usr/bin/env python3
"""Generate locally hosted GitHub activity and language SVG cards for srivatsacool.

Zero third-party dependencies (Python 3 standard library only).
Intended to run both locally and via GitHub Actions with GITHUB_TOKEN.
"""
from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from datetime import datetime
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "srivatsacool")
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        pushedAt
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          firstDay
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""

LANG_COLORS_FALLBACK = {
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "Jupyter Notebook": "#DA5B0B",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Astro": "#FF5A03",
    "SQL": "#E38C00",
    "Shell": "#89E051",
}


def get_token() -> str:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    p = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    if p.returncode == 0 and p.stdout.strip():
        return p.stdout.strip()
    raise RuntimeError("GITHUB_TOKEN environment variable not set and `gh auth token` unavailable.")


def fetch_github_data(token: str) -> dict:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-profile-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")
    return data["data"]["user"]


def compute_metrics(user: dict) -> dict:
    repos = user["repositories"]["nodes"]
    total_repos = user["repositories"]["totalCount"]
    total_stars = sum(r["stargazerCount"] for r in repos)

    # Aggregate language bytes across owned public non-fork repos
    lang_bytes: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or LANG_COLORS_FALLBACK.get(name, "#38BDF8")
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]
            lang_colors[name] = color

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
    top_langs = []
    other_bytes = 0
    for idx, (name, sz) in enumerate(sorted_langs):
        if idx < 5:
            top_langs.append({
                "name": name,
                "bytes": sz,
                "pct": round(sz * 100.0 / total_bytes, 1),
                "color": lang_colors.get(name, "#38BDF8"),
            })
        else:
            other_bytes += sz
    if other_bytes > 0:
        top_langs.append({
            "name": "Other",
            "bytes": other_bytes,
            "pct": round(other_bytes * 100.0 / total_bytes, 1),
            "color": "#64748B",
        })

    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    active_days = sum(1 for d in days if d["contributionCount"] > 0)

    # Longest streak in calendar window
    longest_streak = 0
    cur_streak = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur_streak += 1
            longest_streak = max(longest_streak, cur_streak)
        else:
            cur_streak = 0

    return {
        "total_repos": total_repos,
        "total_stars": total_stars,
        "total_contributions": cal["totalContributions"],
        "commit_contributions": cc["totalCommitContributions"],
        "repo_contributions": cc["totalRepositoryContributions"],
        "active_days": active_days,
        "longest_streak": longest_streak,
        "top_langs": top_langs,
        "weeks": weeks,
        "total_days": len(days),
    }


def palette(theme: str) -> dict:
    if theme == "dark":
        return {
            "bg": "#0B1221",
            "card": "#0F172A",
            "card_inner": "#111C33",
            "border": "#1E293B",
            "border_accent": "#1E3A5F",
            "text": "#F8FAFC",
            "text_sub": "#94A3B8",
            "text_muted": "#64748B",
            "accent": "#22D3EE",
            "blue": "#3B82F6",
            "levels": {
                "NONE": "#162033",
                "FIRST_QUARTILE": "#0C4A6E",
                "SECOND_QUARTILE": "#0284C7",
                "THIRD_QUARTILE": "#0EA5E9",
                "FOURTH_QUARTILE": "#22D3EE",
            },
        }
    return {
        "bg": "#FFFFFF",
        "card": "#F8FAFC",
        "card_inner": "#FFFFFF",
        "border": "#E2E8F0",
        "border_accent": "#CBD5E1",
        "text": "#0F172A",
        "text_sub": "#475569",
        "text_muted": "#64748B",
        "accent": "#0284C7",
        "blue": "#2563EB",
        "levels": {
            "NONE": "#E2E8F0",
            "FIRST_QUARTILE": "#BAE6FD",
            "SECOND_QUARTILE": "#38BDF8",
            "THIRD_QUARTILE": "#0284C7",
            "FOURTH_QUARTILE": "#1D4ED8",
        },
    }


def render_overview_svg(m: dict, theme: str) -> str:
    c = palette(theme)
    W, H = 1200, 270
    font_sans = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
    font_mono = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

    # Left card: Activity & Repository Metrics (4 clean stat tiles in 2x2 grid)
    tiles = [
        ("Contributions (12m)", f"{m['total_contributions']:,}", c["accent"]),
        ("Commit Activity", f"{m['commit_contributions']:,}", c["blue"]),
        ("Public Repositories", f"{m['total_repos']:,}", "#38BDF8"),
        ("Active Days (12m)", f"{m['active_days']:,}", "#34D399"),
    ]
    tile_svg = []
    for idx, (label, val, dot) in enumerate(tiles):
        col = idx % 2
        row = idx // 2
        tx = 28 + col * 268
        ty = 72 + row * 86
        tile_svg.append(f'''
        <g transform="translate({tx}, {ty})">
          <rect width="252" height="72" rx="10" fill="{c['card_inner']}" stroke="{c['border']}" stroke-width="1"/>
          <circle cx="18" cy="23" r="3.5" fill="{dot}"/>
          <text x="30" y="27" fill="{c['text_sub']}" font-family="{font_sans}" font-size="12" font-weight="500">{label}</text>
          <text x="18" y="57" fill="{c['text']}" font-family="{font_sans}" font-size="26" font-weight="700" letter-spacing="-0.5">{val}</text>
        </g>''')

    # Right card: Most-Used Languages (stacked bar + crisp 2-col legend)
    bar_x, bar_y, bar_w, bar_h = 640, 82, 520, 14
    bar_segs = []
    cur_x = bar_x
    total_pct = sum(l["pct"] for l in m["top_langs"]) or 100.0
    for i, lang in enumerate(m["top_langs"]):
        seg_w = round(bar_w * (lang["pct"] / total_pct), 2)
        if i == len(m["top_langs"]) - 1:
            seg_w = max(2.0, bar_x + bar_w - cur_x)
        bar_segs.append(f'<rect x="{cur_x}" y="{bar_y}" width="{seg_w}" height="{bar_h}" fill="{lang["color"]}"/>')
        cur_x = round(cur_x + seg_w, 2)

    legend_svg = []
    for idx, lang in enumerate(m["top_langs"]):
        col = idx % 2
        row = idx // 2
        lx = 640 + col * 266
        ly = 128 + row * 38
        legend_svg.append(f'''
        <g transform="translate({lx}, {ly})">
          <circle cx="7" cy="0" r="5" fill="{lang['color']}"/>
          <text x="20" y="4" fill="{c['text']}" font-family="{font_sans}" font-size="13.5" font-weight="500">{lang['name']}</text>
          <text x="248" y="4" text-anchor="end" fill="{c['text_sub']}" font-family="{font_mono}" font-size="12.5">{lang['pct']:.1f}%</text>
        </g>''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub Activity and Language Breakdown for {USERNAME}">
  <defs>
    <clipPath id="barClip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7"/></clipPath>
  </defs>

  <!-- Left Panel: GitHub Activity Overview -->
  <rect x="1" y="1" width="582" height="{H - 2}" rx="14" fill="{c['card']}" stroke="{c['border_accent']}" stroke-width="1.2"/>
  <circle cx="28" cy="36" r="4" fill="{c['accent']}"/>
  <text x="42" y="41" fill="{c['text']}" font-family="{font_sans}" font-size="15" font-weight="600">GitHub Activity Overview</text>
  <text x="556" y="41" text-anchor="end" fill="{c['text_muted']}" font-family="{font_mono}" font-size="11">@{USERNAME}</text>
  {"".join(tile_svg)}

  <!-- Right Panel: Most-Used Languages -->
  <rect x="606" y="1" width="593" height="{H - 2}" rx="14" fill="{c['card']}" stroke="{c['border_accent']}" stroke-width="1.2"/>
  <circle cx="634" cy="36" r="4" fill="{c['blue']}"/>
  <text x="648" y="41" fill="{c['text']}" font-family="{font_sans}" font-size="15" font-weight="600">Most-Used Languages</text>
  <text x="1168" y="41" text-anchor="end" fill="{c['text_muted']}" font-family="{font_mono}" font-size="11">NON-FORK PUBLIC REPOS</text>

  <g clip-path="url(#barClip)">
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{c['border']}"/>
    {"".join(bar_segs)}
  </g>
  {"".join(legend_svg)}
  <text x="640" y="246" fill="{c['text_muted']}" font-family="{font_mono}" font-size="10.5">Aggregated via GitHub GraphQL API · Auto-refreshed weekly via GitHub Actions</text>
</svg>'''


def render_calendar_svg(m: dict, theme: str) -> str:
    c = palette(theme)
    W, H = 1200, 228
    font_sans = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
    font_mono = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

    weeks = m["weeks"][-52:]
    cell = 15
    gap = 4.6
    step = cell + gap
    grid_x = 94
    grid_y = 76

    cells_svg = []
    months_svg = []
    last_month = None
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    for wi, week in enumerate(weeks):
        x = round(grid_x + wi * step, 1)
        first_day = week["firstDay"]
        dt = datetime.strptime(first_day, "%Y-%m-%d")
        if dt.month != last_month and (wi == 0 or wi < 51):
            # Avoid colliding month label at week 0 if week 1 starts a new month
            if not (wi == 0 and len(weeks) > 1 and datetime.strptime(weeks[1]["firstDay"], "%Y-%m-%d").month != dt.month):
                months_svg.append(
                    f'<text x="{x}" y="{grid_y - 10}" fill="{c["text_muted"]}" font-family="{font_mono}" font-size="10.5">{month_names[dt.month - 1]}</text>'
                )
            last_month = dt.month
        for di, day in enumerate(week["contributionDays"]):
            y = round(grid_y + di * step, 1)
            fill = c["levels"].get(day["contributionLevel"], c["levels"]["NONE"])
            cells_svg.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.2" fill="{fill}"/>')

    day_labels = [(1, "Mon"), (3, "Wed"), (5, "Fri")]
    days_svg = [
        f'<text x="{grid_x - 12}" y="{round(grid_y + row * step + 11.5, 1)}" text-anchor="end" fill="{c["text_muted"]}" font-family="{font_mono}" font-size="10.5">{lbl}</text>'
        for row, lbl in day_labels
    ]

    # Intensity legend on top-right
    leg_levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    leg_svg = [f'<text x="1015" y="39" text-anchor="end" fill="{c["text_muted"]}" font-family="{font_mono}" font-size="10">Less</text>']
    for i, lv in enumerate(leg_levels):
        leg_svg.append(f'<rect x="{1024 + i * 17}" y="29" width="12" height="12" rx="2.5" fill="{c["levels"][lv]}"/>')
    leg_svg.append(f'<text x="1116" y="39" fill="{c["text_muted"]}" font-family="{font_mono}" font-size="10">More</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="52-Week GitHub Contribution Calendar for {USERNAME}">
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="{c['card']}" stroke="{c['border_accent']}" stroke-width="1.2"/>
  <circle cx="28" cy="34" r="4" fill="{c['accent']}"/>
  <text x="42" y="39" fill="{c['text']}" font-family="{font_sans}" font-size="15" font-weight="600">Contribution Calendar</text>
  <text x="218" y="39" fill="{c['text_muted']}" font-family="{font_mono}" font-size="11.5">· {m['total_contributions']:,} contributions across {m['active_days']} active days (last 12 months)</text>
  {"".join(leg_svg)}
  {"".join(months_svg)}
  {"".join(days_svg)}
  {"".join(cells_svg)}
</svg>'''


def main() -> None:
    token = get_token()
    user = fetch_github_data(token)
    metrics = compute_metrics(user)

    for theme in ("dark", "light"):
        (ASSETS / f"github-stats-{theme}.svg").write_text(render_overview_svg(metrics, theme), encoding="utf-8")
        (ASSETS / f"github-calendar-{theme}.svg").write_text(render_calendar_svg(metrics, theme), encoding="utf-8")

    print(
        f"Generated 4 SVG stats assets for @{USERNAME}: "
        f"{metrics['total_contributions']} contributions, {metrics['total_repos']} repos, "
        f"top languages={[l['name'] + ' ' + str(l['pct']) + '%' for l in metrics['top_langs']]}"
    )


if __name__ == "__main__":
    main()
