"""
Gamalytic Publisher Detail Scraper
Baca gamalytic_publishers.csv → filter → hit /publishers/{id} → simpan ke publishers_detail/{id}.csv

Cara pakai:
    pip install requests
    python scrape_publisher_detail.py

Resume otomatis dari state file jika script dihentikan.
"""

import csv
import os
import json
import time
import random
import requests

# ══════════════════════════════════════════════════════════════════════════════
#  KONFIGURASI
# ══════════════════════════════════════════════════════════════════════════════

INPUT_CSV     = "gamalytic_publishers.csv"
OUTPUT_DIR    = "publishers_detail"
STATE_FILE    = "scrape_detail_state.json"

BASE_URL      = "https://api.gamalytic.com/publishers"

DELAY_SEC     = 3.0
DELAY_JITTER  = 1.0
MAX_RETRIES   = 6
RETRY_BACKOFF = 20

# 10 proxy x 250 call = 2500, pakai 2400 sebagai buffer aman
DAILY_CALL_LIMIT = 2400

# Filter publisher yang akan di-scrape
MIN_TOTAL_REVENUE   = 1   # totalRevenue > 0
MIN_NUMBER_OF_GAMES = 5   # numberOfGames >= 5

# PROXY_LIST = [
#     "http://egmbjrqv:u2gcki1qkesr@142.111.48.253:7030",
#     "http://egmbjrqv:u2gcki1qkesr@23.95.150.145:6114",
#     "http://egmbjrqv:u2gcki1qkesr@45.38.107.97:6014",
#     "http://egmbjrqv:u2gcki1qkesr@38.154.203.95:5863",
#     "http://egmbjrqv:u2gcki1qkesr@198.23.243.226:6361",
#     "http://egmbjrqv:u2gcki1qkesr@84.247.60.125:6095",
#     "http://egmbjrqv:u2gcki1qkesr@104.239.107.47:5699",
#     "http://egmbjrqv:u2gcki1qkesr@23.27.208.120:5830",
#     "http://egmbjrqv:u2gcki1qkesr@23.229.19.94:8689",
#     "http://egmbjrqv:u2gcki1qkesr@2.57.20.2:6983",
# ]

PROXY_LIST = [
    "http://usyyxzlz:q22dknkw70ab@142.111.48.253:7030",
    "http://usyyxzlz:q22dknkw70ab@23.95.150.145:6114",
    "http://usyyxzlz:q22dknkw70ab@45.38.107.97:6014",
    "http://usyyxzlz:q22dknkw70ab@198.23.243.226:6361",
    "http://usyyxzlz:q22dknkw70ab@84.247.60.125:6095",
    "http://usyyxzlz:q22dknkw70ab@104.239.107.47:5699",
    "http://usyyxzlz:q22dknkw70ab@23.27.208.120:5830",
    "http://usyyxzlz:q22dknkw70ab@23.229.19.94:8689",
    "http://usyyxzlz:q22dknkw70ab@2.57.20.2:6983",
    "http://usyyxzlz:q22dknkw70ab@198.154.89.151:6242",
]

UA_POOL = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4_1) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4.1 Safari/605.1.15",
]

BASE_HEADERS = {
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.7",
    "Connection": "keep-alive",
    "Content-Type": "application/json",
    "Origin": "https://gamalytic.com",
    "Referer": "https://gamalytic.com/",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-site",
    "Sec-GPC": "1",
}

# ══════════════════════════════════════════════════════════════════════════════
#  STATE
# ══════════════════════════════════════════════════════════════════════════════

def load_state() -> set:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return set(json.load(f).get("done", []))
    return set()

def save_state(done: set):
    with open(STATE_FILE, "w") as f:
        json.dump({"done": list(done)}, f)

# ══════════════════════════════════════════════════════════════════════════════
#  FETCH — round-robin proxy supaya beban merata antar IP
# ══════════════════════════════════════════════════════════════════════════════

_proxy_index = 0

def next_proxy() -> dict:
    """Ambil proxy secara round-robin agar setiap IP kena beban merata."""
    global _proxy_index
    proxy = PROXY_LIST[_proxy_index % len(PROXY_LIST)]
    _proxy_index += 1
    return {"http": proxy, "https": proxy}


def fetch_publisher(publisher_id: str) -> dict | None:
    url  = f"{BASE_URL}/{requests.utils.quote(publisher_id, safe='')}"
    wait = RETRY_BACKOFF

    for attempt in range(1, MAX_RETRIES + 1):
        headers = {**BASE_HEADERS, "User-Agent": random.choice(UA_POOL)}
        proxies = next_proxy()

        try:
            resp = requests.get(url, headers=headers, proxies=proxies, timeout=30)

            if resp.status_code == 429:
                retry_after = resp.headers.get("Retry-After")
                pause = int(retry_after) if retry_after and retry_after.isdigit() else wait
                print(f"\n  [429] Rate limited. Tunggu {pause}s (attempt {attempt}/{MAX_RETRIES})…", flush=True)
                time.sleep(pause)
                wait = min(wait * 2, 120)
                continue

            if resp.status_code == 404:
                print(f" [404] Not found, skip.")
                return None

            if resp.status_code >= 500:
                print(f"\n  [5xx] Error {resp.status_code}. Tunggu {wait}s…", flush=True)
                time.sleep(wait)
                wait = min(wait * 2, 120)
                continue

            resp.raise_for_status()
            return resp.json()

        except requests.RequestException as e:
            print(f"\n  [ERR] {e}. Tunggu {wait}s…", flush=True)
            time.sleep(wait)
            wait = min(wait * 2, 120)

    print(f" [FATAL] Gagal setelah {MAX_RETRIES} percobaan.")
    return None

# ══════════════════════════════════════════════════════════════════════════════
#  SAVE DETAIL
# ══════════════════════════════════════════════════════════════════════════════

GAME_FIELDS = [
    "steamId", "id", "name", "copiesSold", "unreleased", "earlyAccess",
    "firstReleaseDate", "releaseDate", "price", "publisherClass",
    "reviewScore", "genres", "developers", "publishers",
]

def save_detail_csv(publisher_id: str, data: dict):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Karakter yang tidak valid untuk nama file di Windows
    safe_id  = "".join(c if c not in r'\/:*?"<>|' else "_" for c in publisher_id)
    filepath = os.path.join(OUTPUT_DIR, f"{safe_id}.csv")

    games = data.get("games", []) + data.get("unreleasedGames", [])
    if not games:
        open(filepath, "w").close()
        return filepath

    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=GAME_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for game in games:
            row = {}
            for field in GAME_FIELDS:
                val = game.get(field, "")
                if isinstance(val, list):
                    row[field] = "; ".join(str(v) for v in val)
                else:
                    row[field] = val
            writer.writerow(row)

    return filepath

# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def load_publishers() -> list:
    publishers = []
    with open(INPUT_CSV, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                total_revenue   = float(row.get("totalRevenue") or 0)
                number_of_games = int(row.get("numberOfGames") or 0)
            except ValueError:
                continue

            publishers.append({
                "id":            row["id"].strip(),
                "name":          row.get("name", "").strip(),
                "totalRevenue":  total_revenue,
                "numberOfGames": number_of_games,
                "passes_filter": total_revenue > MIN_TOTAL_REVENUE and number_of_games >= MIN_NUMBER_OF_GAMES,
            })
    return publishers


def main():
    publishers = load_publishers()
    to_scrape  = [p for p in publishers if p["passes_filter"]]
    skipped    = len(publishers) - len(to_scrape)

    done      = load_state()
    remaining = [p for p in to_scrape if p["id"] not in done]

    print(f"Gamalytic Publisher Detail Scraper")
    print(f"Total publisher di CSV    : {len(publishers)}")
    print(f"Lolos filter              : {len(to_scrape)}")
    print(f"Tidak lolos filter (skip) : {skipped}")
    print(f"Sudah selesai (resume)    : {len(done)}")
    print(f"Sisa yang perlu di-scrape : {len(remaining)}")
    print(f"Proxy                     : {len(PROXY_LIST)} IP (round-robin) → limit ~{len(PROXY_LIST) * 250}/hari")
    print(f"Batas call harian         : {DAILY_CALL_LIMIT}")
    print(f"Delay                     : {DELAY_SEC}–{DELAY_SEC + DELAY_JITTER}s per request")
    print(f"Estimasi durasi           : ~{remaining and round(len(remaining) * (DELAY_SEC + DELAY_JITTER/2) / 3600, 1)}jam")
    print()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    call_count = 0

    for i, pub in enumerate(remaining, 1):
        if call_count >= DAILY_CALL_LIMIT:
            print(f"\n⚠️  Batas {DAILY_CALL_LIMIT} call/hari tercapai.")
            print(f"   Selesai: {len(done)} publisher | Sisa: {len(remaining) - i + 1}")
            print(f"   Jalankan lagi besok — script akan lanjut otomatis.")
            save_state(done)
            return

        pub_id = pub["id"]
        safe_id = "".join(c if c not in r'\/:*?"<>|' else "_" for c in pub_id)
        out_path = os.path.join(OUTPUT_DIR, f"{safe_id}.csv")

        print(f"  [{i}/{len(remaining)}] {pub_id} … ", end="", flush=True)

        # Skip jika file sudah ada
        if os.path.exists(out_path):
            print("sudah ada, skip.")
            done.add(pub_id)
            continue

        data = fetch_publisher(pub_id)
        call_count += 1

        if data is not None:
            save_detail_csv(pub_id, data)
            games_count = len(data.get("games", []))
            print(f"✓ {games_count} games  [call #{call_count} | proxy #{_proxy_index % len(PROXY_LIST)}]")
        else:
            open(out_path, "w").close()
            print(f"(file kosong dibuat)")

        done.add(pub_id)

        if i % 10 == 0:
            save_state(done)
            print(f"    → state disimpan ({len(done)} selesai)")

        jitter = random.uniform(0, DELAY_JITTER)
        time.sleep(DELAY_SEC + jitter)

    save_state(done)
    print(f"\n✅ Semua {len(done)} publisher detail selesai di-scrape!")
    print(f"   File tersimpan di folder: {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()