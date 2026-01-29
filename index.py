import requests
import json
import time

BASE_URL = "https://api.gamalytic.com/steam-games/list"

FIELDS = (
    "id,steamId,name,exactReleaseDate,unreleased,firstReleaseDate,"
    "earlyAccess,earlyAccessExitDate,headerUrl,copiesSold,price,revenue,"
    "avgPlaytime,reviewScore,reviews,followers,wishlists,publisherClass,"
    "publishers,developers,wishlistsAtRelease,m1saleWishlistRatio,"
    "m1revenue,m1sales,y1revenue,y1sales,"
    "revenue2015,revenue2016,revenue2017,revenue2018,revenue2019,"
    "revenue2020,revenue2021,revenue2022,revenue2023,revenue2024,revenue2025,"
    "sales2015,sales2016,sales2017,sales2018,sales2019,"
    "sales2020,sales2021,sales2022,sales2023,sales2024,sales2025"
)

HEADERS = {
    "Accept": "application/json",
    "Origin": "https://gamalytic.com",
    "Referer": "https://gamalytic.com/",
    "User-Agent": "Mozilla/5.0"
}

LIMIT = 70000
OFFSET = 0
ALL_DATA = []

while True:
    params = {
        "fields": FIELDS,
        "limit": LIMIT,
        "offset": OFFSET,
        "first_release_date_min": 1577836800000,  # 2020-01-01
        "first_release_date_max": 1767225600000,  # 2026-01-01 (exclusive → sampai 31 Des 2025)
        "release_status": "released",
    }

    res = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=30)

    if res.status_code != 200:
        print(f"❌ Failed at offset {OFFSET}: {res.status_code}")
        break

    data = res.json()

    if not data:
        print("✅ No more data. Finished.")
        break

    ALL_DATA.extend(data)
    print(f"✅ Fetched {len(data)} records | Total: {len(ALL_DATA)}")

    OFFSET += LIMIT
    time.sleep(0.3)  # anti-rate-limit, jangan greedy

# SAVE TO JSON
with open("gamalytic_games.json", "w", encoding="utf-8") as f:
    json.dump(ALL_DATA, f, ensure_ascii=False, indent=2)

print(f"\n🎉 DONE. Total records saved: {len(ALL_DATA)}")
