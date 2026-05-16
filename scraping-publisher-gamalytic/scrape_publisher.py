"""
Gamalytic Publishers Scraper — proxy rotation + resume + daily call limit

Cara pakai:
    pip install requests
    python gamalytic_scraper.py

Output: gamalytic_publishers.csv
Resume otomatis jika script dihentikan — lanjut dari page terakhir.
"""

import csv
import time
import json
import sys
import os
import random
import requests

# ══════════════════════════════════════════════════════════════════════════════
#  KONFIGURASI
# ══════════════════════════════════════════════════════════════════════════════

BASE_URL    = "https://api.gamalytic.com/publishers/"
OUTPUT_FILE = "gamalytic_publishers.csv"
STATE_FILE  = "gamalytic_scraper_state.json"   # untuk resume

FIELDS = [
    "name", "totalRevenue", "averageRevenue", "medianRevenue",
    "class", "inHouse", "id", "numberOfGames", "genres",
]

PAGE_SIZE     = 500    # coba maksimal dulu; API akan error kalau terlalu besar
MAX_PAGES     = None   # None = semua halaman
DELAY_SEC     = 3.0    # jeda antar request
DELAY_JITTER  = 1.0    # random tambahan jeda

MAX_RETRIES   = 6
RETRY_BACKOFF = 20

# Batas call harian — script berhenti otomatis sebelum habis
# Set None untuk nonaktifkan
DAILY_CALL_LIMIT = 240   # sisakan 10 dari kuota 250

# PROXY_LIST = [
#     "http://egmbjrqv:u2gcki1qkesr@142.111.48.253:7030",
#     "http://egmbjrqv:u2gcki1qkesr@23.95.150.145:6114",
#     "http://egmbjrqv:u2gcki1qkesr@45.38.107.97:6014",
#     "http://egmbjrqv:u2gcki1qkesr@198.23.243.226:6361",
#     "http://egmbjrqv:u2gcki1qkesr@84.247.60.125:6095",
#     "http://egmbjrqv:u2gcki1qkesr@104.239.107.47:5699",
#     "http://egmbjrqv:u2gcki1qkesr@23.27.208.120:5830",
#     "http://egmbjrqv:u2gcki1qkesr@23.229.19.94:8689",
#     "http://egmbjrqv:u2gcki1qkesr@2.57.20.2:6983",
#     "http://egmbjrqv:u2gcki1qkesr@198.154.89.151:6242",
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
#  STATE (resume)
# ══════════════════════════════════════════════════════════════════════════════

def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"page": 0, "total_collected": 0, "actual_page_size": PAGE_SIZE}

def save_state(page: int, total_collected: int, actual_page_size: int):
    with open(STATE_FILE, "w") as f:
        json.dump({
            "page":   page,   # API pakai page=0,1,2,...
            "total_collected": total_collected,
            "actual_page_size": actual_page_size,
        }, f)

def clear_state():
    if os.path.exists(STATE_FILE):
        os.remove(STATE_FILE)

# ══════════════════════════════════════════════════════════════════════════════
#  FETCH
# ══════════════════════════════════════════════════════════════════════════════

def fetch_page(page: int, limit: int):
    params = {
        "fields": ",".join(FIELDS),
        "limit":  limit,
        "page":   page,   # API pakai page=0,1,2,...
    }
    wait = RETRY_BACKOFF
    for attempt in range(1, MAX_RETRIES + 1):
        headers = {**BASE_HEADERS, "User-Agent": random.choice(UA_POOL)}
        proxy   = random.choice(PROXY_LIST)
        proxies = {"http": proxy, "https": proxy}
        try:
            resp = requests.get(BASE_URL, params=params, headers=headers,
                                proxies=proxies, timeout=30)

            if resp.status_code == 429:
                retry_after = resp.headers.get("Retry-After")
                pause = int(retry_after) if retry_after and retry_after.isdigit() else wait
                print(f"\n  [429] Rate limited. Tunggu {pause}s (attempt {attempt}/{MAX_RETRIES})…", flush=True)
                time.sleep(pause)
                wait = min(wait * 2, 120)
                continue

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

    print(f"[FATAL] Gagal setelah {MAX_RETRIES} percobaan di page={page}.")
    return None


def extract_records(data, is_first: bool) -> tuple:
    total = None
    if is_first:
        raw = json.dumps(data, ensure_ascii=False)
        print(f"\n[DEBUG] Preview: {raw[:300]}")
        if isinstance(data, dict):
            print(f"[DEBUG] Keys: {list(data.keys())}")
        print()

    if isinstance(data, list):
        return data, total

    if isinstance(data, dict):
        total = (data.get("total") or data.get("count")
                 or data.get("totalCount") or data.get("total_count"))
        for key in ("result", "results", "data", "items", "publishers", "list"):
            if data.get(key) and isinstance(data[key], list):
                return data[key], total
        for k, v in data.items():
            if isinstance(v, list) and len(v) > 0:
                return v, total

    return [], total


def flatten_record(record: dict) -> dict:
    flat = {}
    for key, value in record.items():
        if isinstance(value, list):
            flat[key] = "; ".join(str(v) for v in value)
        elif isinstance(value, dict):
            flat[key] = json.dumps(value, ensure_ascii=False)
        else:
            flat[key] = value
    return flat

# ══════════════════════════════════════════════════════════════════════════════
#  MAIN LOOP
# ══════════════════════════════════════════════════════════════════════════════

def scrape_all():
    state = load_state()
    page            = state["page"]
    total_collected = state["total_collected"]
    current_limit   = state.get("actual_page_size", PAGE_SIZE)

    is_resume = page > 0
    mode_str  = f"RESUME dari page={page} ({total_collected} sudah ada)" if is_resume else "MULAI dari awal"

    # Cek apakah file CSV sudah ada (mode append)
    file_exists = os.path.exists(OUTPUT_FILE) and is_resume

    print(f"Gamalytic Publishers Scraper")
    print(f"Mode: {mode_str}")
    print(f"Proxy: {len(PROXY_LIST)} | delay: {DELAY_SEC}–{DELAY_SEC+DELAY_JITTER}s | page size: {current_limit}")
    if DAILY_CALL_LIMIT:
        print(f"Batas call harian: {DAILY_CALL_LIMIT}")
    print()

    call_count  = 0
    page_num    = 0
    grand_total = None
    new_records = []

    while True:
        page_num += 1

        # Cek batas call harian
        if DAILY_CALL_LIMIT and call_count >= DAILY_CALL_LIMIT:
            print(f"\n⚠️  Batas {DAILY_CALL_LIMIT} call/hari tercapai ({total_collected} record terkumpul).")
            print(f"   Jalankan lagi besok — script akan lanjut dari page={page}")
            save_state(page, total_collected, current_limit)
            break

        if MAX_PAGES and page_num > MAX_PAGES:
            print(f"Batas {MAX_PAGES} halaman tercapai, berhenti.")
            save_state(page, total_collected, current_limit)
            break

        print(f"  Halaman {page_num} | page={page} | call #{call_count+1} …", end=" ", flush=True)

        data = fetch_page(page, current_limit)
        call_count += 1

        if data is None:
            save_state(page, total_collected, current_limit)
            break

        records, total = extract_records(data, page_num == 1)

        # Kalau page size terlalu besar dan API kembalikan error/kosong, turunkan
        if not records and current_limit > 50:
            print(f"\n  Page size {current_limit} mungkin terlalu besar, coba turun ke 100…")
            current_limit = 100
            data = fetch_page(page, current_limit)
            call_count += 1
            if data:
                records, total = extract_records(data, False)
            if not records:
                current_limit = 50
                print(f"  Fallback ke page size 50.")

        if total and grand_total is None:
            grand_total = total

        if not records:
            print("tidak ada data, selesai.")
            clear_state()
            break

        fetched = len(records)
        flat    = [flatten_record(r) for r in records]
        new_records.extend(flat)
        total_collected += fetched
        total_info = f" / {grand_total}" if grand_total else ""
        pct = f" ({total_collected/grand_total*100:.1f}%)" if grand_total else ""
        print(f"dapat {fetched} record  (terkumpul: {total_collected}{total_info}{pct})")

        if grand_total and total_collected >= grand_total:
            print(f"\nSemua {grand_total} record sudah diambil! 🎉")
            # Flush ke CSV lalu hapus state
            flush_csv(new_records, file_exists or os.path.exists(OUTPUT_FILE))
            clear_state()
            return total_collected

        if fetched < current_limit:
            print("Halaman terakhir tercapai.")
            flush_csv(new_records, file_exists or os.path.exists(OUTPUT_FILE))
            clear_state()
            return total_collected

        page += 1

        # Flush ke CSV setiap 10 halaman supaya tidak hilang kalau crash
        if page_num % 10 == 0:
            flush_csv(new_records, file_exists or os.path.exists(OUTPUT_FILE))
            file_exists = True
            new_records = []
            save_state(page, total_collected, current_limit)

        jitter = random.uniform(0, DELAY_JITTER)
        time.sleep(DELAY_SEC + jitter)

    # Flush sisa data
    if new_records:
        flush_csv(new_records, file_exists or os.path.exists(OUTPUT_FILE))

    return total_collected


def flush_csv(records: list, append: bool):
    """Tulis/append records ke CSV."""
    if not records:
        return
    all_keys = list(dict.fromkeys(k for r in records for k in r.keys()))
    mode = "a" if append else "w"
    write_header = not append

    with open(OUTPUT_FILE, mode, newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=all_keys, extrasaction="ignore")
        if write_header:
            writer.writeheader()
        writer.writerows(records)

    action = "Append" if append else "Tulis"
    print(f"  [{action}] {len(records)} baris → {OUTPUT_FILE}")


def main():
    total = scrape_all()
    if total:
        print(f"\n✅ Total {total} record disimpan ke: {OUTPUT_FILE}")
    else:
        print("Tidak ada data yang berhasil diambil.")
        sys.exit(1)


if __name__ == "__main__":
    main()