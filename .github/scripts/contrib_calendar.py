"""Draws assets/calendar.svg, a soft 3D view of the last year of contributions.

Uses only the standard library and the public contributions page.
Usage: python3 contrib_calendar.py USERNAME OUTPUT.svg
"""
import datetime as dt
import re
import sys
import urllib.request

PALETTE = ["#b9a7f5", "#f3a9cf", "#fbbf9b", "#f5dc9a", "#9fe0c3", "#9cc9f7"]
FONT = "'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"
WEEK = (19.4, 4.3)  # screen step for one week
DAY = (-13, 11.5)  # screen step for one day
ORIGIN = (128, 244)


def rgb(h):
    return [int(h[i : i + 2], 16) for i in (1, 3, 5)]


def mix(a, b, t):
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(rgb(a), rgb(b)))


def fetch(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions", headers={"User-Agent": "profile-calendar"}
    )
    page = urllib.request.urlopen(req, timeout=30).read().decode()
    tips = dict(re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)<', page))
    days = {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", page):
        date = re.search(r'data-date="([^"]+)"', cell)[1]
        tip = tips[re.search(r'\bid="([^"]+)"', cell)[1]]
        n = re.match(r"([\d,]+) contribution", tip)
        days[dt.date.fromisoformat(date)] = int(n[1].replace(",", "")) if n else 0
    if len(days) < 300:
        sys.exit(f"Only found {len(days)} days, keeping the old calendar")
    return dict(sorted(days.items()))


def longest_streak(days):
    best = run = 0
    for n in days.values():
        run = run + 1 if n else 0
        best = max(best, run)
    return best


def draw(days):
    first = next(iter(days))
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    weeks = (max(days) - start).days // 7 + 1
    peak = max(max(days.values()), 1)
    (wx, wy), (dx, dy) = WEEK, DAY
    a, b = (wx * 0.84, wy * 0.84), (dx * 0.84, dy * 0.84)
    rows = [[] for _ in range(weeks)]
    labels, last_label = [], -9
    for date, n in days.items():
        w, d = divmod((date - start).days, 7)
        x, y = ORIGIN[0] + w * wx + d * dx, ORIGIN[1] + w * wy + d * dy
        pos = w / max(weeks - 1, 1) * (len(PALETTE) - 1)
        i = min(int(pos), len(PALETTE) - 2)
        hue = mix(PALETTE[i], PALETTE[i + 1], pos - i)
        if date.day == 1 and w - last_label > 2:
            labels.append((w, date.strftime("%b")))
            last_label = w
        top = f"l{a[0]:.1f} {a[1]:.1f}l{b[0]:.1f} {b[1]:.1f}l{-a[0]:.1f} {-a[1]:.1f}z"
        if not n:
            rows[w].append(f'<path d="M{x:.1f} {y:.1f}{top}" fill="{mix("#403a61", hue, .14)}"/>')
            continue
        t = (n / peak) ** 0.5
        h = 10 + 140 * t
        face = mix(hue, "#ffffff", 0.12 + 0.28 * t)
        x3, y3 = x + b[0], y + b[1]
        x2, y2 = x3 + a[0], y3 + a[1]
        x1, y1 = x + a[0], y + a[1]
        rows[w].append(
            f'<g class="b" style="transform-origin:{x3:.0f}px {y2:.0f}px;animation-delay:{w * .03 + d * .02:.2f}s">'
            f"<title>{n} on {date:%d %b %Y}</title>"
            f'<path d="M{x3:.1f} {y3:.1f}L{x2:.1f} {y2:.1f}V{y2 - h:.1f}L{x3:.1f} {y3 - h:.1f}z" fill="{mix(hue, "#4a3f78", .2)}"/>'
            f'<path d="M{x2:.1f} {y2:.1f}L{x1:.1f} {y1:.1f}V{y1 - h:.1f}L{x2:.1f} {y2 - h:.1f}z" fill="{mix(hue, "#3b3263", .45)}"/>'
            f'<path d="M{x:.1f} {y - h:.1f}{top}" fill="{face}"/></g>'
        )
    grid = "".join(
        f'<g class="w" style="animation-delay:{w * .11 - 9:.2f}s">{"".join(r)}</g>' for w, r in enumerate(rows)
    )
    names = "".join(
        f'<text x="{ORIGIN[0] + w * wx + 7 * dx - 4:.0f}" y="{ORIGIN[1] + w * wy + 7 * dy + 26:.0f}">{m}</text>'
        for w, m in labels
    )
    total = sum(days.values())
    stats = [
        (f"{total:,}", "contributions", PALETTE[0]),
        (str(sum(1 for n in days.values() if n)), "active days", PALETTE[1]),
        (str(longest_streak(days)), "longest streak", PALETTE[2]),
        (str(peak), "best day", PALETTE[4]),
    ]
    tiles = "".join(
        f'<g transform="translate({468 + i * 173} 44)"><rect width="160" height="92" rx="20" fill="#fff" fill-opacity=".06"/>'
        f'<text x="80" y="47" font-size="36" font-weight="800" fill="{c}">{v}</text>'
        f'<text x="80" y="74" font-size="18.500" fill="#cfc8ea">{k}</text></g>'
        for i, (v, k, c) in enumerate(stats)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 620" width="1200" height="620" role="img" aria-label="{total} contributions in the last year, drawn as 3D blocks">
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#211f36"/><stop offset="1" stop-color="#332c52"/></linearGradient>
<radialGradient id="g1"><stop stop-color="#b9a7f5" stop-opacity=".3"/><stop offset="1" stop-color="#b9a7f5" stop-opacity="0"/></radialGradient>
<radialGradient id="g2"><stop stop-color="#fbbf9b" stop-opacity=".22"/><stop offset="1" stop-color="#fbbf9b" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect width="1200" height="620" rx="28"/></clipPath></defs>
<style>.b{{animation:grow 1s cubic-bezier(.2,1.3,.4,1) backwards}}@keyframes grow{{from{{transform:scaleY(0)}}}}
.w{{animation:wave 6s ease-in-out infinite}}@keyframes wave{{0%,100%{{transform:none}}50%{{transform:translateY(-7px)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<g clip-path="url(#c)" font-family="{FONT}"><rect width="1200" height="620" fill="url(#bg)"/>
<circle cx="220" cy="470" r="320" fill="url(#g1)"/><circle cx="1000" cy="160" r="330" fill="url(#g2)"/>
<text x="48" y="86" font-size="34" font-weight="800" fill="#fff">My year in code</text>
<text x="48" y="118" font-size="20" fill="#cfc8ea">{min(days):%b %Y} to {max(days):%b %Y}</text>
<g text-anchor="middle">{tiles}</g>
<g font-size="19" fill="#b8b0d8" text-anchor="middle">{names}</g>{grid}</g></svg>
"""


if __name__ == "__main__":
    user, out = sys.argv[1:]
    svg = draw(fetch(user))
    with open(out, "w") as f:
        f.write(svg)
