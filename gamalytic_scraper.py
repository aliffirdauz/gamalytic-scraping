import asyncio
import httpx
import math
import os
import orjson
import pandas as pd
from tqdm import tqdm
from tenacity import retry, stop_after_attempt, wait_exponential

# ==========================
# CONFIG
# ==========================
API_URL = "https://api.gamalytic.com/steam-games/list"

FIELDS = (
    "id,steamId,name,exactReleaseDate,firstReleaseDate,"
    "headerUrl,copiesSold,price,revenue,avgPlaytime,"
    "reviewScore,reviews,followers,wishlists,"
    "publisherClass,publishers,developers,"
    "wishlistsAtRelease,m1saleWishlistRatio,"
    "m1revenue,m1sales,y1revenue,y1sales,"
    "revenue2015,revenue2016,revenue2017,revenue2018,"
    "revenue2019,revenue2020,revenue2021,revenue2022,"
    "revenue2023,revenue2024,revenue2025,"
    "sales2015,sales2016,sales2017,sales2018,"
    "sales2019,sales2020,sales2021,sales2022,"
    "sales2023,sales2024,sales2025"
)

LIMIT = 1000
TOTAL_ESTIMATED = 69430
PARALLEL_REQUESTS = 10
CHUNK_SIZE = 10_000

FIRST_RELEASE_MIN = 1577836800000  # 2020-01-01
FIRST_RELEASE_MAX = 1767225600000  # 2026-01-01 (exclusive → sampai 31 Des 2025)

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    "Origin": "https://gamalytic.com",
    "Referer": "https://gamalytic.com/",
}

# ==========================
# HTTP FETCH WITH RETRY
# ==========================
@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=2, max=10),
)
async def fetch_page(client, page_num: int):
    params = {
        "fields": FIELDS,
        "limit": LIMIT,
        "page": page_num,  # Changed from offset to page
        "first_release_date_min": FIRST_RELEASE_MIN,
        "first_release_date_max": FIRST_RELEASE_MAX,
        "release_status": "released",
    }

    r = await client.get(API_URL, params=params, headers=HEADERS)
    r.raise_for_status()
    
    response_data = r.json()
    
    # API returns data in 'result' key
    if "result" in response_data:
        return response_data["result"]
    else:
        raise ValueError(f"Unexpected API response structure: {list(response_data.keys())}")

# ==========================
# SCRAPER CORE
# ==========================
async def scrape():
    total_pages = math.ceil(TOTAL_ESTIMATED / LIMIT)
    pages = list(range(total_pages))  # Pages start from 0
    
    print(f"📊 Total estimated records: {TOTAL_ESTIMATED}")
    print(f"📄 Total pages to scrape: {total_pages}")
    print(f"🔢 Records per page: {LIMIT}")
    print(f"⚡ Parallel requests: {PARALLEL_REQUESTS}\n")

    buffer = []
    chunk_index = 1
    record_count = 0

    async with httpx.AsyncClient(timeout=30) as client:
        pbar = tqdm(total=TOTAL_ESTIMATED, desc="Scraping games", unit="games")

        for i in range(0, len(pages), PARALLEL_REQUESTS):
            batch = pages[i : i + PARALLEL_REQUESTS]
            tasks = [fetch_page(client, page_num) for page_num in batch]

            try:
                results = await asyncio.gather(*tasks, return_exceptions=True)

                for idx, page in enumerate(results):
                    # Handle exceptions
                    if isinstance(page, Exception):
                        print(f"\n⚠️  Error at page {batch[idx]}: {page}")
                        continue
                    
                    if not page:  # Skip empty pages
                        continue
                        
                    for row in page:
                        buffer.append(row)
                        record_count += 1
                        pbar.update(1)

                        if len(buffer) >= CHUNK_SIZE:
                            dump_chunk(buffer, chunk_index)
                            buffer.clear()
                            chunk_index += 1
                            
            except Exception as e:
                print(f"\n❌ Critical error processing batch: {e}")
                continue

        # Save remaining records
        if buffer:
            dump_chunk(buffer, chunk_index)

        pbar.close()
        print(f"\n✅ Scraping complete!")
        print(f"📦 Total records scraped: {record_count}")
        print(f"💾 Total chunks saved: {chunk_index}")

# ==========================
# FILE WRITERS
# ==========================
def dump_chunk(rows, idx):
    if not rows:
        return
        
    ndjson_path = f"{OUTPUT_DIR}/gamalytic_chunk_{idx}.ndjson"
    csv_path = f"{OUTPUT_DIR}/gamalytic_chunk_{idx}.csv"
    parquet_path = f"{OUTPUT_DIR}/gamalytic_chunk_{idx}.parquet"

    try:
        # NDJSON
        with open(ndjson_path, "wb") as f:
            for r in rows:
                f.write(orjson.dumps(r))
                f.write(b"\n")

        # CSV + Parquet
        df = pd.DataFrame(rows)
        df.to_csv(csv_path, index=False)
        df.to_parquet(parquet_path)

        print(f"💾 Saved chunk {idx} ({len(rows)} rows)")
    except Exception as e:
        print(f"❌ Error saving chunk {idx}: {e}")

# ==========================
# ENTRYPOINT
# ==========================
if __name__ == "__main__":
    asyncio.run(scrape())