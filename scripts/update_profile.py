import os, json, urllib.request, io, html
from PIL import Image
from pathlib import Path
out = Path("assets")
out.mkdir(exist_ok=True)
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent":"EfeUls-profile"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()
user = json.loads(get("https://api.github.com/users/EfeUls"))
im = Image.open(io.BytesIO(get(user["avatar_url"]))).convert("L").resize((64,32))
chars = " .:-=+*#%@"
rows = []
for y in range(32):
    row = "".join(chars[im.getpixel((x,y))*9//255] for x in range(64))
    rows.append(f'<text x="18" y="{35+y*9}">{html.escape(row)}</text>')
svg = '<svg xmlns="http://www.w3.org/2000/svg" width="420" height="340"><rect width="420" height="340" rx="10" fill="#08080b"/><g fill="#ff1744" font-family="monospace" font-size="9" xml:space="preserve">'+''.join(rows)+'</g><text x="18" y="17" fill="#ff1744" font-family="monospace" font-size="11">[ IDENTITY SCAN // EFEULS ]</text><rect x="8" y="24" width="404" height="2" fill="#ff1744" opacity=".4"><animate attributeName="y" values="24;320;24" dur="5s" repeatCount="indefinite"/></rect></svg>'
(out/"avatar-ascii.svg").write_text(svg, encoding="utf-8")
items = [("PUBLIC REPOSITORIES",user["public_repos"]),("FOLLOWERS",user["followers"]),("FOLLOWING",user["following"])]
body = ''.join(f'<text x="{20+i*200}" y="55" font-size="12" fill="#ff5577">{label}</text><text x="{20+i*200}" y="100" font-size="32" fill="#eee">{value}</text>' for i,(label,value) in enumerate(items))
(out/"metrics.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="620" height="125"><rect x="1" y="1" width="618" height="123" rx="8" fill="#08080b" stroke="#ff1744"/><g font-family="monospace">'+body+'</g></svg>',encoding="utf-8")
