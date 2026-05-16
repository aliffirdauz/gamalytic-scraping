"""
Build Final Result
Baca gamalytic_publishers.csv + publishers_detail/*.csv
→ hitung syarat pass → simpan final_result.csv

Cara pakai:
    python build_final_result.py

Syarat pass (butuh ≥2 dari 3):
    1. totalRevenue > 500,000,000
    2. Minimal 5 game dengan copiesSold > 500,000
    3. Rata-rata reviewScore semua game (yang sudah rilis) >= 75
"""

import csv
import os

# ══════════════════════════════════════════════════════════════════════════════
#  KONFIGURASI
# ══════════════════════════════════════════════════════════════════════════════

INPUT_CSV    = "gamalytic_publishers.csv"
DETAIL_DIR   = "publishers_detail"
OUTPUT_CSV   = "final_result.csv"

# Filter (harus sama dengan scrape_publisher_detail.py)
MIN_TOTAL_REVENUE   = 1
MIN_NUMBER_OF_GAMES = 5

# Threshold syarat pass
THRESHOLD_REVENUE       = 500_000_000   # syarat 1
THRESHOLD_COPIES_SOLD   = 500_000       # syarat 2: per game
THRESHOLD_GAMES_COUNT   = 5             # syarat 2: minimal N game
THRESHOLD_REVIEW_SCORE  = 75            # syarat 3

# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def read_detail(publisher_id: str) -> list[dict]:
    """Baca file CSV detail publisher. Return list of game dicts."""
    path = os.path.join(DETAIL_DIR, f"{publisher_id}.csv")
    if not os.path.exists(path):
        return []
    games = []
    with open(path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            games.append(row)
    return games


def compute_metrics(games: list[dict]) -> tuple[int, float]:
    """
    Hitung:
    - total_copies_sold : total copiesSold semua game
    - avg_review_score  : rata-rata reviewScore game yang sudah rilis (unreleased != 'True')
    """
    total_copies = 0
    review_scores = []

    for g in games:
        # copiesSold
        try:
            copies = int(float(g.get("copiesSold") or 0))
        except (ValueError, TypeError):
            copies = 0
        total_copies += copies

        # reviewScore — hanya game yang sudah rilis
        unreleased = str(g.get("unreleased", "False")).strip().lower()
        if unreleased not in ("true", "1"):
            try:
                score = float(g.get("reviewScore") or 0)
                if score > 0:
                    review_scores.append(score)
            except (ValueError, TypeError):
                pass

    avg_review = sum(review_scores) / len(review_scores) if review_scores else 0.0
    return total_copies, avg_review


def count_games_above_copies(games: list[dict], threshold: int) -> int:
    """Hitung jumlah game yang copiesSold > threshold."""
    count = 0
    for g in games:
        try:
            copies = int(float(g.get("copiesSold") or 0))
        except (ValueError, TypeError):
            copies = 0
        if copies > threshold:
            count += 1
    return count


def evaluate_pass(total_revenue: float, games: list[dict]) -> tuple[int, int, int, int]:
    """
    Return (pass_flag, syarat1, syarat2, syarat3)
    pass_flag = 1 jika memenuhi >= 2 dari 3 syarat
    """
    s1 = 1 if total_revenue > THRESHOLD_REVENUE else 0

    games_above = count_games_above_copies(games, THRESHOLD_COPIES_SOLD)
    s2 = 1 if games_above >= THRESHOLD_GAMES_COUNT else 0

    _, avg_review = compute_metrics(games)
    s3 = 1 if avg_review >= THRESHOLD_REVIEW_SCORE else 0

    pass_flag = 1 if (s1 + s2 + s3) >= 2 else 0
    return pass_flag, s1, s2, s3

# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    # Baca semua publisher dari CSV utama
    publishers = []
    with open(INPUT_CSV, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                total_revenue   = float(row.get("totalRevenue") or 0)
                number_of_games = int(row.get("numberOfGames") or 0)
            except ValueError:
                total_revenue, number_of_games = 0, 0

            publishers.append({
                "id":             row.get("id", "").strip(),
                "name":           row.get("name", "").strip(),
                "totalRevenue":   total_revenue,
                "numberOfGames":  number_of_games,
                "passes_filter":  total_revenue > MIN_TOTAL_REVENUE and number_of_games >= MIN_NUMBER_OF_GAMES,
            })

    print(f"Total publisher : {len(publishers)}")

    results      = []
    pass_count   = 0
    no_detail    = 0
    not_filtered = 0

    for pub in publishers:
        pub_id = pub["id"]
        name   = pub["name"]
        rev    = pub["totalRevenue"]

        if not pub["passes_filter"]:
            # Tidak lolos filter → langsung pass = 0
            not_filtered += 1
            results.append({
                "publisher_name": name,
                "totalRevenue":   int(rev),
                "copiesSold":     "",
                "reviewScore":    "",
                "pass":           0,
            })
            continue

        # Baca detail
        games = read_detail(pub_id)

        if not games:
            no_detail += 1
            results.append({
                "publisher_name": name,
                "totalRevenue":   int(rev),
                "copiesSold":     "",
                "reviewScore":    "",
                "pass":           0,
            })
            continue

        total_copies, avg_review = compute_metrics(games)
        pass_flag, s1, s2, s3   = evaluate_pass(rev, games)

        if pass_flag:
            pass_count += 1

        results.append({
            "publisher_name": name,
            "totalRevenue":   int(rev),
            "copiesSold":     total_copies,
            "reviewScore":    round(avg_review, 2),
            "pass":           pass_flag,
        })

    # Tulis output
    fieldnames = ["publisher_name", "totalRevenue", "copiesSold", "reviewScore", "pass"]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nSelesai!")
    print(f"  Total publisher diproses : {len(results)}")
    print(f"  Tidak lolos filter       : {not_filtered}")
    print(f"  Tidak ada file detail    : {no_detail}")
    print(f"  pass = 1                 : {pass_count}")
    print(f"  pass = 0                 : {len(results) - pass_count}")
    print(f"\n✅ Disimpan ke: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()