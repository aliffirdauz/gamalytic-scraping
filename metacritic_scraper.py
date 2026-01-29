import asyncio
import httpx
import os
import re
import orjson
import pandas as pd
from tqdm import tqdm
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential
from urllib.parse import quote

# ==========================
# CONFIG
# ==========================
INPUT_DIR = "output"
OUTPUT_DIR = "output_with_metacritic"
os.makedirs(OUTPUT_DIR, exist_ok=True)

PARALLEL_REQUESTS = 5  # Jangan terlalu banyak biar ga kena rate limit
REQUEST_DELAY = 0.5  # Delay antar request dalam detik

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://www.metacritic.com/",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

# ==========================
# URL GENERATOR
# ==========================
def game_name_to_url(name: str) -> str:
    """Convert game name to Metacritic URL slug"""
    # Remove special characters and convert to lowercase
    slug = re.sub(r'[^\w\s-]', '', name.lower())
    # Replace spaces with hyphens
    slug = re.sub(r'[-\s]+', '-', slug)
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    return f"https://www.metacritic.com/game/{slug}/"

# ==========================
# SCRAPER WITH RETRY
# ==========================
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=5),
)
async def scrape_metacritic(client, game_name: str):
    """Scrape metascore and critic reviews from Metacritic"""
    url = game_name_to_url(game_name)
    
    try:
        await asyncio.sleep(REQUEST_DELAY)  # Rate limiting
        
        response = await client.get(url, headers=HEADERS, follow_redirects=True)
        
        if response.status_code == 404:
            return {"metascore": None, "critic_reviews": None, "url": url, "status": "not_found"}
        
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract Metascore
        metascore = None
        metascore_elem = soup.select_one('div.c-productScoreInfo_scoreNumber span')
        if metascore_elem:
            try:
                metascore = int(metascore_elem.text.strip())
            except ValueError:
                metascore = None
        
        # Extract Critic Reviews count
        critic_reviews = None
        critic_elem = soup.select_one('span.c-productScoreInfo_reviewsTotal a span')
        if critic_elem:
            text = critic_elem.text.strip()
            # Extract number from "Based on 86 Critic Reviews"
            match = re.search(r'(\d+)', text)
            if match:
                critic_reviews = int(match.group(1))
        
        return {
            "metascore": metascore,
            "critic_reviews": critic_reviews,
            "url": url,
            "status": "success"
        }
        
    except httpx.HTTPStatusError as e:
        return {"metascore": None, "critic_reviews": None, "url": url, "status": f"error_{e.response.status_code}"}
    except Exception as e:
        return {"metascore": None, "critic_reviews": None, "url": url, "status": f"error_{str(e)[:50]}"}

# ==========================
# PROCESS CHUNK
# ==========================
async def process_chunk(chunk_file: str):
    """Process a single chunk file"""
    print(f"\n📂 Processing {chunk_file}...")
    
    # Read chunk
    if chunk_file.endswith('.csv'):
        df = pd.read_csv(os.path.join(INPUT_DIR, chunk_file))
    elif chunk_file.endswith('.parquet'):
        df = pd.read_parquet(os.path.join(INPUT_DIR, chunk_file))
    else:
        print(f"⚠️  Unsupported file format: {chunk_file}")
        return
    
    # Initialize new columns
    df['metascore'] = None
    df['critic_reviews'] = None
    df['metacritic_url'] = None
    df['metacritic_status'] = None
    
    total_games = len(df)
    print(f"🎮 Total games in chunk: {total_games}")
    
    async with httpx.AsyncClient(timeout=30) as client:
        # Process in batches
        for i in tqdm(range(0, total_games, PARALLEL_REQUESTS), desc=f"Scraping {chunk_file}"):
            batch_indices = range(i, min(i + PARALLEL_REQUESTS, total_games))
            tasks = []
            
            for idx in batch_indices:
                game_name = df.iloc[idx]['name']
                tasks.append(scrape_metacritic(client, game_name))
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Update dataframe
            for idx, result in zip(batch_indices, results):
                if isinstance(result, Exception):
                    print(f"❌ Error for '{df.iloc[idx]['name']}': {result}")
                    continue
                
                df.at[idx, 'metascore'] = result['metascore']
                df.at[idx, 'critic_reviews'] = result['critic_reviews']
                df.at[idx, 'metacritic_url'] = result['url']
                df.at[idx, 'metacritic_status'] = result['status']
    
    # Save updated files
    base_name = chunk_file.replace('.csv', '').replace('.parquet', '').replace('.ndjson', '')
    
    # Save CSV
    csv_path = os.path.join(OUTPUT_DIR, f"{base_name}_with_meta.csv")
    df.to_csv(csv_path, index=False)
    
    # Save Parquet
    parquet_path = os.path.join(OUTPUT_DIR, f"{base_name}_with_meta.parquet")
    df.to_parquet(parquet_path)
    
    # Save NDJSON
    ndjson_path = os.path.join(OUTPUT_DIR, f"{base_name}_with_meta.ndjson")
    with open(ndjson_path, 'wb') as f:
        for _, row in df.iterrows():
            f.write(orjson.dumps(row.to_dict()))
            f.write(b'\n')
    
    # Stats
    success_count = (df['metacritic_status'] == 'success').sum()
    not_found_count = (df['metacritic_status'] == 'not_found').sum()
    
    print(f"✅ {base_name} complete!")
    print(f"   📊 Success: {success_count}/{total_games}")
    print(f"   ⚠️  Not found: {not_found_count}/{total_games}")
    print(f"   💾 Saved to: {OUTPUT_DIR}/")

# ==========================
# MAIN
# ==========================
async def main():
    # Find all chunk files
    chunk_files = []
    for f in os.listdir(INPUT_DIR):
        if f.startswith('gamalytic_chunk_') and f.endswith('.csv'):
            chunk_files.append(f)
    
    chunk_files.sort()  # Sort by chunk number
    
    if not chunk_files:
        print("❌ No chunk files found in 'output' directory!")
        return
    
    print(f"🔍 Found {len(chunk_files)} chunk files:")
    for f in chunk_files:
        print(f"   - {f}")
    
    # Process each chunk
    for chunk_file in chunk_files:
        await process_chunk(chunk_file)
    
    print("\n🎉 All chunks processed successfully!")
    print(f"📁 Output saved to: {OUTPUT_DIR}/")

# ==========================
# ENTRYPOINT
# ==========================
if __name__ == "__main__":
    asyncio.run(main())