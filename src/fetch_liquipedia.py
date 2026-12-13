"""Mengambil ulang tiga sumber data mentah dari Liquipedia ke folder raw_data/.

S1  raw_liquipedia_matches_wikitext.jsonl : wikitext halaman Wildcard/Swiss/Knockout M6 & M7 lewat
                                            MediaWiki REST endpoint `?action=raw`.
S2  raw_m6_hero_statistics_scraped.csv    : HTML tabel hero halaman M6_World_Championship/Statistics yang di-render lewat
                                            MediaWiki API `action=parse`, lalu di-scrape dengan BeautifulSoup.
S3  raw_team_participants.json            : bagian Participants di halaman utama M6 & M7.

Ketentuan Liquipedia API (https://liquipedia.net/api-terms-of-use):
- akses otomatis ke halaman HTML biasa (non-API) TIDAK diizinkan, jadi tabel S2 diambil lewat api.php?action=parse;
- maksimal 1 request per 2 detik secara umum, dan 1 request per 30 detik untuk action=parse;
- User-Agent harus menyebut nama proyek dan kontak; terima gzip; pakai ulang satu koneksi HTTP;
- cantumkan atribusi CC-BY-SA 3.0.

Isi kontak lewat variabel lingkungan sebelum menjalankan, misalnya:
    set LIQUIPEDIA_CONTACT=email-anda@mhs.unesa.ac.id        (Windows cmd)
    export LIQUIPEDIA_CONTACT=email-anda@mhs.unesa.ac.id     (Linux/macOS)
Jalankan dari root proyek:  python src/fetch_liquipedia.py
Butuh: requests, beautifulsoup4.
"""
import csv
import datetime as dt
import json
import os
import re
import time

import requests
from bs4 import BeautifulSoup

BASE = "https://liquipedia.net/mobilelegends/"
API = "https://liquipedia.net/mobilelegends/api.php"
CONTACT = os.environ.get("LIQUIPEDIA_CONTACT", "").strip()
SESSION = requests.Session()
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "raw_data")
STAGE_PAGES = ["M6_World_Championship/Wildcard", "M6_World_Championship/Swiss_Stage",
               "M6_World_Championship/Knockout_Stage", "M7_World_Championship/Wildcard",
               "M7_World_Championship/Swiss_Stage", "M7_World_Championship/Knockout_Stage"]


def get(url, params=None, wait=2.5):
    r = SESSION.get(url, params=params, timeout=30)
    r.raise_for_status()
    time.sleep(wait)
    return r


def template_blocks(text, start_re):
    """Mengambil blok {{...}} lengkap (kurung kurawal seimbang) yang diawali pola start_re."""
    out, pos = [], 0
    pattern = re.compile(start_re)
    while True:
        m = pattern.search(text, pos)
        if not m:
            return out
        depth, j = 0, m.start()
        while j < len(text) - 1:
            pair = text[j:j + 2]
            if pair == "{{":
                depth += 1
                j += 2
                continue
            if pair == "}}":
                depth -= 1
                j += 2
                if depth == 0:
                    break
                continue
            j += 1
        out.append(text[m.start():j])
        pos = j


def slim(block):
    """Membuang parameter non-analitik (VOD, caster, stream, MVP, ban) tanpa mengubah nilai pertandingan."""
    block = re.sub(r"<!--[\s\S]*?-->", "", block)
    block = re.sub(r"\|vod\d*=[^|\n}]*", "", block)
    block = re.sub(r"\|(caster\d|youtube|facebook|twitch|tiktok|stream|mvp|mapmode|comment|vodgame\d)=[^|\n]*", "", block)
    block = re.sub(r"\|t\db\d=[^|\n}]*", "", block)
    block = re.sub(r"[ \t]+\n", "\n", block)
    block = re.sub(r"\n[ \t]+", "\n", block)
    return re.sub(r"\n+", "\n", block)


def fetch_matches():
    path = os.path.join(OUT, "raw_liquipedia_matches_wikitext.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        for page in STAGE_PAGES:
            wikitext = get(BASE + page, params={"action": "raw"}).text
            for i, block in enumerate(template_blocks(wikitext, r"\{\{Match\s*(\n|\|)"), start=1):
                rec = {"source_page": page.replace("_", " "), "block_no": i, "wikitext": slim(block)}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("S1 ->", path)


def fetch_hero_stats():
    # action=parse mengembalikan HTML hasil render di dalam JSON; batasnya 1 request per 30 detik.
    resp = get(API, params={"action": "parse", "page": "M6_World_Championship/Statistics", "prop": "text",
                            "format": "json", "formatversion": "2"}, wait=31)
    soup = BeautifulSoup(resp.json()["parse"]["text"], "html.parser")
    table = next(t for t in soup.find_all("table") if "Picks & Bans" in t.get_text())
    header = ["rank", "hero", "picks_total", "picks_win", "picks_loss", "picks_wr", "picks_pct",
              "blue_total", "blue_win", "blue_loss", "blue_wr", "red_total", "red_win", "red_loss", "red_wr",
              "bans_total", "bans_pct", "pickban_total", "pickban_pct"]
    path = os.path.join(OUT, "raw_m6_hero_statistics_scraped.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for tr in table.find_all("tr")[2:]:
            cells = [c.get_text(strip=True) for c in tr.find_all(["td", "th"])][:19]
            if cells:
                w.writerow(cells)
    print("S2 ->", path)


def fetch_participants():
    records = []
    m6 = get(BASE + "M6_World_Championship", params={"action": "raw"}).text
    for card in template_blocks(m6, r"\{\{TeamCard\n"):
        g = lambda k: (re.search(r"\|" + k + r"=([^|\n]*)", card) or [None, None])[1]
        records.append({"tournament": "M6 World Championship", "team": (g("team") or "").strip(),
                        "flag": (g("flag") or "").strip() or None, "qualifier": (g("qualifier") or "").strip()})
    m7 = get(BASE + "M7_World_Championship", params={"action": "raw"}).text
    section = m7[m7.index("==Participants"):]
    for part in re.split(r"\n\|\{\{Opponent\|", section)[1:]:
        q = re.search(r"qualification=\{\{Qualification\|([^\n]*)\}\}", part)
        records.append({"tournament": "M7 World Championship", "team": part.split("\n")[0].strip(),
                        "flag": None, "qualifier": q.group(1).strip() if q else None})
    meta = {"source": "Liquipedia Mobile Legends wiki (CC-BY-SA 3.0), MediaWiki ?action=raw, section Participants",
            "pages": ["M6_World_Championship", "M7_World_Championship"],
            "retrieved_at": dt.date.today().isoformat(), "records": records}
    path = os.path.join(OUT, "raw_team_participants.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print("S3 ->", path)


if __name__ == "__main__":
    if "@" not in CONTACT:
        raise SystemExit("Isi variabel LIQUIPEDIA_CONTACT dengan email kontak dulu (wajib menurut API terms Liquipedia).")
    SESSION.headers.update({"User-Agent": f"UNESA-DataWrangling-Kelompok5/1.1 (tugas akademik; {CONTACT})",
                            "Accept-Encoding": "gzip"})
    os.makedirs(OUT, exist_ok=True)
    fetch_matches()
    fetch_hero_stats()
    fetch_participants()
