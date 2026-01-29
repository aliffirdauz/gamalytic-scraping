import asyncio
import httpx

API_URL = "https://api.gamalytic.com/steam-games/list"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    "Origin": "https://gamalytic.com",
    "Referer": "https://gamalytic.com/",
}

async def test_api():
    params = {
        "limit": 10,
        "offset": 0,
        "first_release_date_min": 1577836800000,  # 2020-01-01
        "first_release_date_max": 1767225600000,  # sampai 31 Des 2025
        "release_status": "released",
    }
    
    async with httpx.AsyncClient(timeout=30) as client:
        print("🔍 Testing API...")
        r = await client.get(API_URL, params=params, headers=HEADERS)
        
        print(f"Status: {r.status_code}")
        print(f"Headers: {dict(r.headers)}\n")
        
        response = r.json()
        print(f"Response keys: {list(response.keys())}")
        print(f"\nFull response:\n{response}")

if __name__ == "__main__":
    asyncio.run(test_api())