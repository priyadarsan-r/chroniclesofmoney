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
        e = r["error"]; raise RuntimeError(f"Instagram said: {e.get('message')} (code {e.get('code')}, {e.get('error_subcode')}) {e.get('error_user_title') or ''} {e.get('error_user_msg') or ''}".strip())
    return r


def already_posted(title):
    """The last line of defence against posting twice, if an earlier run posted but could not save its log."""
    for m in graph("GET", f"{USER}/media", fields="id,caption", limit=30).get("data", []):
        if (m.get("caption") or "").split("\n")[0].strip() == title.strip():
            return m["id"]


def loose_file(path, name):
    """A plain public address: a commit in this repository that is on no branch."""
    repo, gh = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GH_TOKEN")
    if not (repo and gh): raise RuntimeError("no place for a public copy")

    def make(kind, **body):
        r = requests.post(f"https://api.github.com/repos/{repo}/git/{kind}", json=body, timeout=300, headers={"Authorization": f"Bearer {gh}"}); r.raise_for_status(); return r.json()["sha"]
    blob = make("blobs", content=base64.b64encode(open(path, "rb").read()).decode(), encoding="base64")
    tree = make("trees", tree=[{"path": name, "mode": "100644", "type": "blob", "sha": blob}])
    url = f"https://raw.githubusercontent.com/{repo}/{make('commits', message='Reel file', tree=tree)}/{name}"
    requests.head(url, timeout=30).raise_for_status(); return url


def cover_url(path):
    """Instagram needs a public address for the cover."""
    try:
        return loose_file(path, "cover.jpg")
    except (requests.RequestException, RuntimeError, KeyError) as e:
        print("the cover has no public address, using a frame instead:", e); return None


def ready(c, tries=24, after_refusal=False, sent=True):
    """Waits until Instagram has prepared the video. A refused upload can still turn out fine, so that is looked at too."""
    for n in range(tries):
        s = graph("GET", c, fields="status_code,status" + (",video_status" if sent else ""))  # video_status exists only for a video that was sent
        if s.get("status_code") == "FINISHED": return True
        phase = (s.get("video_status") or {}).get("uploading_phase", {}).get("status")
        if s.get("status_code") in ("ERROR", "EXPIRED") or after_refusal and n >= 3 and phase != "complete":
            print("Instagram's report on this upload:", {k: s.get(k) for k in ("status_code", "status", "video_status")}); return False
        time.sleep(15)
    print("processing took too long"); return False


def public_video(path):
    """A public address for the video: a short-lived release in this repository, taken down again after posting."""
    repo, gh = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GH_TOKEN")
    if not (repo and gh): raise RuntimeError("no place for a public copy of the video")
    head = {"Authorization": f"Bearer {gh}"}; tag = f"upload-{int(time.time())}"
    r = requests.post(f"https://api.github.com/repos/{repo}/releases", headers=head, timeout=60, json={"tag_name": tag, "name": "Video on its way to Instagram", "prerelease": True}); r.raise_for_status(); rel = r.json()

    def remove():
        for u in (rel["url"], f"https://api.github.com/repos/{repo}/git/refs/tags/{tag}"):
            try: requests.delete(u, headers=head, timeout=60)
            except requests.RequestException as e: print("could not remove the public copy:", e)
    try:
        with open(path, "rb") as f:
            r = requests.post(f"https://uploads.github.com/repos/{repo}/releases/{rel['id']}/assets?name=reel.mp4", headers={**head, "Content-Type": "video/mp4"}, data=f, timeout=300)
        r.raise_for_status(); url = r.json()["browser_download_url"]
        requests.head(url, timeout=30, allow_redirects=True).raise_for_status(); return url, remove
    except (requests.RequestException, KeyError):
        remove(); raise


def upload(video, caption, cover, fetch=""):
    """Hands the video over: sent straight to Instagram, or picked up by Instagram from a public address (fetch is "raw" or "release")."""
    p = dict(media_type="REELS", caption=caption, share_to_feed="true", is_ai_generated="true", **({"cover_url": cover} if cover else {"thumb_offset": "3200"}))
    if fetch:
        url, remove = public_video(video) if fetch == "release" else (loose_file(video, "reel.mp4"), lambda: None)
        try:
            c = graph("POST", f"{USER}/media", video_url=url, **p)["id"]
            if ready(c, sent=False): return c
        finally: remove()
        raise RuntimeError("Instagram could not use the video from its public address")
    box = graph("POST", f"{USER}/media", upload_type="resumable", **p); c = box["id"]
    to = box.get("uri") or ""
    if not to.startswith("https://rupload.facebook.com/"): to = f"https://rupload.facebook.com/ig-api-upload/{V}/{c}"
    body = open(video, "rb").read()
    r = requests.post(to, data=body, timeout=(20, 300), headers={"Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(len(body))}).json()
    if not ready(c, after_refusal=not r.get("success")): raise RuntimeError(f"upload failed: {r.get('debug_info', r)}")
    if not r.get("success"): print("Instagram first refused this upload, then used it after all")
    return c


def publish(video, cover, caption):
    """Returns the id of the new reel. Preparing is tried in two different ways, publishing only if nothing went live."""
    url, last = cover_url(cover), None
    for c, fetch, rest in ((url, "", 5), (url, "raw", 5), (url, "release", 30), (None, "raw", 60), (url, "", 120), (None, "release", 180), (None, "", 0)):
        try:
            box = upload(video, caption, c, fetch); break
        except (requests.RequestException, RuntimeError, ValueError, KeyError) as e:
            last = e; print("upload attempt failed:", fetch or "sent directly", "|", e, flush=True); time.sleep(rest)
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
