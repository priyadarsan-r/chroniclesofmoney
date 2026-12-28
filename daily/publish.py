"""Publishes a reel through the Instagram API, the same way as the Insta-posts repository.
Needs IG_USER_ID and IG_ACCESS_TOKEN. The token travels in a header, so no log line can hold it."""
import base64, os, time
import requests

V = "v25.0"; GRAPH = f"https://graph.facebook.com/{V}"
USER, TOKEN = os.environ.get("IG_USER_ID", "").strip(), os.environ.get("IG_ACCESS_TOKEN", "").strip()
READY = bool(USER and TOKEN)


def graph(method, path, **p):
    r = requests.request(method, f"{GRAPH}/{path}", headers={"Authorization": f"Bearer {TOKEN}"}, timeout=60, **({"data": p} if method == "POST" else {"params": p})).json()
    if "error" in r:
        raise RuntimeError(f"Instagram said: {r['error'].get('message')} (code {r['error'].get('code')})")
    return r


def already_posted(title):
    """The last line of defence against posting twice, if an earlier run posted but could not save its log."""
    for m in graph("GET", f"{USER}/media", fields="id,caption", limit=30).get("data", []):
        if (m.get("caption") or "").split("\n")[0].strip() == title.strip():
            return m["id"]


def cover_url(path):
    """Instagram needs a public address for the cover: a commit in this repository that is on no branch."""
    repo, gh = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GH_TOKEN")
    if not (repo and gh):
        return None

    def make(kind, **body):
        r = requests.post(f"https://api.github.com/repos/{repo}/git/{kind}", json=body, timeout=60, headers={"Authorization": f"Bearer {gh}"}); r.raise_for_status(); return r.json()["sha"]
    try:
        blob = make("blobs", content=base64.b64encode(open(path, "rb").read()).decode(), encoding="base64")
        tree = make("trees", tree=[{"path": "cover.jpg", "mode": "100644", "type": "blob", "sha": blob}])
        url = f"https://raw.githubusercontent.com/{repo}/{make('commits', message='Reel cover', tree=tree)}/cover.jpg"
        requests.head(url, timeout=30).raise_for_status(); return url
    except (requests.RequestException, KeyError) as e:
        print("the cover has no public address, using a frame instead:", e); return None


def upload(video, caption, cover):
    c = graph("POST", f"{USER}/media", media_type="REELS", upload_type="resumable", caption=caption, share_to_feed="true", is_ai_generated="true",
              **({"cover_url": cover} if cover else {"thumb_offset": "3200"}))["id"]
    body = open(video, "rb").read()
    r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{V}/{c}", data=body, timeout=(20, 300), headers={"Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(len(body))}).json()
    if not r.get("success"):
        raise RuntimeError(f"upload failed: {r.get('debug_info', r)}")
    for _ in range(24):
        s = graph("GET", c, fields="status_code,status")
        if s.get("status_code") == "FINISHED": return c
        if s.get("status_code") in ("ERROR", "EXPIRED"): raise RuntimeError(f"processing failed: {s.get('status')}")
        time.sleep(15)
    raise RuntimeError("processing took too long")


def publish(video, cover, caption):
    """Returns the id of the new reel. Preparing is tried again on failure, publishing only if nothing went live."""
    url, last = cover_url(cover), None
    for c in (url, url, None):
        try:
            box = upload(video, caption, c); break
        except (requests.RequestException, RuntimeError, ValueError) as e:
            last = e; print("upload attempt failed:", e); time.sleep(20)
    else:
        raise RuntimeError(f"Instagram did not take the video: {last}")
    time.sleep(45)
    for n in range(3):
        try:
            return graph("POST", f"{USER}/media_publish", creation_id=box)["id"]
        except (requests.RequestException, RuntimeError, ValueError) as e:
            print("publish attempt failed:", e); time.sleep(30)
            live = already_posted(caption.split("\n")[0])
            if live: return live
    raise RuntimeError("Instagram did not publish the reel")
