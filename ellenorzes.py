#!/usr/bin/env python3
"""Önálló jogszabályfigyelő: NJT hatálybalépési dátumok napi ellenőrzése."""
import json, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo
import requests

TZ = ZoneInfo("Europe/Budapest")
DATE_RE = re.compile(r"(\d{4})\.(\d{2})\.(\d{2})\.")

def get_date(url):
    r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    mdiv = re.search(r'<div[^>]*class="[^"]*hataly[^"]*"[^>]*>(.*?)</div>', r.text, re.S)
    if mdiv:
        text = re.sub(r"<[^>]+>", " ", mdiv.group(1))
        m = DATE_RE.search(text)
        if m:
            return f"{m.group(1)}.{m.group(2)}.{m.group(3)}."
        raise ValueError("hataly div without parseable date")
    raise ValueError("no hataly div")

def main():
    laws = json.load(open("jogszabalyok.json", encoding="utf-8"))
    try:
        state = json.load(open("allapot.json", encoding="utf-8"))
    except FileNotFoundError:
        state = {}
    now = datetime.now(TZ)
    changes, errors, out_laws, ok = [], [], [], 0
    for law in laws:
        nev, url = law["nev"], law["url"]
        try:
            datum = get_date(url)
            ok += 1
            old = state.get(url, {}).get("datum")
            if old and old != datum:
                changes.append({"nev": nev, "url": url, "regi": old, "uj": datum,
                                "eszlelve": now.isoformat(timespec="seconds")})
            state[url] = {"nev": nev, "datum": datum}
            out_laws.append({"nev": nev, "url": url, "datum": datum})
        except Exception as e:
            errors.append({"nev": nev, "url": url, "hiba": str(e)[:200]})
            out_laws.append({"nev": nev, "url": url,
                             "datum": state.get(url, {}).get("datum")})
    # Korábbi változások megőrzése (utolsó 20)
    try:
        prev = json.load(open("status.json", encoding="utf-8"))
        history = prev.get("history", []) + prev.get("changes", [])
    except Exception:
        history = []
    status = {
        "checked_at": now.isoformat(timespec="seconds"),
        "total": len(laws), "ok": ok,
        "errors": errors, "changes": changes,
        "history": history[-20:],
        "laws": out_laws,
    }
    json.dump(state, open("allapot.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(status, open("status.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"{ok}/{len(laws)} ok, {len(changes)} változás, {len(errors)} hiba")
    return 0

if __name__ == "__main__":
    sys.exit(main())
