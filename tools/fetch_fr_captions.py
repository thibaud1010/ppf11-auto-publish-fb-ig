#!/usr/bin/env python3
"""Lee de Facebook el texto ORIGINAL (frances) de cada reel de config/reels.json
y lo sube a Supabase como reels/fr_captions.json (publico). Solo lectura en FB.

Requiere: TOKENS_JSON (con FB_TOKEN_FR), SUPABASE_URL, SUPABASE_KEY.
"""
import json
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.config import get_token          # noqa: E402

GRAPH = "https://graph.facebook.com/v21.0"
CONFIG = os.path.join(os.path.dirname(__file__), "..", "config", "reels.json")


def main():
    token = get_token("FB_TOKEN_FR")
    with open(CONFIG, encoding="utf-8") as f:
        reels = [r for r in json.load(f)["reels"] if not r.get("duplicate_of")]
    out, errores = [], 0
    for r in reels:
        item = {"n": r["n"], "reel_id": r["reel_id"], "fb_url": r["fb_url"], "theme_fr": r["theme_fr"]}
        try:
            resp = requests.get(f"{GRAPH}/{r['reel_id']}", timeout=60, params={
                "fields": "description,title,created_time,permalink_url", "access_token": token})
            data = resp.json()
            if resp.status_code != 200:
                raise RuntimeError(str(data.get("error", data))[:200])
            item.update({k: data.get(k, "") for k in ("description", "title", "created_time", "permalink_url")})
        except Exception as e:  # noqa: BLE001
            errores += 1
            item["error"] = str(e)
        out.append(item)
        print(f"[{r['n']}] {'ERROR ' + item['error'] if 'error' in item else (item['description'] or '')[:70]!r}")

    sb_url, sb_key = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_KEY"]
    up = requests.post(f"{sb_url}/storage/v1/object/videos/reels/fr_captions.json",
                       data=json.dumps(out, ensure_ascii=False, indent=1).encode("utf-8"), timeout=60,
                       headers={"Authorization": f"Bearer {sb_key}", "Content-Type": "application/json",
                                "x-upsert": "true"})
    print("upload", up.status_code, up.text[:200])
    print(f"{len(out)} reels, {errores} errores")
    up.raise_for_status()


if __name__ == "__main__":
    main()
