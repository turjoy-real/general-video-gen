"""Find openly licensed music, sound effects and photos on Openverse, download them, and keep the credits.

  vgen stock audio "upbeat acoustic" --license cc0,by -n 5
  vgen stock image "mountain road sunrise" --license cc0 -n 8

Files go to stock/<kind>/ and every download adds a line to stock/CREDITS.md. CC BY needs that credit
in your video's description; CC0 doesn't, but it's good manners. Openverse: https://openverse.org
(no key needed; anonymous use is rate limited).
"""
import json
import os
import re
import urllib.parse
import urllib.request

API = "https://api.openverse.org/v1"
UA = "general-video-gen (https://github.com/turjoy-real/general-video-gen)"


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def search(kind, query, license="cc0,by", n=5):
    q = {"q": query, "license": license, "page_size": n}
    if kind == "audio":
        q["extension"] = "mp3,wav,ogg,flac"
    return json.loads(_get(f"{API}/{'images' if kind == 'image' else kind}/?{urllib.parse.urlencode(q)}"))["results"]


def fetch(kind, query, license="cc0,by", n=5, out="stock"):
    d = os.path.join(out, kind)
    os.makedirs(d, exist_ok=True)
    credits = os.path.join(out, "CREDITS.md")
    got = []
    for r in search(kind, query, license, n):
        ext = os.path.splitext(urllib.parse.urlparse(r["url"]).path)[1] or (".mp3" if kind == "audio" else ".jpg")
        name = re.sub(r"[^a-z0-9]+", "-", (r.get("title") or r["id"]).lower()).strip("-")[:50]
        # titles repeat ("Sunset"), so the Openverse id keeps each file, and its credit, apart
        name = f"{name}-{re.sub(r'[^a-z0-9]', '', str(r['id']).lower())[:8]}".strip("-") + ext
        f = os.path.join(d, name)
        try:
            data = _get(r["url"])
        except Exception as e:
            print("  skip", r.get("title"), e)
            continue
        with open(f, "wb") as h:
            h.write(data)
        code = r["license"].upper()
        lic = f"{code if code in ('CC0', 'PDM') else 'CC ' + code} {r.get('license_version') or ''}".strip()
        line = f"- `{kind}/{name}`: \"{r.get('title')}\" by {r.get('creator') or 'unknown'}, {lic}, {r.get('foreign_landing_url')}"
        known = open(credits).read().splitlines() if os.path.exists(credits) else []
        if line not in known:
            with open(credits, "a") as h:
                h.write(line + "\n")
        dur = f", {r['duration'] / 1000:.0f} s" if r.get("duration") else ""
        print(f"  {f}  ({lic}{dur})")
        got.append(f)
    if not got:
        print("  nothing found; try fewer or broader words")
    return got
