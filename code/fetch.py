"""Pull V5RC events, qualification/elim matches and official rankings from the VEX Events API.

Caches every response as JSON under data/raw so the run can be resumed.
Usage: python fetch.py SEASON_ID [SEASON_ID ...]
"""
import json, os, sys, time
import requests

BASE = "https://events.vex.com/api/v2"
TOKEN = open(os.path.join(os.path.dirname(__file__), "..", ".token")).read().strip()
HEADERS = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/json"}
RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW, exist_ok=True)

session = requests.Session()
session.headers.update(HEADERS)
MIN_GAP = float(os.environ.get("GAP", "1.25"))  # seconds between calls, keeps us under 100/min
_last = [0.0]


def get(path, params=None):
    for attempt in range(8):
        wait = MIN_GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            r = session.get(BASE + path, params=params, timeout=60)
        except requests.RequestException as e:
            print("net error", e, flush=True)
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code == 429:
            print("429, backing off 30s", flush=True)
            time.sleep(30)
            continue
        if r.status_code >= 500:
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code != 200:
            print("HTTP", r.status_code, path, r.text[:200], flush=True)
            return None
        rem = r.headers.get("x-ratelimit-remaining")
        if rem is not None and int(rem) < 5:
            time.sleep(20)
        return r.json()
    return None


def get_all(path, params=None):
    params = dict(params or {})
    params["per_page"] = 250
    page, out = 1, []
    while True:
        params["page"] = page
        d = get(path, params)
        if d is None:
            return out if out else None
        out.extend(d["data"])
        if d["meta"]["current_page"] >= d["meta"]["last_page"]:
            return out
        page += 1


def cached(name, fn):
    p = os.path.join(RAW, name)
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)
    d = fn()
    if d is not None:
        with open(p, "w") as f:
            json.dump(d, f)
    return d


def main(seasons):
    for sid in seasons:
        events = cached(f"events_{sid}.json", lambda: get_all("/events", {"season[]": sid}))
        print(f"season {sid}: {len(events)} events", flush=True)
        for i, ev in enumerate(events):
            for div in ev.get("divisions") or []:
                key = f"{ev['id']}_{div['id']}"
                cached(f"m_{key}.json", lambda: get_all(f"/events/{ev['id']}/divisions/{div['id']}/matches"))
                cached(f"r_{key}.json", lambda: get_all(f"/events/{ev['id']}/divisions/{div['id']}/rankings"))
            if i % 100 == 0:
                print(f"  season {sid}: {i}/{len(events)}", flush=True)
        print(f"season {sid} done", flush=True)


if __name__ == "__main__":
    main([int(s) for s in sys.argv[1:]])
