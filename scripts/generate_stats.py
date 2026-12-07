"""Generates assets/languages.svg (donut chart with % inside) and assets/overview.svg
from real GitHub data. Runs automatically in GitHub Actions (.github/workflows/stats.yml)."""
import json, math, os, sys, urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "abdullah6163")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")

COLORS = {
    "Python": "#3776AB", "Jupyter Notebook": "#F37626", "Java": "#ED8B00",
    "C++": "#00599C", "C": "#6B7A8F", "HTML": "#E34C26", "CSS": "#7C5CFF",
    "JavaScript": "#F1E05A", "TypeScript": "#3178C6", "Dart": "#00B4AB",
    "Kotlin": "#A97BFF", "Shell": "#89E051", "PHP": "#4F5D95",
}
FALLBACK = ["#19C6B4", "#256D85", "#35D6C5", "#F59E0B", "#EC4899", "#10B981"]
FONT = "font-family=\"'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif\""
DEFS = ('<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#071A2B"/><stop offset="1" stop-color="#0B2740"/></linearGradient></defs>')


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-readme-stats")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect():
    user = api(f"/users/{USER}")
    repos, page = [], 1
    while True:
        chunk = api(f"/users/{USER}/repos?per_page=100&page={page}&type=owner")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"]]
    langs = {}
    for r in own:
        for lang, n in api(f"/repos/{USER}/{r['name']}/languages").items():
            langs[lang] = langs.get(lang, 0) + n
    return {
        "repos": user["public_repos"],
        "followers": user["followers"],
        "stars": sum(r["stargazers_count"] for r in own),
        "forks": sum(r["forks_count"] for r in own),
        "since": user["created_at"][:4],
        "langs": langs,
    }


def pt(cx, cy, r, a):
    return cx + r * math.cos(a), cy + r * math.sin(a)


def languages_svg(langs):
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda x: -x[1])[:6]
    shown = sum(v for _, v in top)
    rows = [(n, v / total * 100) for n, v in top]
    if total - shown > 0:                      # group the rest
        rows.append(("Other", (total - shown) / total * 100))
    W, H = 500, 304
    cx, cy, R, r = 135, 172, 100, 42
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {FONT}>',
         DEFS,
         '<style>@keyframes fade{from{opacity:0;transform:scale(.92)}to{opacity:1;transform:none}}'
         '@keyframes slide{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:none}}'
         '.sl{transform-origin:135px 172px;animation:fade .7s ease-out both}'
         '.lg{animation:slide .6s ease-out both}</style>',
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="url(#bg)" stroke="#123B5D"/>',
         '<text x="30" y="38" fill="#35D6C5" font-size="19" font-weight="700">Most Used Languages</text>']
    if not rows:
        s.append('<text x="30" y="110" fill="#8FA9BA" font-size="15">No language data yet</text></svg>')
        return "\n".join(s)

    def color(i, n):
        return "#475569" if n == "Other" else COLORS.get(n, FALLBACK[i % len(FALLBACK)])

    a0 = -math.pi / 2
    for i, (n, p) in enumerate(rows):
        c = color(i, n)
        sweep = 2 * math.pi * p / 100
        delay = f'style="animation-delay:{0.12*i:.2f}s"'
        if p >= 99.9:
            s.append(f'<g class="sl" {delay}><circle cx="{cx}" cy="{cy}" r="{(R+r)/2}" fill="none" '
                     f'stroke="{c}" stroke-width="{R-r}"/></g>')
        else:
            a1 = a0 + sweep
            x0, y0 = pt(cx, cy, R, a0); x1, y1 = pt(cx, cy, R, a1)
            x2, y2 = pt(cx, cy, r, a1); x3, y3 = pt(cx, cy, r, a0)
            large = 1 if sweep > math.pi else 0
            d = (f'M{x0:.2f},{y0:.2f} A{R},{R} 0 {large} 1 {x1:.2f},{y1:.2f} '
                 f'L{x2:.2f},{y2:.2f} A{r},{r} 0 {large} 0 {x3:.2f},{y3:.2f} Z')
            s.append(f'<path class="sl" {delay} d="{d}" fill="{c}" stroke="#071A2B" stroke-width="2.5"/>')
        if p >= 6:                              # percentage INSIDE the slice
            am = a0 + sweep / 2
            lx, ly = pt(cx, cy, (R + r) / 2, am) if p < 99.9 else (cx, cy - (R + r) / 2)
            s.append(f'<text x="{lx:.1f}" y="{ly+4.5:.1f}" fill="#FFFFFF" font-size="13" font-weight="700" '
                     f'text-anchor="middle" class="sl" {delay}>{p:.0f}%</text>')
        a0 += sweep
    s.append(f'<text x="{cx}" y="{cy-2}" fill="#D6E4F0" font-size="13" text-anchor="middle">Top</text>'
             f'<text x="{cx}" y="{cy+15}" fill="#35D6C5" font-size="15" font-weight="700" text-anchor="middle">Languages</text>')
    for i, (n, p) in enumerate(rows):
        y = 84 + i * 31
        s.append(f'<g class="lg" style="animation-delay:{0.1*i+0.3:.1f}s">'
                 f'<rect x="262" y="{y-11}" width="13" height="13" rx="4" fill="{color(i, n)}"/>'
                 f'<text x="284" y="{y}" fill="#D6E4F0" font-size="14.5">{n}</text>'
                 f'<text x="470" y="{y}" fill="#8FA9BA" font-size="14.5" text-anchor="end">{p:.1f}%</text></g>')
    s.append('</svg>')
    return "\n".join(s)


def overview_svg(d):
    tiles = [("📦", "Repositories", d["repos"]), ("⭐", "Stars earned", d["stars"]),
             ("👥", "Followers", d["followers"]), ("🍴", "Forks", d["forks"])]
    W, H = 500, 304
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {FONT}>',
         DEFS,
         '<style>@keyframes pop{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}'
         '.t{animation:pop .7s ease-out both}</style>',
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="url(#bg)" stroke="#123B5D"/>',
         '<text x="30" y="38" fill="#35D6C5" font-size="19" font-weight="700">GitHub Overview</text>',
         f'<text x="470" y="38" fill="#6B8499" font-size="13" text-anchor="end">on GitHub since {d["since"]}</text>']
    for i, (ic, label, val) in enumerate(tiles):
        x = 30 + (i % 2) * 230
        y = 62 + (i // 2) * 114
        s.append(f'<g class="t" style="animation-delay:{0.12*i:.2f}s">'
                 f'<rect x="{x}" y="{y}" width="210" height="102" rx="14" fill="#0E2A44" stroke="#17476B"/>'
                 f'<text x="{x+20}" y="{y+40}" font-size="26">{ic}</text>'
                 f'<text x="{x+20}" y="{y+76}" fill="#FFFFFF" font-size="30" font-weight="700">{val}</text>'
                 f'<text x="{x+20}" y="{y+94}" fill="#8FA9BA" font-size="12.5">{label}</text></g>')
    s.append('</svg>')
    return "\n".join(s)


def main():
    if "--demo" in sys.argv:
        d = {"repos": 8, "stars": 5, "followers": 4, "forks": 1, "since": "2023",
             "langs": {"Python": 62000, "Jupyter Notebook": 30000, "Kotlin": 14000, "HTML": 9000, "CSS": 4000, "Java": 2500, "C++": 1500, "Shell": 800}}
        out = "/tmp/demo_assets"
    else:
        d = collect()
        out = OUT
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "languages.svg"), "w", encoding="utf-8") as f:
        f.write(languages_svg(d["langs"]))
    with open(os.path.join(out, "overview.svg"), "w", encoding="utf-8") as f:
        f.write(overview_svg(d))
    print("generated", datetime.now(timezone.utc).isoformat(), "->", out)


if __name__ == "__main__":
    main()
