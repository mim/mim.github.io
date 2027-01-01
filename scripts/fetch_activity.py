#!/usr/bin/env python3
"""Fetch activity from all configured sources into _data/activity.json.

Sources with missing secrets are skipped (exit 0). Existing items are
always preserved and merged by (source, id) -- Milo-populated items
(Snipd episodes, reviewing venues) are never clobbered.
Rotated tokens (Strava refresh, Instagram long-lived) are written to
.rotated_secrets.json for the workflow to persist back to Actions
secrets when a PAT is available.
"""
import json, math, os, re, sys, urllib.request, urllib.parse, urllib.error
from datetime import date, datetime, timezone
from html import unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "_data", "activity.json")
TODAY = date.today().isoformat()
rotated = {}
EXISTING = {}  # (source,id) -> item, for caching (e.g. Strava photos)

def http(url, headers=None, data=None):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (activity-fetcher)", **(headers or {})}, data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def http_json(url, headers=None, data=None):
    return json.loads(http(url, headers, data))

def item(source, id_, title, url=None, date_=None, detail=None, **kw):
    d = {"source": source, "id": str(id_), "title": title, "url": url,
         "date": date_, "detail": detail}
    d.update(kw)
    return {k: v for k, v in d.items() if v is not None}

# ---------- no-secret sources ----------
def goodreads():
    out = []
    for shelf, sort in [("currently-reading", "date_added"), ("read", "date_read")]:
        wid = f"fetch{int(datetime.now(timezone.utc).timestamp())}{shelf[:4]}"
        url = ("https://www.goodreads.com/review/custom_widget/2323798"
               f"?shelf={shelf}&num_books=100&sort={sort}&order=d&widget_id={wid}")
        html = http(url).decode("utf-8", "replace")
        html = html.replace('\\"', '"').replace("\\/", "/").replace("\\n", "\n").replace("\\'", "'")
        blocks = re.split(r"gr_custom_each_container", html)[1:]
        for rank, b in enumerate(blocks, 1):
            m = re.search(r'review/show/(\d+)', b)
            t = re.search(r'gr_custom_title[^>]*>\s*<a[^>]*>(.*?)</a>', b, re.S)
            a = re.search(r'gr_custom_author[^>]*>.*?by\s*(.*?)</div>', b, re.S)
            c = re.search(r'<img[^>]+src=\\?"(https://i\.gr-assets\.com/[^"\\]+)', b)
            stars = b.count("gr_flat_red_star_active") or None
            if not (m and t):
                continue
            # Dates: widget payload has none. Read books keep their
            # backfilled real date (CSV). Currently-reading books get a
            # simulated date spread over the last ~4 weeks by rank
            # (flagged date_simulated, hidden in template) so they
            # interleave near the top instead of sinking to the end;
            # assigned once and preserved. When a book moves to read,
            # the simulated date is replaced by the move date.
            from datetime import timedelta
            old = EXISTING.get(("goodreads", m.group(1)), {})
            d, sim = None, None
            if shelf == "currently-reading":
                if old.get("date") and old.get("date_simulated"):
                    d, sim = old["date"], True
                else:
                    d = (date.today() - timedelta(days=min(2 * rank, 28))).isoformat()
                    sim = True
            elif old.get("shelf") == "currently-reading" and old.get("date_simulated"):
                d = TODAY  # just finished (approx; CSV backfill can correct)
            elif old.get("date") and not old.get("date_simulated"):
                d = old["date"]
            out.append(item("goodreads", m.group(1), unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip(),
                            f"https://www.goodreads.com/review/show/{m.group(1)}", d,
                            detail=unescape(re.sub(r"<[^>]+>", "", a.group(1))).strip() if a else None,
                            type="book", shelf=shelf, rank=rank, date_simulated=sim,
                            cover=c.group(1) if c else None, rating=stars))
    return out

# ---------- secret sources (skipped when absent) ----------
def og_image(url):
    """Article page -> og:image / twitter:image URL, or None.

    One polite GET: 10s timeout, first 512KB only, HTML only.
    Any failure (paywall, bot wall, timeout) just means no cover.
    """
    if not url or not url.startswith(("http://", "https://")):
        return None
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; mr-pc.org activity feed)",
            "Accept": "text/html"})
        with urllib.request.urlopen(req, timeout=10) as r:
            if "html" not in (r.headers.get("Content-Type") or "html"):
                return None
            html = r.read(512 * 1024).decode("utf-8", "replace")
            final = r.geturl()
    except Exception as e:
        print(f"og:image {url}: {e}", file=sys.stderr)
        return None
    for pat in (r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image(?::secure_url)?["\']',
                r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']twitter:image["\']'):
        m = re.search(pat, html, re.I)
        if m:
            img = urllib.parse.urljoin(final, unescape(m.group(1)).strip())
            if img.startswith(("http://", "https://")):
                return img
    return None

def instapaper():
    tok = os.environ.get("INSTAPAPER_TOKEN")
    if not tok:
        return None
    # Archived only (Michael, 2026-12-31): articles he has read, not
    # the unread home list. Date/datetime are when he saved it --
    # Instapaper gives no archived-at timestamp.
    data = http_json("https://www.instapaper.com/api/2/bookmarks?section=archive&limit=500",
                     {"Authorization": f"Bearer {tok}"})
    rows = data if isinstance(data, list) else data.get("bookmarks", data.get("data", []))
    out, todo = [], []
    for b in rows:
        ts = b.get("time") or b.get("created_at") or b.get("timestamp")
        d = dt = None
        if isinstance(ts, (int, float)):
            when = datetime.fromtimestamp(ts, timezone.utc)
            d, dt = when.date().isoformat(), when.isoformat()
        elif isinstance(ts, str):
            d = ts[:10]
            dt = ts if "T" in ts else None
        bid = str(b.get("bookmark_id") or b.get("id") or b.get("url"))
        old = EXISTING.get(("instapaper", bid), {})
        # Cover cached in activity.json; cover_checked stops daily
        # refetching pages that have no og:image (or block us).
        cover = old.get("cover")
        checked = old.get("cover_checked")
        it = item("instapaper", bid, b.get("title") or b.get("url"),
                  b.get("url"), d, type="article",
                  detail="Read" + (f" · {dom}" if (dom := urllib.parse.urlsplit(b.get("url") or "").netloc) else ""),
                  cover=cover, cover_checked=checked, datetime=dt)
        out.append(it)
        if not cover and not checked and b.get("url"):
            todo.append(it)
    # Max 40 new page fetches per run, 8 at a time; rest next run.
    from concurrent.futures import ThreadPoolExecutor
    todo = todo[:40]
    if todo:
        with ThreadPoolExecutor(max_workers=8) as ex:
            for it, img in zip(todo, ex.map(lambda i: og_image(i["url"]), todo)):
                it["cover_checked"] = TODAY
                if img:
                    it["cover"] = img
    return out

def lastfm():
    key = os.environ.get("LASTFM_API_KEY")
    if not key:
        return None
    data = http_json("https://ws.audioscrobbler.com/2.0/?method=user.getrecenttracks"
                     f"&user=mimasterix&api_key={key}&format=json&limit=50")
    out = []
    for t in data.get("recenttracks", {}).get("track", []):
        uts = t.get("date", {}).get("uts")
        if not uts:  # now playing
            continue
        artist = t.get("artist", {}).get("#text", "")
        out.append(item("lastfm", f"{uts}-{t.get('name','')}",
                        f"{artist} – {t.get('name','')}", t.get("url"),
                        datetime.fromtimestamp(int(uts), timezone.utc).date().isoformat(),
                        detail=t.get("album", {}).get("#text") or None, type="song",
                        datetime=datetime.fromtimestamp(int(uts), timezone.utc).isoformat()))
    return out

def decode_polyline(encoded):
    """Google encoded polyline -> [(lat,lng),...]"""
    pts, i, lat, lng = [], 0, 0, 0
    while i < len(encoded):
        for which in (0, 1):
            shift = result = 0
            while True:
                b = ord(encoded[i]) - 63; i += 1
                result |= (b & 0x1f) << shift; shift += 5
                if b < 0x20: break
            delta = ~(result >> 1) if result & 1 else result >> 1
            if which == 0: lat += delta
            else: lng += delta
        pts.append((lat / 1e5, lng / 1e5))
    return pts

def route_points(encoded, w=100, h=75, pad=6):
    """Polyline -> SVG polyline points string in a w x h viewBox, or None."""
    if not encoded:
        return None
    try:
        pts = decode_polyline(encoded)
    except Exception:
        return None
    if len(pts) < 2:
        return None
    # Thin very long routes; summary polylines are already coarse.
    if len(pts) > 200:
        step = len(pts) / 200
        pts = [pts[int(i * step)] for i in range(200)] + [pts[-1]]
    mean_lat = sum(p[0] for p in pts) / len(pts)
    kx = math.cos(math.radians(mean_lat))
    xy = [(lng * kx, -lat) for lat, lng in pts]
    xs, ys = [p[0] for p in xy], [p[1] for p in xy]
    span_x, span_y = max(xs) - min(xs), max(ys) - min(ys)
    scale = min((w - 2 * pad) / span_x if span_x else 1e9,
                (h - 2 * pad) / span_y if span_y else 1e9)
    ox = (w - span_x * scale) / 2 - min(xs) * scale
    oy = (h - span_y * scale) / 2 - min(ys) * scale
    return " ".join(f"{x*scale+ox:.1f},{y*scale+oy:.1f}" for x, y in xy)

def map_data(encoded, w=400, h=300):
    """Polyline -> OSM tile map spec for an SVG in a w x h viewBox.

    Returns {"z": zoom, "tiles": [[tile_x, tile_y, offset_x, offset_y], ...],
    "route": "x,y x,y ..."} with offsets/route in viewBox pixels, or None.
    Tiles are hotlinked from tile.openstreetmap.org by the browser (low
    volume, lazy-loaded, attribution in the template) -- no image
    processing and no API key. Zoom is the highest that fits the route
    bbox with margin; viewport is centred on the route.
    """
    if not encoded:
        return None
    try:
        pts = decode_polyline(encoded)
    except Exception:
        return None
    if len(pts) < 2:
        return None
    if len(pts) > 150:
        step = len(pts) / 150
        pts = [pts[int(i * step)] for i in range(150)] + [pts[-1]]
    def merc(lat, lng, z):
        n = 256 * 2 ** z
        x = (lng + 180) / 360 * n
        s = math.sin(math.radians(max(-85.05, min(85.05, lat))))
        y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n
        return x, y
    for z in range(17, 2, -1):
        xy = [merc(lat, lng, z) for lat, lng in pts]
        xs, ys = [p[0] for p in xy], [p[1] for p in xy]
        if max(xs) - min(xs) <= w - 40 and max(ys) - min(ys) <= h - 40:
            break
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    ox, oy = cx - w / 2, cy - h / 2  # viewport origin in world pixels
    tiles = []
    for tx in range(int(ox // 256), int((ox + w) // 256) + 1):
        for ty in range(int(oy // 256), int((oy + h) // 256) + 1):
            if 0 <= tx < 2 ** z and 0 <= ty < 2 ** z:
                tiles.append([tx, ty, round(tx * 256 - ox), round(ty * 256 - oy)])
    route = " ".join(f"{x - ox:.0f},{y - oy:.0f}" for x, y in xy)
    return {"z": z, "tiles": tiles, "route": route}

def strava():
    cid, sec, ref = (os.environ.get(k) for k in
                     ("STRAVA_CLIENT_ID", "STRAVA_CLIENT_SECRET", "STRAVA_REFRESH_TOKEN"))
    if not (cid and sec and ref):
        return None
    tok = http_json("https://www.strava.com/oauth/token", data=urllib.parse.urlencode(
        {"client_id": cid, "client_secret": sec, "refresh_token": ref,
         "grant_type": "refresh_token"}).encode())
    if tok.get("refresh_token") and tok["refresh_token"] != ref:
        rotated["STRAVA_REFRESH_TOKEN"] = tok["refresh_token"]
    auth = {"Authorization": f"Bearer {tok['access_token']}"}
    # activity:read scope: public activities only.
    acts = http_json("https://www.strava.com/api/v3/athlete/activities?per_page=30", auth)
    out, photo_budget = [], 30  # rate limits: 100/15min, 1000/day
    for a in acts:
        km = a.get("distance", 0) / 1000
        poly = (a.get("map") or {}).get("summary_polyline")
        route = route_points(poly)
        rmap = map_data(poly)
        # Primary photo, cached in activity.json: only fetch when the
        # activity has photos and we don't already have one stored.
        photo = EXISTING.get(("strava", str(a["id"])), {}).get("cover")
        if not photo and a.get("total_photo_count") and photo_budget > 0:
            photo_budget -= 1
            try:
                photos = http_json(
                    f"https://www.strava.com/api/v3/activities/{a['id']}/photos?size=600",
                    auth)
                if photos:
                    urls = photos[0].get("urls") or {}
                    photo = urls.get("600") or next(iter(urls.values()), None)
            except urllib.error.HTTPError as e:
                print(f"strava photo {a['id']}: HTTP {e.code}", file=sys.stderr)
                if e.code == 429:  # rate limited: stop asking this run
                    photo_budget = 0
            except Exception as e:
                print(f"strava photo {a['id']}: {e}", file=sys.stderr)
        out.append(item("strava", a["id"], a.get("name", "Activity"),
                        f"https://www.strava.com/activities/{a['id']}",
                        (a.get("start_date_local") or "")[:10] or None,
                        detail=f"{a.get('type','')} · {km:.1f} km" if km else a.get("type"),
                        type="activity", route=route, map=rmap, cover=photo,
                        datetime=a.get("start_date")))
    return out

def instagram():
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN")
    if not tok:
        return None
    # Refresh long-lived token (valid >24h old, <60d); persist rotated value.
    try:
        r = http_json("https://graph.instagram.com/refresh_access_token"
                      f"?grant_type=ig_refresh_token&access_token={tok}")
        if r.get("access_token") and r["access_token"] != tok:
            rotated["INSTAGRAM_ACCESS_TOKEN"] = r["access_token"]
            tok = r["access_token"]
    except Exception as e:
        print(f"instagram token refresh skipped: {e}", file=sys.stderr)
    fields = "id,caption,media_type,media_url,permalink,timestamp,children{media_url,media_type}"
    data = http_json(f"https://graph.instagram.com/me/media?fields={fields}&limit=25"
                     f"&access_token={tok}")
    out = []
    for m in data.get("data", []):
        permalink = m.get("permalink", "")
        short = permalink.rstrip("/").split("/")[-1] or m["id"]
        urls = [c["media_url"] for c in m.get("children", {}).get("data", [])
                if c.get("media_type") != "VIDEO" and c.get("media_url")]
        if not urls and m.get("media_url"):
            urls = [m["media_url"]]
        images = []
        for n, u in enumerate(urls, 1):
            rel = f"/assets/instagram/{short}-{n}.jpg"
            path = os.path.join(ROOT, rel.lstrip("/"))
            if not os.path.exists(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as f:
                    f.write(http(u))
            images.append(rel)
        caption = (m.get("caption") or "").strip()
        out.append(item("instagram", short, caption.split("\n")[0] or "Instagram post",
                        permalink, (m.get("timestamp") or "")[:10] or None,
                        type="carousel", caption=caption, images=images,
                        datetime=m.get("timestamp")))
    return out

def duolingo():
    """Weekly Duolingo card from the public (unofficial) profile endpoint.

    No auth. One card per ISO week (id week-<Monday>), updated daily:
    detail shows XP gained that week vs the week's baseline snapshot
    (latest snapshot before the week, or the first snapshot seen that
    week). Baseline snapshot is stored on the card and preserved across
    daily updates. Failures raise -> main() keeps existing items.
    """
    from datetime import timedelta
    data = http_json("https://www.duolingo.com/2017-06-30/users"
                     "?username=MichaelMan91434")
    users = data.get("users") or []
    if not users:
        raise ValueError("duolingo: no user in response")
    u = users[0]
    courses = {c.get("title"): c.get("xp", 0) for c in u.get("courses", [])
               if c.get("title")}
    snap = {"total_xp": u.get("totalXp", 0), "courses": courses,
            "streak": u.get("streak"), "current_course": u.get("currentCourseId")}
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    week_id = f"week-{monday.isoformat()}"
    cur = EXISTING.get(("duolingo", week_id), {})
    baseline = cur.get("baseline_snapshot")
    if not baseline:
        prev = None
        for (src, _id), old in EXISTING.items():
            if src == "duolingo" and old.get("snapshot") and (old.get("date") or "") < monday.isoformat():
                if prev is None or old["date"] > prev["date"]:
                    prev = old
        baseline = prev["snapshot"] if prev else snap
    pic = u.get("picture") or ""
    cover = ("https:" + pic + "/large") if pic.startswith("//") else None
    url = "https://www.duolingo.com/profile/MichaelMan91434"
    streak = u.get("streak")
    total_delta = snap["total_xp"] - baseline.get("total_xp", 0)
    deltas = {t: xp - baseline.get("courses", {}).get(t, 0)
              for t, xp in courses.items()}
    deltas = {t: d for t, d in deltas.items() if d > 0}
    if total_delta > 0 and deltas and sum(deltas.values()) >= total_delta:
        title = max(deltas, key=deltas.get)
    elif total_delta > 0 and snap["current_course"] and "CHESS" in str(snap["current_course"]):
        title = "Chess"
    elif deltas:
        title = max(deltas, key=deltas.get)
    else:
        title = "Duolingo"
    if total_delta > 0:
        parts = [f"+{total_delta:,} XP this week"]
    else:
        parts = [f"{snap['total_xp']:,} XP"]
    if streak:
        parts.append(f"{streak:,}-day streak")
    if deltas:
        parts.append(", ".join(f"{t} +{d:,}" for t, d in
                               sorted(deltas.items(), key=lambda kv: -kv[1])))
    return [item("duolingo", week_id, title, url, TODAY,
                 detail=" · ".join(parts), cover=cover, snapshot=snap,
                 baseline_snapshot=baseline, week_start=monday.isoformat())]

SOURCES = [("goodreads", goodreads),
           ("instapaper", instapaper), ("lastfm", lastfm),
           ("strava", strava), ("instagram", instagram),
           ("duolingo", duolingo)]

def key_of(i):
    return (i.get("source"), str(i.get("id") or i.get("review_id") or i.get("url") or i.get("title")))

def main():
    existing = []
    if os.path.exists(DATA):
        existing = json.load(open(DATA)).get("items", [])
    merged = {}
    for i in existing:  # preserve everything, incl. Milo-populated
        if i.get("source") == "zotero":  # dropped 2026-12-30 (stale, newest 2020)
            continue
        i.setdefault("id", str(i.get("review_id") or i.get("url") or i.get("title")))
        merged[key_of(i)] = i
        EXISTING[key_of(i)] = i  # cache lookups (Strava photos, article covers)
    for name, fn in SOURCES:
        try:
            got = fn()
        except Exception as e:
            print(f"{name}: FAILED {e} (keeping existing items)", file=sys.stderr)
            continue
        if got is None:
            print(f"{name}: skipped (no secret)")
            continue
        if name == "instapaper":
            # Archived-only feed: drop previously-fetched home-list
            # articles that are not in the archive, so unread saves
            # never linger as if read. Only on a successful fetch;
            # a failed fetch keeps existing items (above).
            keep = {key_of(i) for i in got}
            stale = [k for k in merged if k[0] == "instapaper" and k not in keep]
            for k in stale:
                del merged[k]
            if stale:
                print(f"instapaper: purged {len(stale)} non-archived items")
        for i in got:
            old = merged.get(key_of(i), {})
            i.setdefault("first_seen", old.get("first_seen", TODAY))
            if not i.get("date") and old.get("date") and not (
                    i.get("shelf") == "read" and old.get("date_simulated")):
                i["date"] = old["date"]
            if not i.get("datetime") and old.get("datetime"):
                i["datetime"] = old["datetime"]
            merged[key_of(i)] = {**old, **i}
            if i.get("shelf") == "read":
                merged[key_of(i)].pop("date_simulated", None)
        print(f"{name}: {len(got)} items")
    # Dated items first (newest first); dateless (Goodreads) after, by rank.
    # Sort by full datetime where the source provides one (Strava,
    # Instapaper, Last.fm, Instagram; Milo-populated items may set
    # "datetime" too) so same-day items interleave instead of clumping
    # by source. Date-only items (books, movies, Snipd, Duolingo) sort
    # at noon UTC on their date -- middle of the day's timed items,
    # rather than all sinking below / floating above them. The
    # template still displays only the date.
    def sort_key(i):
        if i.get("date"):
            when = None
            raw = i.get("datetime")
            if raw:
                try:
                    when = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
                except ValueError:
                    when = None
            if when is None:
                d = date.fromisoformat(i["date"][:10])
                when = datetime(d.year, d.month, d.day, 12, tzinfo=timezone.utc)
            elif when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            return (0, -when.timestamp(), i.get("rank", 0))
        return (1, i.get("rank", 0), 0)
    items = sorted(merged.values(), key=sort_key)
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, "w") as f:
        json.dump({"generated": TODAY, "items": items}, f, indent=1, ensure_ascii=False)
        f.write("\n")
    if rotated:
        with open(os.path.join(ROOT, ".rotated_secrets.json"), "w") as f:
            json.dump(rotated, f)
        print(f"rotated tokens: {', '.join(rotated)} (workflow persists if PAT set)")
    print(f"total: {len(items)} items")

if __name__ == "__main__":
    main()
