import os
import pandas as pd

# ==========================
# CONFIG
# ==========================
INPUT_DIR = "output_csv_merged"
INPUT_FILE = "gamalytic_complete_with_metacritic.csv"
OUTPUT_DIR = "output_result"
os.makedirs(OUTPUT_DIR, exist_ok=True)

POPULATION_FILE = "population.csv"
SAMPLE_FILE = "sample.csv"

# Filters
MIN_COPIES_SOLD = 10000
MIN_CRITIC_REVIEWS = 4

# ==========================
# FILTER DATA
# ==========================
def filter_data():
    input_path = os.path.join(INPUT_DIR, INPUT_FILE)
    
    if not os.path.exists(input_path):
        print(f"❌ File not found: {input_path}")
        return
    
    print(f"📖 Reading {INPUT_FILE}...")
    df = pd.read_csv(input_path)
    print(f"   ✓ Total rows: {len(df):,}\n")
    
    # ==========================
    # FILTER 1: POPULATION
    # ==========================
    print("🔍 FILTER 1: Creating population.csv")
    print("   Criteria: Has metascore AND critic_reviews")
    
    population_df = df[
        df['metascore'].notna() & 
        df['critic_reviews'].notna()
    ].copy()
    
    print(f"   ✓ Rows after filter: {len(population_df):,}")
    print(f"   ✓ Rows removed: {len(df) - len(population_df):,}")
    print(f"   ✓ Retention rate: {len(population_df)/len(df)*100:.1f}%\n")
    
    # Save population.csv
    population_path = os.path.join(OUTPUT_DIR, POPULATION_FILE)
    population_df.to_csv(population_path, index=False)
    print(f"   💾 Saved: {population_path}\n")
    
    # ==========================
    # FILTER 2: SAMPLE
    # ==========================
    print("🔍 FILTER 2: Creating sample.csv")
    print(f"   Criteria: copiesSold >= {MIN_COPIES_SOLD:,} AND critic_reviews >= {MIN_CRITIC_REVIEWS}")
    
    sample_df = population_df[
        (population_df['copiesSold'] >= MIN_COPIES_SOLD) & 
        (population_df['critic_reviews'] >= MIN_CRITIC_REVIEWS)
    ].copy()
    
    print(f"   ✓ Rows after filter: {len(sample_df):,}")
    print(f"   ✓ Rows removed from population: {len(population_df) - len(sample_df):,}")
    print(f"   ✓ Retention rate from population: {len(sample_df)/len(population_df)*100:.1f}%")
    print(f"   ✓ Retention rate from original: {len(sample_df)/len(df)*100:.1f}%\n")
    
    # Save sample.csv
    sample_path = os.path.join(OUTPUT_DIR, SAMPLE_FILE)
    sample_df.to_csv(sample_path, index=False)
    print(f"   💾 Saved: {sample_path}\n")
    
    # ==========================
    # SUMMARY STATISTICS
    # ==========================
    print("="*70)
    print("📊 SUMMARY STATISTICS")
    print("="*70)
    
    print(f"\n📁 Original Data:")
    print(f"   • Total games: {len(df):,}")
    print(f"   • Columns: {len(df.columns)}")
    
    print(f"\n📁 Population (population.csv):")
    print(f"   • Total games: {len(population_df):,}")
    print(f"   • Games with metascore: {population_df['metascore'].notna().sum():,} (100%)")
    print(f"   • Games with critic reviews: {population_df['critic_reviews'].notna().sum():,} (100%)")
    if len(population_df) > 0:
        print(f"   • Average metascore: {population_df['metascore'].mean():.1f}")
        print(f"   • Median metascore: {population_df['metascore'].median():.0f}")
        print(f"   • Average critic reviews: {population_df['critic_reviews'].mean():.1f}")
        print(f"   • File size: {os.path.getsize(population_path) / (1024*1024):.2f} MB")
    
    print(f"\n📁 Sample (sample.csv):")
    print(f"   • Total games: {len(sample_df):,}")
    print(f"   • Min copies sold: {MIN_COPIES_SOLD:,}")
    print(f"   • Min critic reviews: {MIN_CRITIC_REVIEWS}")
    if len(sample_df) > 0:
        print(f"   • Average copies sold: {sample_df['copiesSold'].mean():,.0f}")
        print(f"   • Median copies sold: {sample_df['copiesSold'].median():,.0f}")
        print(f"   • Average metascore: {sample_df['metascore'].mean():.1f}")
        print(f"   • Median metascore: {sample_df['metascore'].median():.0f}")
        print(f"   • Average critic reviews: {sample_df['critic_reviews'].mean():.1f}")
        print(f"   • Median critic reviews: {sample_df['critic_reviews'].median():.0f}")
        print(f"   • File size: {os.path.getsize(sample_path) / (1024*1024):.2f} MB")
    
    print(f"\n📂 Output Location: {OUTPUT_DIR}/")
    print("   • population.csv")
    print("   • sample.csv")
    
    print("\n🎉 Filtering complete!\n")

# ==========================
# ENTRYPOINT
# ==========================
if __name__ == "__main__":
    filter_data()