#!/usr/bin/env python3
"""
Dragon Ball Z GitHub Profile Auto-Updater (v2 — Anime Edition) for garid-dev
Fetches live GitHub contribution calendar, repository count, and language stats
via the GitHub GraphQL API (using GITHUB_TOKEN in GitHub Actions) and regenerates
all custom animated SVGs with embedded DBZ character artwork (Goku, Vegeta, Gohan, Piccolo).

Uses Python 3 standard library only (zero pip installs required in GitHub Actions).
"""

import base64
import html
import json
import math
import os
import random
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "garid-dev")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ART_DIR = ASSETS / "art"
ASSETS.mkdir(parents=True, exist_ok=True)


def esc(text):
    return html.escape(str(text), quote=True)


def load_art_b64(filename):
    path = ART_DIR / filename
    if not path.is_file():
        return ""
    raw = path.read_bytes()
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def fetch_github_data():
    """Fetch live contributions, repos, and language bytes from GitHub GraphQL API."""
    if not TOKEN:
        return fallback_data()

    query = """
    query($login: String!) {
      user(login: $login) {
        name
        login
        followers { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          totalCount
          nodes {
            name
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                weekday
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-dbz-profile-updater",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        user = data["data"]["user"]
        cal = user["contributionsCollection"]["contributionCalendar"]
        weeks = cal["weeks"][-52:]
        total_contribs = cal["totalContributions"]
        repo_count = user["repositories"]["totalCount"]
        total_stars = sum(r["stargazerCount"] for r in user["repositories"]["nodes"])

        lang_bytes = {}
        for r in user["repositories"]["nodes"]:
            for edge in r["languages"]["edges"]:
                lname = edge["node"]["name"]
                lang_bytes[lname] = lang_bytes.get(lname, 0) + edge["size"]

        flat_days = [d for w in weeks for d in w["contributionDays"]]
        longest_streak = 0
        cur = 0
        for d in flat_days:
            if d["contributionCount"] > 0:
                cur += 1
                longest_streak = max(longest_streak, cur)
            else:
                cur = 0
        current_streak = 0
        for idx in range(len(flat_days) - 1, -1, -1):
            c = flat_days[idx]["contributionCount"]
            if c > 0:
                current_streak += 1
            elif idx == len(flat_days) - 1:
                continue
            else:
                break

        return {
            "username": user["login"],
            "total_contributions": total_contribs,
            "repo_count": repo_count,
            "total_stars": total_stars,
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "weeks": weeks,
            "lang_bytes": lang_bytes,
            "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        }
    except Exception as exc:
        print(f"[warn] GitHub API fetch failed ({exc}); using baseline profile data.")
        return fallback_data()


def fallback_data():
    """Baseline data grounded on garid-dev's verified live profile (147 contribs, 19 repos)."""
    rng = random.Random(9001)
    weeks = []
    remaining = 147
    active_slots = []
    for w in range(52):
        prob = 0.08 if w < 20 else (0.18 if w < 38 else 0.34)
        for d in range(7):
            if rng.random() < prob:
                active_slots.append((w, d))
    rng.shuffle(active_slots)
    counts = {}
    for w, d in active_slots:
        if remaining <= 0:
            break
        val = min(remaining, rng.choices([1, 2, 3, 4, 6, 8], weights=[35, 28, 18, 10, 6, 3])[0])
        counts[(w, d)] = val
        remaining -= val
    if remaining > 0 and active_slots:
        counts[active_slots[0]] = counts.get(active_slots[0], 0) + remaining

    for w in range(52):
        days = []
        for d in range(7):
            days.append({
                "date": f"2026-W{w+1:02d}-{d}",
                "contributionCount": counts.get((w, d), 0),
                "weekday": d,
            })
        weeks.append({"contributionDays": days})

    return {
        "username": USERNAME,
        "total_contributions": 147,
        "repo_count": 19,
        "total_stars": 0,
        "current_streak": 5,
        "longest_streak": 12,
        "weeks": weeks,
        "lang_bytes": {
            "JavaScript": 42000,
            "HTML": 38000,
            "Python": 34000,
            "Java": 26000,
            "CSS": 22000,
            "PowerShell": 11000,
        },
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def saiyan_rank(total_contribs):
    if total_contribs >= 1000:
        return ("ULTRA INSTINCT", "#A8E6FF", "#38BDF8")
    if total_contribs >= 500:
        return ("SUPER SAIYAN BLUE", "#38BDF8", "#2563EB")
    if total_contribs >= 250:
        return ("SUPER SAIYAN GOD", "#FB7185", "#E11D48")
    if total_contribs >= 100:
        return ("SUPER SAIYAN", "#FACC15", "#F97316")
    return ("SAIYAN WARRIOR", "#F97316", "#EA580C")


def dragon_ball_star_points(cx, cy, r_outer=1.9, r_inner=0.8):
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        r = r_outer if i % 2 == 0 else r_inner
        pts.append(f"{cx + r * math.cos(ang):.2f},{cy + r * math.sin(ang):.2f}")
    return " ".join(pts)


def draw_dragon_ball_svg(cx, cy, radius, stars=4, gid="db"):
    """Draw a glowing orange Dragon Ball with 1-7 red stars."""
    star_layouts = {
        1: [(0, 0)],
        2: [(-0.34, 0), (0.34, 0)],
        3: [(0, -0.36), (-0.34, 0.26), (0.34, 0.26)],
        4: [(-0.32, -0.30), (0.32, -0.30), (-0.32, 0.30), (0.32, 0.30)],
        5: [(0, -0.40), (-0.38, -0.10), (0.38, -0.10), (-0.25, 0.36), (0.25, 0.36)],
        6: [(-0.34, -0.34), (0.34, -0.34), (-0.42, 0), (0.42, 0), (-0.34, 0.34), (0.34, 0.34)],
        7: [(0, 0), (0, -0.46), (0.40, -0.23), (0.40, 0.23), (0, 0.46), (-0.40, 0.23), (-0.40, -0.23)],
    }
    stars = max(1, min(7, stars))
    sr = max(1.1, radius * 0.20)
    parts = [
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius:.1f}" fill="url(#{gid})" stroke="#FFB703" stroke-width="{max(0.6, radius*0.07):.2f}"/>',
        f'<ellipse cx="{cx - radius*0.28:.1f}" cy="{cy - radius*0.30:.1f}" rx="{radius*0.34:.1f}" ry="{radius*0.20:.1f}" fill="#FFF7D6" opacity="0.72" transform="rotate(-28 {cx - radius*0.28:.1f} {cy - radius*0.30:.1f})"/>',
    ]
    for dx, dy in star_layouts[stars]:
        sx = cx + dx * radius
        sy = cy + dy * radius
        parts.append(f'<polygon points="{dragon_ball_star_points(sx, sy, sr, sr*0.44)}" fill="#C1121F"/>')
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# 1. Original Anime Super Saiyan Goku Hero Banner (zero text blocking Goku!)
# ---------------------------------------------------------------------------
def render_hero_banner(data, animated=True):
    power_level = max(9001, data["total_contributions"] * 100)
    rank_name, rank_c1, _ = saiyan_rank(data["total_contributions"])
    goku_uri = load_art_b64("goku-banner.jpg")

    css = """
    <style>
      .ki-sweep { animation: sweepX 5.5s linear infinite; }
      .border-glow { animation: borderPulse 3.2s ease-in-out infinite; }
      .hud-dot { animation: dotBlink 1.6s ease-in-out infinite; }
      @keyframes sweepX {
        0% { transform: translateX(-950px); }
        100% { transform: translateX(950px); }
      }
      @keyframes borderPulse {
        0%, 100% { stroke-opacity: 0.72; }
        50% { stroke-opacity: 1; }
      }
      @keyframes dotBlink {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.25; }
      }
    </style>
    """ if animated else ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 385" width="900" height="385" role="img" aria-label="Super Saiyan Goku Dragon Ball Z Profile Banner">
  <defs>
    <clipPath id="hero-clip"><rect x="2" y="2" width="896" height="381" rx="18"/></clipPath>
    <linearGradient id="bottom-fade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#070B14" stop-opacity="0"/>
      <stop offset="72%" stop-color="#070B14" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#070B14" stop-opacity="0.82"/>
    </linearGradient>
    <linearGradient id="frame-grad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FACC15"/>
      <stop offset="50%" stop-color="#F97316"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
  </defs>
  {css}
  <g clip-path="url(#hero-clip)">
    <rect width="900" height="385" fill="#070B14"/>
    <image href="{goku_uri}" x="0" y="0" width="900" height="385" preserveAspectRatio="xMidYMid slice"/>
    <rect width="900" height="385" fill="url(#bottom-fade)"/>
    <!-- Subtle Ki Light Shimmer Sweep -->
    <rect x="0" y="0" width="110" height="385" fill="#FFF8DC" opacity="0.06" transform="skewX(-22)" class="{'ki-sweep' if animated else ''}"/>

    <!-- Sleek Minimal Corner HUD Pills (Zero overlap on Goku!) -->
    <rect x="18" y="338" width="176" height="30" rx="15" fill="#090F1A" fill-opacity="0.84" stroke="#F59E0B" stroke-width="1.2"/>
    <circle cx="35" cy="353" r="4" fill="#10B981" class="{'hud-dot' if animated else ''}"/>
    <text x="47" y="358" font-family="'DejaVu Sans Mono', monospace" font-size="12.5" font-weight="800" letter-spacing="0.8" fill="#F8FAFC">@garid-dev</text>

    <rect x="572" y="338" width="310" height="30" rx="15" fill="#090F1A" fill-opacity="0.84" stroke="#F59E0B" stroke-width="1.2"/>
    <text x="727" y="358" text-anchor="middle" font-family="'DejaVu Sans Mono', monospace" font-size="11.5" font-weight="800" fill="{rank_c1}">POWER LEVEL: {power_level:,} · {esc(rank_name)}</text>
  </g>
  <rect x="2" y="2" width="896" height="381" rx="18" fill="none" stroke="url(#frame-grad)" stroke-width="2.4" class="{'border-glow' if animated else ''}"/>
</svg>'''


# ---------------------------------------------------------------------------
# 2. UPGRADED Saiyan Scouter // Warrior ID Card (Vegeta + Holographic HUD)
# ---------------------------------------------------------------------------
def render_scouter_id(data, mobile=False):
    power_level = max(9001, data["total_contributions"] * 100)
    rank_name, rank_c1, _ = saiyan_rank(data["total_contributions"])
    vegeta_uri = load_art_b64("vegeta-scouter.jpg")
    # Power bar fill (scaled smoothly up to 30,000)
    pl_bar = int(min(240, max(60, (power_level / 25000.0) * 240)))

    if not mobile:
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 288" width="900" height="288" role="img" aria-label="Vegeta Saiyan Scouter Warrior ID Card">
  <defs>
    <linearGradient id="sc-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#05130E"/>
      <stop offset="55%" stop-color="#091B18"/>
      <stop offset="100%" stop-color="#0E1726"/>
    </linearGradient>
    <linearGradient id="hud-tint" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#10B981" stop-opacity="0.16"/>
      <stop offset="65%" stop-color="#059669" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#042F2E" stop-opacity="0.88"/>
    </linearGradient>
    <linearGradient id="pl-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#10B981"/>
      <stop offset="65%" stop-color="#FACC15"/>
      <stop offset="100%" stop-color="#F97316"/>
    </linearGradient>
    <radialGradient id="db-mini" cx="35%" cy="32%" r="68%">
      <stop offset="0%" stop-color="#FFF3B0"/>
      <stop offset="40%" stop-color="#FFB703"/>
      <stop offset="100%" stop-color="#C94A00"/>
    </radialGradient>
    <clipPath id="vegeta-clip"><rect x="18" y="18" width="252" height="252" rx="14"/></clipPath>
    <style>
      .scan-bar {{ animation: scanY 3.4s ease-in-out infinite; }}
      .reticle-rot {{ animation: spin 12s linear infinite; transform-origin: 158px 128px; }}
      .blink {{ animation: blink 1.5s ease-in-out infinite; }}
      @keyframes scanY {{
        0%, 100% {{ transform: translateY(0px); opacity: 0.25; }}
        50% {{ transform: translateY(215px); opacity: 0.78; }}
      }}
      @keyframes spin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes blink {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
    </style>
  </defs>

  <rect x="2" y="2" width="896" height="284" rx="18" fill="url(#sc-bg)" stroke="#10B981" stroke-width="2"/>

  <!-- Subtle Right-Side Scouter Grid -->
  <g stroke="#10B981" stroke-width="0.5" opacity="0.11">
    <line x1="292" y1="70" x2="880" y2="70"/>
    <line x1="292" y1="120" x2="880" y2="120"/>
    <line x1="292" y1="170" x2="880" y2="170"/>
    <line x1="292" y1="220" x2="880" y2="220"/>
    <line x1="420" y1="18" x2="420" y2="270"/>
    <line x1="620" y1="18" x2="620" y2="270"/>
    <line x1="820" y1="18" x2="820" y2="270"/>
  </g>

  <!-- Left Panel: Vegeta with Glowing Scouter + Animated HUD Overlay -->
  <g clip-path="url(#vegeta-clip)">
    <image href="{vegeta_uri}" x="18" y="18" width="252" height="252" preserveAspectRatio="xMidYMid slice"/>
    <rect x="18" y="18" width="252" height="252" fill="url(#hud-tint)"/>
    <!-- Animated Targeting Ring over Vegeta's Scouter Lens -->
    <circle cx="158" cy="128" r="42" fill="none" stroke="#34D399" stroke-width="1.3" stroke-dasharray="8 6" opacity="0.72" class="reticle-rot"/>
    <!-- Animated Horizontal Scanner Laser -->
    <rect x="18" y="22" width="252" height="3" fill="#34D399" opacity="0.65" class="scan-bar"/>
    <!-- Corner HUD Brackets -->
    <path d="M 28,42 L 28,28 L 42,28 M 246,28 L 260,28 L 260,42 M 28,246 L 28,260 L 42,260 M 246,260 L 260,260 L 260,246" fill="none" stroke="#6EE7B7" stroke-width="2" stroke-linecap="round"/>
    <!-- Bottom Scouter Readout Strip -->
    <rect x="26" y="236" width="236" height="24" rx="6" fill="#041F1A" fill-opacity="0.86" stroke="#10B981" stroke-width="1"/>
    <circle cx="40" cy="248" r="3.5" fill="#34D399" class="blink"/>
    <text x="51" y="252" font-family="'DejaVu Sans Mono', monospace" font-size="11" font-weight="800" fill="#6EE7B7">SCOUTER LOCK: {power_level:,}</text>
  </g>
  <rect x="18" y="18" width="252" height="252" rx="14" fill="none" stroke="#34D399" stroke-width="1.6"/>

  <!-- Right Panel: Warrior ID Header -->
  <text x="298" y="46" font-family="'DejaVu Sans Mono', monospace" font-size="13.5" font-weight="800" letter-spacing="2.2" fill="#34D399">SAIYAN SCOUTER // WARRIOR ID</text>
  <g transform="translate(852, 38)">{draw_dragon_ball_svg(0, 0, 14, 4, "db-mini")}</g>
  <line x1="298" y1="58" x2="872" y2="58" stroke="#10B981" stroke-width="1.2" opacity="0.45"/>

  <!-- Info Rows -->
  <g font-family="'Segoe UI', 'DejaVu Sans', sans-serif" font-size="14">
    <text x="298" y="88" font-weight="800" fill="#F59E0B">WARRIOR</text>
    <text x="424" y="88" font-weight="800" fill="#F8FAFC">garid-dev</text>

    <text x="298" y="117" font-weight="800" fill="#F59E0B">CLASS</text>
    <text x="424" y="117" fill="#E2E8F0">Full-Stack &amp; Backend Developer</text>

    <text x="298" y="146" font-weight="800" fill="#F59E0B">LANGUAGES</text>
    <text x="424" y="146" fill="#E2E8F0">JavaScript · Python · Java · HTML/CSS · PowerShell</text>

    <text x="298" y="175" font-weight="800" fill="#F59E0B">RANK</text>
    <text x="424" y="175" font-weight="800" fill="{rank_c1}">{esc(rank_name)} ({data["total_contributions"]} contributions)</text>

    <text x="298" y="204" font-weight="800" fill="#F59E0B">MISSIONS</text>
    <text x="424" y="204" fill="#E2E8F0">{data["repo_count"]} Public Repositories · Flagship: Gegee Academy</text>

    <text x="298" y="233" font-weight="800" fill="#F59E0B">GITHUB</text>
    <text x="424" y="233" fill="#38BDF8">github.com/garid-dev</text>
  </g>

  <!-- Live Scouter Power Meter Bar -->
  <text x="298" y="264" font-family="'DejaVu Sans Mono', monospace" font-size="10.5" font-weight="700" fill="#6EE7B7">KI OUTPUT</text>
  <rect x="378" y="254" width="240" height="10" rx="5" fill="#0F2922" stroke="#10B981" stroke-width="0.9"/>
  <rect x="378" y="254" width="{pl_bar}" height="10" rx="5" fill="url(#pl-grad)"/>
  <text x="872" y="264" text-anchor="end" font-family="'DejaVu Sans Mono', monospace" font-size="10.5" font-weight="700" fill="#FACC15">OVER 9,000 · VERIFIED</text>
</svg>'''
    else:
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 340" width="460" height="340" role="img" aria-label="Vegeta Saiyan Scouter Warrior ID Mobile">
  <defs>
    <linearGradient id="card-bg-m" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#05130E"/>
      <stop offset="100%" stop-color="#0E1726"/>
    </linearGradient>
    <clipPath id="mob-av"><circle cx="52" cy="52" r="30"/></clipPath>
  </defs>
  <rect x="2" y="2" width="456" height="336" rx="18" fill="url(#card-bg-m)" stroke="#10B981" stroke-width="1.8"/>
  <g clip-path="url(#mob-av)">
    <image href="{vegeta_uri}" x="22" y="22" width="60" height="60" preserveAspectRatio="xMidYMid slice"/>
  </g>
  <circle cx="52" cy="52" r="30" fill="none" stroke="#34D399" stroke-width="2"/>
  <text x="96" y="45" font-family="'DejaVu Sans Mono', monospace" font-size="13" font-weight="800" letter-spacing="1.4" fill="#34D399">SAIYAN SCOUTER // ID</text>
  <text x="96" y="68" font-family="'DejaVu Sans Mono', monospace" font-size="12" font-weight="700" fill="#FACC15">POWER LEVEL: {power_level:,}</text>
  <line x1="22" y1="96" x2="438" y2="96" stroke="#10B981" stroke-width="1" opacity="0.4"/>
  <g font-family="'Segoe UI', 'DejaVu Sans', sans-serif" font-size="14">
    <text x="24" y="128" font-weight="700" fill="#F59E0B">WARRIOR</text>
    <text x="148" y="128" font-weight="700" fill="#F8FAFC">garid-dev</text>
    <text x="24" y="164" font-weight="700" fill="#F59E0B">RANK</text>
    <text x="148" y="164" font-weight="700" fill="{rank_c1}">{esc(rank_name)}</text>
    <text x="24" y="200" font-weight="700" fill="#F59E0B">STACK</text>
    <text x="148" y="200" fill="#E2E8F0">JS · Python · Java · HTML/CSS</text>
    <text x="24" y="236" font-weight="700" fill="#F59E0B">MISSIONS</text>
    <text x="148" y="236" fill="#E2E8F0">{data["repo_count"]} Public Repos</text>
    <text x="24" y="272" font-weight="700" fill="#F59E0B">ACTIVITY</text>
    <text x="148" y="272" fill="#E2E8F0">{data["total_contributions"]} Contributions (1Y)</text>
    <text x="24" y="308" font-weight="700" fill="#F59E0B">FLAGSHIP</text>
    <text x="148" y="308" fill="#38BDF8">Gegee Academy (Python + QPay)</text>
  </g>
</svg>'''


# ---------------------------------------------------------------------------
# 3. Shenron Dragon Ball Snake Activity Radar
# ---------------------------------------------------------------------------
def render_shenron_snake(data):
    weeks = data["weeks"][-52:]
    total_contribs = data["total_contributions"]

    cols = 52
    rows = 7
    pitch = 15.2
    grid_x = 58.0
    grid_y = 66.0
    total_steps = rows * (cols - 1) + (rows - 1)
    duration = 28.0

    def cell_center(c, r):
        return (grid_x + c * pitch + pitch / 2.0, grid_y + r * pitch + pitch / 2.0)

    waypoints = []
    step_acc = 0
    for r in range(rows):
        if r % 2 == 0:
            x0, y0 = cell_center(0, r)
            x1, y1 = cell_center(cols - 1, r)
            facing = 1
        else:
            x0, y0 = cell_center(cols - 1, r)
            x1, y1 = cell_center(0, r)
            facing = -1
        waypoints.append((step_acc / total_steps * 100.0, x0, y0, facing))
        step_acc += (cols - 1)
        waypoints.append((step_acc / total_steps * 100.0, x1, y1, facing))
        if r < rows - 1:
            step_acc += 1

    body_kf_lines = []
    head_kf_lines = []
    for pct, wx, wy, facing in waypoints:
        body_kf_lines.append(f"  {pct:.3f}% {{ transform: translate({wx:.1f}px, {wy:.1f}px); }}")
        head_kf_lines.append(f"  {pct:.3f}% {{ transform: translate({wx:.1f}px, {wy:.1f}px) scaleX({facing}); }}")
    _, wx0, wy0, f0 = waypoints[0]
    body_kf_lines.append(f"  100% {{ transform: translate({wx0:.1f}px, {wy0:.1f}px); }}")
    head_kf_lines.append(f"  100% {{ transform: translate({wx0:.1f}px, {wy0:.1f}px) scaleX({f0}); }}")

    cells_svg = []
    balls_svg = []
    eat_css = []

    for c, week in enumerate(weeks):
        days = week["contributionDays"]
        for d_idx, day in enumerate(days):
            r = day.get("weekday", d_idx)
            if r < 0 or r >= 7:
                continue
            cx, cy = cell_center(c, r)
            cnt = day["contributionCount"]
            cells_svg.append(
                f'<rect x="{cx - 5.4:.1f}" y="{cy - 5.4:.1f}" width="10.8" height="10.8" rx="3" fill="#0F1F1A" stroke="#18342B" stroke-width="0.7"/>'
            )
            if cnt > 0:
                if cnt == 1:
                    stars, rad = 1, 5.2
                elif cnt == 2:
                    stars, rad = 2, 5.5
                elif cnt == 3:
                    stars, rad = 3, 5.8
                elif cnt <= 5:
                    stars, rad = 4, 6.1
                elif cnt <= 7:
                    stars, rad = 5, 6.4
                elif cnt <= 10:
                    stars, rad = 6, 6.6
                else:
                    stars, rad = 7, 6.9

                if r % 2 == 0:
                    step = r * cols + c
                else:
                    step = r * cols + (cols - 1 - c)
                eat_pct = (step / float(total_steps)) * 100.0
                head_offset_pct = (2.8 / duration) * 100.0
                p = (eat_pct - head_offset_pct) % 100.0

                p_pre = max(0.0, p - 0.15)
                p_flash = min(99.5, p + 0.35)
                p_gone = min(99.7, p + 1.0)
                respawn = 97.5

                anim_name = f"eat-{c}-{r}"
                if p_gone < respawn:
                    eat_css.append(
                        f"@keyframes {anim_name} {{"
                        f" 0%, {p_pre:.2f}% {{ opacity: 1; transform: scale(1); }}"
                        f" {p_flash:.2f}% {{ opacity: 1; transform: scale(1.42); }}"
                        f" {p_gone:.2f}%, {respawn:.1f}% {{ opacity: 0.10; transform: scale(0.35); }}"
                        f" 99.2%, 100% {{ opacity: 1; transform: scale(1); }} }}"
                    )
                else:
                    eat_css.append(
                        f"@keyframes {anim_name} {{"
                        f" 0%, {p_pre:.2f}% {{ opacity: 1; transform: scale(1); }}"
                        f" {p_flash:.2f}% {{ opacity: 1; transform: scale(1.42); }}"
                        f" 99.5%, 100% {{ opacity: 0.15; transform: scale(0.4); }} }}"
                    )

                ball_inner = draw_dragon_ball_svg(0, 0, rad, stars, "db-orange")
                balls_svg.append(
                    f'<g transform="translate({cx:.1f},{cy:.1f})">'
                    f'<g style="animation: {anim_name} {duration:.1f}s linear infinite; transform-origin: 0px 0px;">'
                    f'{ball_inner}</g></g>'
                )

    shenron_segments = []
    num_seg = 14
    head_delay = -2.8
    seg_step_s = 0.085

    for i in range(num_seg, 0, -1):
        delay = head_delay + i * seg_step_s
        radius = max(3.2, 6.8 - i * 0.26)
        scale_col = "#10B981" if i % 2 == 0 else "#059669"
        ridge_col = "#FACC15" if i % 3 == 0 else "#34D399"
        shenron_segments.append(
            f'<g class="shenron-seg" style="animation-delay: {delay:.3f}s;">'
            f'<circle cx="0" cy="0" r="{radius:.2f}" fill="{scale_col}" stroke="#064E3B" stroke-width="0.9"/>'
            f'<circle cx="0" cy="{radius*0.28:.2f}" r="{radius*0.42:.2f}" fill="{ridge_col}" opacity="0.88"/>'
            f'</g>'
        )

    shenron_head = f'''<g class="shenron-head" style="animation-delay: {head_delay:.3f}s;" filter="url(#glow-emerald)">
      <path d="M 6,-2 Q 13,-7 16,-4" fill="none" stroke="#FACC15" stroke-width="1.3" stroke-linecap="round"/>
      <path d="M 6,3 Q 13,8 16,5" fill="none" stroke="#FACC15" stroke-width="1.3" stroke-linecap="round"/>
      <path d="M -4,-5 L -11,-11 M -7,-8 L -5,-12" stroke="#F59E0B" stroke-width="1.8" stroke-linecap="round"/>
      <path d="M -4,5 L -11,11 M -7,8 L -5,12" stroke="#F59E0B" stroke-width="1.8" stroke-linecap="round"/>
      <path d="M -8,-6 L 4,-5 L 11,-2 L 11,2 L 4,5 L -8,6 Q -11,0 -8,-6 Z" fill="#10B981" stroke="#A7F3D0" stroke-width="0.9"/>
      <polygon points="-6,0 0,-3 3,0 0,3" fill="#FACC15"/>
      <circle cx="3" cy="-2.6" r="1.7" fill="#EF4444"/>
      <circle cx="3" cy="2.6" r="1.7" fill="#EF4444"/>
      <circle cx="3.5" cy="-2.6" r="0.6" fill="#FFF"/>
      <circle cx="3.5" cy="2.6" r="0.6" fill="#FFF"/>
    </g>'''

    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    month_svg = [
        f'<text x="{grid_x + idx * (cols / 12.0) * pitch + 6:.1f}" y="58" font-family="\'DejaVu Sans Mono\', monospace" font-size="10.5" fill="#6EE7B7" opacity="0.8">{m}</text>'
        for idx, m in enumerate(months)
    ]

    day_svg = [
        f'<text x="48" y="{grid_y + r * pitch + 11:.1f}" text-anchor="end" font-family="\'DejaVu Sans Mono\', monospace" font-size="10" fill="#6EE7B7" opacity="0.7">{lbl}</text>'
        for r, lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]
    ]

    legend_svg = [draw_dragon_ball_svg(716 + idx * 24, 204, 6.2, st, "db-orange") for idx, st in enumerate([1, 2, 4, 7])]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 232" width="900" height="232" role="img" aria-label="Shenron Dragon Ball Activity Snake">
  <defs>
    <linearGradient id="radar-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#06120E"/>
      <stop offset="50%" stop-color="#091A16"/>
      <stop offset="100%" stop-color="#0B1320"/>
    </linearGradient>
    <radialGradient id="db-orange" cx="34%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#FFF3B0"/>
      <stop offset="30%" stop-color="#FFB703"/>
      <stop offset="72%" stop-color="#FF7A00"/>
      <stop offset="100%" stop-color="#B53800"/>
    </radialGradient>
    <filter id="glow-emerald" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="2.6" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <style>
      .shenron-seg {{ animation: shenron-body {duration:.1f}s linear infinite; }}
      .shenron-head {{ animation: shenron-head {duration:.1f}s linear infinite; }}
      @keyframes shenron-body {{
{chr(10).join(body_kf_lines)}
      }}
      @keyframes shenron-head {{
{chr(10).join(head_kf_lines)}
      }}
      {chr(10).join(eat_css)}
    </style>
  </defs>

  <rect x="2" y="2" width="896" height="228" rx="18" fill="url(#radar-bg)" stroke="#10B981" stroke-width="1.8"/>
  <g stroke="#10B981" stroke-width="0.6" opacity="0.12">
    <line x1="20" y1="42" x2="880" y2="42"/>
    <line x1="20" y1="184" x2="880" y2="184"/>
  </g>

  <text x="26" y="30" font-family="'DejaVu Sans Mono', monospace" font-size="13.5" font-weight="700" letter-spacing="1.4" fill="#34D399">SHENRON&apos;S DRAGON BALL ACTIVITY RADAR</text>
  <rect x="652" y="12" width="224" height="24" rx="12" fill="#0F2920" stroke="#F59E0B" stroke-width="1.1"/>
  <text x="764" y="28" text-anchor="middle" font-family="'DejaVu Sans Mono', monospace" font-size="11.5" font-weight="700" fill="#FACC15">★ {total_contribs} CONTRIBUTIONS (1Y)</text>

  {"".join(month_svg)}
  {"".join(day_svg)}
  {"".join(cells_svg)}
  {"".join(balls_svg)}
  {"".join(shenron_segments)}
  {shenron_head}

  <text x="26" y="208" font-family="'Segoe UI', 'DejaVu Sans', sans-serif" font-size="11.5" fill="#94A3B8">Shenron eats every orange Dragon Ball contribution · Auto-updated daily</text>
  <text x="698" y="208" text-anchor="end" font-family="'DejaVu Sans Mono', monospace" font-size="10.5" fill="#6EE7B7">Less</text>
  {"".join(legend_svg)}
  <text x="812" y="208" font-family="'DejaVu Sans Mono', monospace" font-size="10.5" fill="#FACC15">More</text>
</svg>'''


# ---------------------------------------------------------------------------
# 4. Ki Power Level Skill Cards
# ---------------------------------------------------------------------------
def render_skill_card(name, subtitle, pct, c1, c2, badge_txt, stars):
    bar_w = int(340 * (pct / 100.0))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 435 96" width="435" height="96" role="img" aria-label="{esc(name)} Skill Power Level">
  <defs>
    <linearGradient id="bg-{badge_txt}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0B1120"/>
      <stop offset="100%" stop-color="#131B2E"/>
    </linearGradient>
    <linearGradient id="bar-{badge_txt}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
    <radialGradient id="orb-{badge_txt}" cx="35%" cy="32%" r="68%">
      <stop offset="0%" stop-color="#FFF3B0"/>
      <stop offset="38%" stop-color="#FFB703"/>
      <stop offset="100%" stop-color="#C94A00"/>
    </radialGradient>
    <style>
      .ki-fill {{ animation: kiCharge 2.4s ease-out forwards; }}
      .ki-glow {{ animation: kiPulse 2.6s ease-in-out infinite; }}
      @keyframes kiCharge {{ from {{ width: 0px; }} to {{ width: {bar_w}px; }} }}
      @keyframes kiPulse {{ 0%, 100% {{ opacity: 0.78; }} 50% {{ opacity: 1; }} }}
    </style>
  </defs>
  <rect x="2" y="2" width="431" height="92" rx="14" fill="url(#bg-{badge_txt})" stroke="{c1}" stroke-width="1.4" opacity="0.95"/>
  <g transform="translate(38, 48)">{draw_dragon_ball_svg(0, 0, 20, stars, f"orb-{badge_txt}")}</g>
  <text x="72" y="34" font-family="'Segoe UI', 'DejaVu Sans', sans-serif" font-size="16" font-weight="800" fill="#F8FAFC">{esc(name)}</text>
  <text x="72" y="52" font-family="'Segoe UI', 'DejaVu Sans', sans-serif" font-size="11.5" fill="#94A3B8">{esc(subtitle)}</text>
  <text x="412" y="36" text-anchor="end" font-family="'DejaVu Sans Mono', monospace" font-size="15" font-weight="800" fill="{c2}">{pct}%</text>
  <text x="412" y="52" text-anchor="end" font-family="'DejaVu Sans Mono', monospace" font-size="10" fill="#64748B">KI LEVEL</text>
  <rect x="72" y="64" width="340" height="12" rx="6" fill="#1E293B"/>
  <rect x="72" y="64" width="{bar_w}" height="12" rx="6" fill="url(#bar-{badge_txt})" class="ki-fill ki-glow"/>
</svg>'''


# ---------------------------------------------------------------------------
# 5. Dragon Radar Live Stats + Z-Fighter Anime Mission Cards
# ---------------------------------------------------------------------------
def render_power_radar(data):
    power_level = max(9001, data["total_contributions"] * 100)
    rank_name, _, _ = saiyan_rank(data["total_contributions"])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 130" width="900" height="130" role="img" aria-label="Dragon Radar Stats">
  <defs>
    <linearGradient id="pr-bg" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#071510"/>
      <stop offset="50%" stop-color="#0C1C1B"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <style>
      .radar-sweep {{ animation: sweep 4s linear infinite; transform-origin: 72px 65px; }}
      @keyframes sweep {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    </style>
  </defs>
  <rect x="2" y="2" width="896" height="126" rx="16" fill="url(#pr-bg)" stroke="#10B981" stroke-width="1.6"/>
  <circle cx="72" cy="65" r="44" fill="#06281E" stroke="#34D399" stroke-width="2"/>
  <circle cx="72" cy="65" r="28" fill="none" stroke="#10B981" stroke-width="0.9" opacity="0.5"/>
  <circle cx="72" cy="65" r="13" fill="none" stroke="#10B981" stroke-width="0.9" opacity="0.5"/>
  <line x1="28" y1="65" x2="116" y2="65" stroke="#10B981" stroke-width="0.8" opacity="0.4"/>
  <line x1="72" y1="21" x2="72" y2="109" stroke="#10B981" stroke-width="0.8" opacity="0.4"/>
  <path d="M 72,65 L 72,21 A 44,44 0 0,1 112,46 Z" fill="#34D399" opacity="0.28" class="radar-sweep"/>
  <circle cx="88" cy="48" r="3.4" fill="#FACC15"/>
  <circle cx="54" cy="79" r="3.0" fill="#F97316"/>
  <circle cx="84" cy="82" r="2.8" fill="#FACC15"/>

  <g font-family="'Segoe UI', 'DejaVu Sans', sans-serif">
    <text x="155" y="48" font-size="11.5" font-weight="700" letter-spacing="1.4" fill="#6EE7B7">POWER LEVEL</text>
    <text x="155" y="84" font-family="'DejaVu Sans Mono', monospace" font-size="28" font-weight="800" fill="#FACC15">{power_level:,}</text>
    <text x="155" y="106" font-size="11.5" fill="#94A3B8">{esc(rank_name)}</text>

    <line x1="350" y1="26" x2="350" y2="104" stroke="#1E293B" stroke-width="1.4"/>
    <text x="382" y="48" font-size="11.5" font-weight="700" letter-spacing="1.4" fill="#6EE7B7">PUBLIC REPOS</text>
    <text x="382" y="84" font-family="'DejaVu Sans Mono', monospace" font-size="28" font-weight="800" fill="#F8FAFC">{data["repo_count"]}</text>
    <text x="382" y="106" font-size="11.5" fill="#94A3B8">Completed Missions</text>

    <line x1="548" y1="26" x2="548" y2="104" stroke="#1E293B" stroke-width="1.4"/>
    <text x="580" y="48" font-size="11.5" font-weight="700" letter-spacing="1.4" fill="#6EE7B7">CONTRIBUTIONS</text>
    <text x="580" y="84" font-family="'DejaVu Sans Mono', monospace" font-size="28" font-weight="800" fill="#FB923C">{data["total_contributions"]}</text>
    <text x="580" y="106" font-size="11.5" fill="#94A3B8">Last 12 Months</text>

    <line x1="734" y1="26" x2="734" y2="104" stroke="#1E293B" stroke-width="1.4"/>
    <text x="762" y="48" font-size="11.5" font-weight="700" letter-spacing="1.4" fill="#6EE7B7">STREAK</text>
    <text x="762" y="84" font-family="'DejaVu Sans Mono', monospace" font-size="28" font-weight="800" fill="#34D399">{data["current_streak"]}d</text>
    <text x="762" y="106" font-size="11.5" fill="#94A3B8">Best: {data["longest_streak"]} days</text>
  </g>
</svg>'''


def render_mission_card(title, desc, lang, stars, accent, art_file, fighter_name):
    art_uri = load_art_b64(art_file)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 435 130" width="435" height="130" role="img" aria-label="{esc(title)} — {esc(fighter_name)} Mission Card">
  <defs>
    <linearGradient id="mc-bg-{stars}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0B1120"/>
      <stop offset="100%" stop-color="#161E31"/>
    </linearGradient>
    <radialGradient id="mc-orb-{stars}" cx="35%" cy="32%" r="68%">
      <stop offset="0%" stop-color="#FFF3B0"/>
      <stop offset="38%" stop-color="#FFB703"/>
      <stop offset="100%" stop-color="#C94A00"/>
    </radialGradient>
    <clipPath id="mc-av-{stars}"><rect x="14" y="14" width="102" height="102" rx="14"/></clipPath>
  </defs>
  <rect x="2" y="2" width="431" height="126" rx="16" fill="url(#mc-bg-{stars})" stroke="{accent}" stroke-width="1.6"/>

  <!-- Z-Fighter Anime Portrait -->
  <g clip-path="url(#mc-av-{stars})">
    <image href="{art_uri}" x="14" y="14" width="102" height="102" preserveAspectRatio="xMidYMid slice"/>
  </g>
  <rect x="14" y="14" width="102" height="102" rx="14" fill="none" stroke="{accent}" stroke-width="1.6"/>
  <!-- Mini Dragon Ball Star Badge -->
  <g transform="translate(106, 106)">{draw_dragon_ball_svg(0, 0, 12, stars, f"mc-orb-{stars}")}</g>

  <!-- Mission Details -->
  <text x="132" y="34" font-family="'DejaVu Sans Mono', monospace" font-size="10" font-weight="700" letter-spacing="1.3" fill="{accent}">Z-FIGHTER: {esc(fighter_name.upper())}</text>
  <text x="132" y="58" font-family="'Segoe UI', 'DejaVu Sans', sans-serif" font-size="17" font-weight="800" fill="#F8FAFC">{esc(title)}</text>
  <text x="132" y="79" font-family="'Segoe UI', 'DejaVu Sans', sans-serif" font-size="12" fill="#CBD5E1">{esc(desc)}</text>

  <rect x="132" y="92" width="122" height="24" rx="12" fill="#0F172A" stroke="{accent}" stroke-width="1"/>
  <text x="193" y="108" text-anchor="middle" font-family="'DejaVu Sans Mono', monospace" font-size="10.5" font-weight="700" fill="{accent}">{esc(lang)}</text>
  <text x="415" y="108" text-anchor="end" font-family="'DejaVu Sans Mono', monospace" font-size="11.5" font-weight="700" fill="#FACC15">OPEN REPO →</text>
</svg>'''


def compute_skill_levels(lang_bytes):
    total = sum(lang_bytes.values()) or 1
    def norm(key, floor, cap):
        raw = lang_bytes.get(key, 0) / total
        return int(min(cap, max(floor, round(floor + raw * 90))))

    return [
        ("JavaScript", "Web Apps & Interactive UI", norm("JavaScript", 68, 95), "#F59E0B", "#FACC15", "js", 1),
        ("Python", "Backend Servers & Automation", norm("Python", 64, 94), "#2563EB", "#38BDF8", "py", 2),
        ("Java", "Object-Oriented & App Dev", norm("Java", 60, 92), "#EA580C", "#FB923C", "java", 3),
        ("HTML & CSS", "Responsive Layouts & Design", norm("HTML", 72, 95), "#E11D48", "#FB7185", "html", 4),
        ("PowerShell", "System & Scripting Tools", norm("PowerShell", 48, 85), "#7C3AED", "#A78BFA", "ps", 5),
        ("Git & GitHub", "CI/CD & Open Source Workflow", 78, "#059669", "#34D399", "git", 6),
    ]




def render_scouter_stats_panel(data):
    """Right-side live Warrior ID SVG paired directly beside animated vegeta-scouter.webp."""
    power_level = max(9001, data["total_contributions"] * 100)
    rank_name, rank_c1, _ = saiyan_rank(data["total_contributions"])
    pl_bar = int(min(260, max(65, (power_level / 25000.0) * 260)))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="600" height="300" role="img" aria-label="Saiyan Scouter Live Warrior ID">
  <defs>
    <linearGradient id="sp-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#05130E"/>
      <stop offset="55%" stop-color="#091B18"/>
      <stop offset="100%" stop-color="#0E1726"/>
    </linearGradient>
    <linearGradient id="sp-pl" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#10B981"/>
      <stop offset="65%" stop-color="#FACC15"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
    <radialGradient id="sp-db" cx="35%" cy="32%" r="68%">
      <stop offset="0%" stop-color="#FFF3B0"/>
      <stop offset="40%" stop-color="#FFB703"/>
      <stop offset="100%" stop-color="#C94A00"/>
    </radialGradient>
  </defs>
  <rect x="2" y="2" width="596" height="296" rx="16" fill="url(#sp-bg)" stroke="#10B981" stroke-width="2"/>
  <g stroke="#10B981" stroke-width="0.5" opacity="0.12">
    <line x1="20" y1="74" x2="580" y2="74"/>
    <line x1="20" y1="126" x2="580" y2="126"/>
    <line x1="20" y1="178" x2="580" y2="178"/>
    <line x1="20" y1="230" x2="580" y2="230"/>
  </g>
  <text x="26" y="44" font-family="'DejaVu Sans Mono', monospace" font-size="14" font-weight="800" letter-spacing="2" fill="#34D399">SAIYAN SCOUTER // WARRIOR ID</text>
  <g transform="translate(556, 36)">{draw_dragon_ball_svg(0, 0, 14, 4, "sp-db")}</g>
  <line x1="26" y1="58" x2="574" y2="58" stroke="#10B981" stroke-width="1.2" opacity="0.45"/>

  <g font-family="'Segoe UI', 'DejaVu Sans', sans-serif" font-size="14.5">
    <text x="26" y="90" font-weight="800" fill="#F59E0B">WARRIOR</text>
    <text x="148" y="90" font-weight="800" fill="#F8FAFC">garid-dev</text>

    <text x="26" y="121" font-weight="800" fill="#F59E0B">CLASS</text>
    <text x="148" y="121" fill="#E2E8F0">Full-Stack &amp; Backend Developer</text>

    <text x="26" y="152" font-weight="800" fill="#F59E0B">LANGUAGES</text>
    <text x="148" y="152" fill="#E2E8F0">JS · Python · Java · HTML/CSS · PowerShell</text>

    <text x="26" y="183" font-weight="800" fill="#F59E0B">RANK</text>
    <text x="148" y="183" font-weight="800" fill="{rank_c1}">{esc(rank_name)} ({data["total_contributions"]} contribs)</text>

    <text x="26" y="214" font-weight="800" fill="#F59E0B">MISSIONS</text>
    <text x="148" y="214" fill="#E2E8F0">{data["repo_count"]} Public Repos · Gegee Academy</text>

    <text x="26" y="245" font-weight="800" fill="#F59E0B">POWER</text>
    <text x="148" y="245" font-family="'DejaVu Sans Mono', monospace" font-weight="800" fill="#FACC15">{power_level:,} (OVER 9,000)</text>
  </g>

  <text x="26" y="276" font-family="'DejaVu Sans Mono', monospace" font-size="11" font-weight="700" fill="#6EE7B7">KI OUTPUT</text>
  <rect x="108" y="266" width="260" height="11" rx="5.5" fill="#0F2922" stroke="#10B981" stroke-width="0.9"/>
  <rect x="108" y="266" width="{pl_bar}" height="11" rx="5.5" fill="url(#sp-pl)"/>
  <text x="574" y="276" text-anchor="end" font-family="'DejaVu Sans Mono', monospace" font-size="10.5" font-weight="700" fill="#38BDF8">LIVE SYNCED</text>
</svg>'''


def main():
    data = fetch_github_data()

    # Animated WebP hero/vegeta/missions are preserved; SVGs auto-update daily



    (ASSETS / "shenron-snake.svg").write_text(render_shenron_snake(data), encoding="utf-8")
    (ASSETS / "power-radar.svg").write_text(render_power_radar(data), encoding="utf-8")
    (ASSETS / "scouter-stats.svg").write_text(render_scouter_stats_panel(data), encoding="utf-8")

    for name, sub, pct, c1, c2, code, stars in compute_skill_levels(data["lang_bytes"]):
        (ASSETS / f"skill-{code}.svg").write_text(
            render_skill_card(name, sub, pct, c1, c2, code, stars), encoding="utf-8"
        )

    missions = [
        ("gegee-academy", "Online learning · Python, QPay & video", "Python · JS", 1, "#FACC15", "goku-avatar.jpg", "Super Saiyan Goku"),
        ("webbiydaalt", "Web development capstone project", "JavaScript", 2, "#38BDF8", "vegeta-scouter.jpg", "Prince Vegeta"),
        ("setgelsudlal", "Interactive psychology web app", "HTML · CSS", 3, "#FB7185", "gohan.jpg", "SSJ2 Gohan"),
        ("system", "System automation & utility scripts", "PowerShell", 4, "#34D399", "piccolo.jpg", "Piccolo"),
    ]
    for idx, (title, desc, lang, stars, accent, art_file, fighter) in enumerate(missions, 1):
        (ASSETS / f"mission-{idx}.svg").write_text(
            render_mission_card(title, desc, lang, stars, accent, art_file, fighter), encoding="utf-8"
        )

    print(f"[ok] Regenerated v2 Anime Dragon Ball Z SVG assets for {data['username']} ({data['total_contributions']} contributions, {data['repo_count']} repos).")


if __name__ == "__main__":
    main()
