"""
Vlookup Pass → REPUTABLE  (dengan fuzzy matching)
Baca final_result.csv, lookup nilai pass berdasarkan PUBLISHERS di sample CSV,
lalu isi kolom REPUTABLE.

Cara pakai:
    pip install rapidfuzz
    python vlookup_reputable.py

Input  : final_result.csv, sample.csv
Output : sample_reputable.csv
"""

import csv
import ast
import os
import re
from rapidfuzz import process, fuzz

# ══════════════════════════════════════════════════════════════════════════════
#  KONFIGURASI
# ══════════════════════════════════════════════════════════════════════════════

FINAL_RESULT_CSV = "final_result.csv"
SAMPLE_CSV       = "sample.csv"
OUTPUT_CSV       = "sample_reputable.csv"
SAMPLE_DELIMITER = ";"

# Threshold fuzzy match (0-100). Di bawah ini dianggap tidak cocok.
# 85 = toleran terhadap perbedaan "Inc." / "Co., Ltd." / kapitalisasi
FUZZY_THRESHOLD  = 85

# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def normalize(name: str) -> str:
    return name.strip().lower()


def parse_publishers(raw: str) -> list:
    raw = raw.strip()
    if not raw:
        return []
    if raw.startswith("["):
        try:
            parsed = ast.literal_eval(raw)
            if isinstance(parsed, list):
                return [str(p).strip() for p in parsed]
        except Exception:
            pass
    try:
        import json
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(p).strip() for p in parsed]
    except Exception:
        pass
    if ";" in raw:
        return [p.strip() for p in raw.split(";") if p.strip()]
    cleaned = re.sub(r"[\[\]'\"]", "", raw)
    return [p.strip() for p in cleaned.split(",") if p.strip()]


def load_final_result(filepath: str) -> dict:
    """
    Return:
      lookup      : normalized_name → pass (int)
      all_keys    : list of all normalized names (untuk fuzzy search)
      key_to_orig : normalized_name → original name
    """
    lookup      = {}
    key_to_orig = {}

    if not os.path.exists(filepath):
        print(f"[ERROR] File tidak ditemukan: {filepath}")
        return lookup, [], {}

    with open(filepath, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("publisher_name", "").strip()
            try:
                pass_val = int(row.get("pass", 0))
            except ValueError:
                pass_val = 0
            if name:
                key = normalize(name)
                lookup[key]      = pass_val
                key_to_orig[key] = name

    all_keys = list(lookup.keys())
    print(f"  Loaded {len(lookup)} publisher dari {filepath}")
    return lookup, all_keys, key_to_orig


# Cache hasil fuzzy supaya tidak hitung ulang publisher yang sama
_fuzzy_cache = {}

def get_pass(publishers: list, lookup: dict, all_keys: list, key_to_orig: dict) -> tuple:
    """
    Return (pass_value_str, match_info_str)
    pass_value_str : '1', '0', atau '' (tidak ditemukan)
    match_info_str : nama publisher yang di-match (untuk log)
    """
    found_any = False
    best_pass = 0
    match_log = []

    for pub in publishers:
        key = normalize(pub)

        # 1. Exact match dulu
        if key in lookup:
            found_any = True
            pass_val  = lookup[key]
            match_log.append(f"{pub} → exact → pass={pass_val}")
            if pass_val == 1:
                best_pass = 1
                break
            continue

        # 2. Fuzzy match (pakai cache)
        if key not in _fuzzy_cache:
            result = process.extractOne(
                key, all_keys,
                scorer=fuzz.token_sort_ratio,
                score_cutoff=FUZZY_THRESHOLD
            )
            _fuzzy_cache[key] = result

        result = _fuzzy_cache[key]
        if result:
            match_key, score, _ = result
            found_any = True
            pass_val  = lookup[match_key]
            orig_name = key_to_orig[match_key]
            match_log.append(f"{pub} ~~ {orig_name} (score={score:.0f}) → pass={pass_val}")
            if pass_val == 1:
                best_pass = 1
                break
        else:
            match_log.append(f"{pub} → NOT FOUND")

    if not found_any:
        return "", "; ".join(match_log)

    return str(best_pass), "; ".join(match_log)


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("Vlookup REPUTABLE dari final_result.csv (fuzzy matching)\n")

    lookup, all_keys, key_to_orig = load_final_result(FINAL_RESULT_CSV)
    if not lookup:
        print("[FATAL] Lookup table kosong.")
        return

    if not os.path.exists(SAMPLE_CSV):
        print(f"[ERROR] File tidak ditemukan: {SAMPLE_CSV}")
        return

    rows       = []
    fieldnames = []
    not_found  = []
    filled     = 0

    with open(SAMPLE_CSV, encoding="utf-8-sig") as f:
        reader     = csv.DictReader(f, delimiter=SAMPLE_DELIMITER)
        fieldnames = list(reader.fieldnames or [])
        if "REPUTABLE" not in fieldnames:
            fieldnames.append("REPUTABLE")

        for row in reader:
            raw_pub    = row.get("PUBLISHERS", "")
            publishers = parse_publishers(raw_pub)
            pass_val, match_info = get_pass(publishers, lookup, all_keys, key_to_orig)

            if pass_val == "":
                not_found.append({
                    "row_id":     row.get("ID", "?"),
                    "publishers": publishers,
                    "info":       match_info,
                })
            else:
                filled += 1

            row["REPUTABLE"] = pass_val
            rows.append(row)

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames,
                                delimiter=SAMPLE_DELIMITER, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSelesai!")
    print(f"  Total baris          : {len(rows)}")
    print(f"  REPUTABLE terisi     : {filled}")
    print(f"  Tidak ditemukan      : {len(not_found)}")

    if not_found:
        print(f"\n  Publisher tidak ditemukan (meski fuzzy):")
        for item in not_found[:30]:
            print(f"    ID {item['row_id']}: {item['publishers']}")
        if len(not_found) > 30:
            print(f"    ... dan {len(not_found) - 30} lainnya")

    print(f"\n✅ Disimpan ke: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()