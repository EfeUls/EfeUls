import os, json, urllib.request, io, html
from PIL import Image
from pathlib import Path
out = Path("assets")
out.mkdir(exist_ok=True)
def get(url):
    headers = {"User-Agent": "EfeUls-profile", "Accept-Language": "en-US"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()
def refresh_existing_assets():
    user = json.loads(get("https://api.github.com/users/EfeUls"))
    im = Image.open(io.BytesIO(get(user["avatar_url"]))).convert("L").resize((64,32))
    chars = " .:-=+*#%@"
    rows = []
    for y in range(32):
        row = "".join(chars[im.getpixel((x,y))*9//255] for x in range(64))
        rows.append(f'<text x="18" y="{35+y*9}">{html.escape(row)}</text>')
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="420" height="340"><rect width="420" height="340" rx="10" fill="#0D1020"/><g fill="#A78BFA" font-family="monospace" font-size="9" xml:space="preserve">'+''.join(rows)+'</g><text x="18" y="17" fill="#A78BFA" font-family="monospace" font-size="11">[ IDENTITY SCAN // EFEULS ]</text><rect x="8" y="24" width="404" height="2" fill="#A78BFA" opacity=".4"><animate attributeName="y" values="24;320;24" dur="5s" repeatCount="indefinite"/></rect></svg>'
    (out/"avatar-ascii.svg").write_text(svg, encoding="utf-8")
    items = [("PUBLIC REPOSITORIES",user["public_repos"]),("FOLLOWERS",user["followers"]),("FOLLOWING",user["following"])]
    body = ''.join(f'<text x="{20+i*200}" y="55" font-size="12" fill="#5EEAD4">{label}</text><text x="{20+i*200}" y="100" font-size="32" fill="#eee">{value}</text>' for i,(label,value) in enumerate(items))
    (out/"metrics.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="620" height="125"><rect x="1" y="1" width="618" height="123" rx="8" fill="#0D1020" stroke="#A78BFA"/><g font-family="monospace">'+body+'</g></svg>',encoding="utf-8")

# Use GitHub’s contribution API with the built-in repository token, or
# the signed-out contribution calendar. Keep the last valid SVG if unavailable.
from datetime import date, timedelta, datetime, timezone
from html.parser import HTMLParser
import re

class ContributionCalendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.tooltips = {}
        self.active = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "ContributionCalendar-day" in attrs.get("class", "").split():
            day, label = attrs.get("data-date"), attrs.get("aria-labelledby")
            if day and label:
                self.days[date.fromisoformat(day)] = label
        elif tag == "tool-tip" and attrs.get("id"):
            self.active = attrs["id"]
            self.tooltips[self.active] = ""

    def handle_data(self, data):
        if self.active:
            self.tooltips[self.active] += data

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.active = None

def recent_contributions(page, today):
    calendar = ContributionCalendar()
    calendar.feed(page)
    if not calendar.days:
        raise ValueError("Contribution calendar not found")
    end = max(calendar.days)
    if abs((end - today).days) > 1:
        raise ValueError("Contribution calendar is stale")
    series = []
    for i in range(29, -1, -1):
        day = end - timedelta(days=i)
        label = calendar.tooltips[calendar.days[day]].strip()
        match = re.match(r"^(No|[0-9,]+) contributions? on ", label)
        if not match:
            raise ValueError("Unexpected contribution count")
        value = match.group(1)
        series.append((day, 0 if value == "No" else int(value.replace(",", ""))))
    return series

def activity_svg(series):
    width, height = 720, 260
    left, right, top, bottom = 49, 695, 75, 207
    counts = [value for _, value in series]
    step = max(1, (max(counts) + 3) // 4)
    ceiling = 4 * step
    points = [(left + i * (right-left) / (len(series)-1),
               bottom - value * (bottom-top) / ceiling)
              for i, value in enumerate(counts)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    area = f"{left},{bottom} {line} {right},{bottom}"
    grid = "".join(
        f'<path d="M{left} {bottom-i*(bottom-top)/4:.1f} H{right}" stroke="#28314C" stroke-dasharray="4 5"/>'
        f'<text x="{left-9}" y="{bottom-i*(bottom-top)/4+4:.1f}" text-anchor="end" fill="#94A3B8" font-size="11">{i*step}</text>'
        for i in range(5))
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#E2E8F0"><title>{day.isoformat()}: {value} contributions</title></circle>'
                   for (x,y),(day,value) in zip(points,series) if value)
    labels = "".join(
        f'<text x="{points[i][0]:.1f}" y="228" text-anchor="{anchor}" font-size="12" fill="#94A3B8">{series[i][0].strftime("%b %d")}</text>'
        for i,anchor in [(0,"start"),(7,"middle"),(14,"middle"),(21,"middle"),(29,"end")])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="GitHub contribution activity, last 30 days">
<title>Contribution activity - last 30 days</title>
<rect x="1" y="1" width="718" height="258" rx="12" fill="#0D1020" stroke="#A78BFA"/>
<defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stop-color="#5EEAD4" stop-opacity=".35"/><stop offset="100%" stop-color="#5EEAD4" stop-opacity=".03"/></linearGradient></defs>
<g font-family="monospace">
<text x="25" y="32" fill="#A78BFA" font-size="18" font-weight="bold">CONTRIBUTION ACTIVITY</text>
<text x="25" y="52" fill="#94A3B8" font-size="12">LAST 30 DAYS // PUBLIC GITHUB PROFILE</text>
<text x="695" y="33" text-anchor="end" fill="#5EEAD4" font-size="16" font-weight="bold">{sum(counts)} TOTAL</text>
{grid}
<polygon points="{area}" fill="url(#area)"/>
<polyline points="{line}" fill="none" stroke="#5EEAD4" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
{dots}
{labels}
<text x="695" y="247" text-anchor="end" fill="#94A3B8" font-size="10">Updated {series[-1][0].isoformat()}</text>
</g>
</svg>'''


def graphql_contributions(today):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise ValueError("GitHub Actions token not available")
    query = """
    query($from: DateTime!, $to: DateTime!) {
      user(login: "EfeUls") {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            weeks { contributionDays { date contributionCount } }
          }
        }
      }
    }
    """
    start = today - timedelta(days=29)
    data = json.dumps({"query": query, "variables": {
        "from": f"{start.isoformat()}T00:00:00Z",
        "to": datetime.now(timezone.utc).isoformat()
    }}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=data,
        headers={"Authorization": "Bearer " + token,
                 "User-Agent": "EfeUls-profile",
                 "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise ValueError("GraphQL contribution query failed")
    weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = {date.fromisoformat(d["date"]): d["contributionCount"]
            for week in weeks for d in week["contributionDays"]}
    series = [(start + timedelta(days=i), days[start + timedelta(days=i)]) for i in range(30)]
    if any(type(value) is not int or value < 0 for _, value in series):
        raise ValueError("Invalid contribution count")
    return series

def refresh_activity():
    try:
        today = datetime.now(timezone.utc).date()
        try:
            series = graphql_contributions(today)
            print("Contribution source: GitHub GraphQL API")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"GraphQL unavailable ({type(exc).__name__}); checking public calendar")
            page = get("https://github.com/users/EfeUls/contributions").decode("utf-8")
            series = recent_contributions(page, today)
        (out / "aurora" / "activity.svg").write_text(activity_svg(series), encoding="utf-8")
        print(f"Activity refreshed: {sum(value for _, value in series)} contributions")
    except (OSError, ValueError, KeyError) as exc:
        print(f"::warning::Activity refresh skipped; last valid image kept ({type(exc).__name__}: {exc})")

refresh_activity()
try:
    refresh_existing_assets()
except (OSError, ValueError, KeyError) as exc:
    print(f"::warning::Existing assets refresh skipped ({type(exc).__name__})")
