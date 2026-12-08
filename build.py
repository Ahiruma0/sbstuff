"""Fetch the SkyBlock Patch Notes feed and write public/index.html."""
import html
import itertools
import os
import pathlib
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = os.environ.get("FEED_URL", "https://hypixel.net/forums/skyblock-patch-notes.158/index.rss")

req = urllib.request.Request(FEED, headers={"User-Agent": "skyblock-patch-tracker/1.0"})
with urllib.request.urlopen(req, timeout=30) as res:
    root = ET.fromstring(res.read())

posts = []
for item in root.iter("item"):
    link = item.findtext("link", "")
    if link.startswith("https://"):
        posts.append((parsedate_to_datetime(item.findtext("pubDate")), item.findtext("title", "Untitled"), link))
if not posts:
    raise SystemExit("Feed has no posts; keeping the old page.")
posts.sort(reverse=True)

# posts are already newest first, so each month is one unbroken group
sections = "\n".join(
    f"<h2>{month}</h2>\n<ul>\n" + "\n".join(
        f'<li data-t="{int(d.timestamp())}"><a href="{html.escape(u)}">{html.escape(t)}</a>'
        f'<time>{d:%d %b %Y}</time></li>'
        for d, t, u in group
    ) + "\n</ul>"
    for month, group in itertools.groupby(posts, lambda post: f"{post[0]:%B %Y}")
)

page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SkyBlock Patch Tracker</title>
<style>
@font-face{font-family:Monocraft;src:url("https://cdn.jsdelivr.net/gh/IdreesInc/Monocraft@main/dist/Monocraft-ttf/Monocraft.ttf") format("truetype");font-display:swap}
:root{color-scheme:light dark}
body{font:16px/1.5 Monocraft,monospace;max-width:640px;margin:auto;padding:24px 16px}
h2{font-size:20px;margin:32px 0 0;border-bottom:3px solid #8888}
ul{list-style:none;padding:0;margin:0}
li{padding:12px 0;border-bottom:1px solid #8884}
time{display:block;opacity:.6;font-size:14px}
.status{margin-left:8px;font-size:13px;opacity:.6}
.new a::after{content:"NEW";margin-left:8px;font-size:12px;color:#e69500}
</style></head><body>
<h1>SkyBlock Patch Tracker</h1>
<p>Unofficial. Source: Hypixel forums.</p>
__SECTIONS__
<script>
// Mark posts published since your last visit.
try {
  const last = Number(localStorage.getItem("last")) || 0;
  const items = [...document.querySelectorAll("li")];
  if (last) items.forEach(li => li.classList.toggle("new", Number(li.dataset.t) > last));
  localStorage.setItem("last", Math.max(...items.map(li => Number(li.dataset.t))));
} catch (e) {}

// "opened" means the link was clicked on this site, in this browser.
let opened = [];
try { opened = JSON.parse(localStorage.getItem("opened")) || []; } catch (e) {}
document.querySelectorAll("li a").forEach(a => {
  const label = document.createElement("span");
  label.className = "status";
  label.textContent = opened.includes(a.href) ? "opened" : "not opened";
  a.after(label);
  const mark = e => {
    if (e.button > 1) return;  // right click does not open the post
    label.textContent = "opened";
    if (!opened.includes(a.href)) opened.push(a.href);
    try { localStorage.setItem("opened", JSON.stringify(opened)); } catch (e) {}
  };
  a.addEventListener("click", mark);
  a.addEventListener("auxclick", mark);
});
</script>
</body></html>
"""

out = pathlib.Path("public")
out.mkdir(exist_ok=True)
(out / "index.html").write_text(page.replace("__SECTIONS__", sections), encoding="utf-8")
print(f"Wrote {len(posts)} posts.")
