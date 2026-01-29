import os
import pandas as pd
from tqdm import tqdm

# ==========================
# CONFIG
# ==========================
INPUT_DIR = "output_with_metacritic"
OUTPUT_DIR = "output_csv_merged"
os.makedirs(OUTPUT_DIR, exist_ok=True)

OUTPUT_FILENAME = "gamalytic_complete_with_metacritic.csv"

# ==========================
# MERGE CSV FILES
# ==========================
def merge_csv_files():
    print("🔍 Scanning for chunk files...\n")
    
    # Find all chunk CSV files
    chunk_files = []
    for f in os.listdir(INPUT_DIR):
        if f.startswith('gamalytic_chunk_') and f.endswith('_with_meta.csv'):
            chunk_files.append(f)
    
    if not chunk_files:
        print(f"❌ No chunk files found in '{INPUT_DIR}' directory!")
        return
    
    # Sort by chunk number
    chunk_files.sort(key=lambda x: int(x.split('_')[2]))
    
    print(f"📂 Found {len(chunk_files)} chunk files:")
    for f in chunk_files:
        print(f"   - {f}")
    print()
    
    # Read and merge all chunks
    dfs = []
    total_rows = 0
    
    print("📖 Reading chunk files...\n")
    for chunk_file in tqdm(chunk_files, desc="Loading chunks"):
        file_path = os.path.join(INPUT_DIR, chunk_file)
        df = pd.read_csv(file_path)
        dfs.append(df)
        total_rows += len(df)
        print(f"   ✓ {chunk_file}: {len(df):,} rows")
    
    print(f"\n🔗 Merging {len(dfs)} DataFrames...")
    merged_df = pd.concat(dfs, ignore_index=True)
    
    # Save merged file
    output_path = os.path.join(OUTPUT_DIR, OUTPUT_FILENAME)
    print(f"💾 Saving merged file to: {output_path}")
    merged_df.to_csv(output_path, index=False)
    
    # Statistics
    print("\n" + "="*60)
    print("✅ MERGE COMPLETE!")
    print("="*60)
    print(f"📊 Total rows merged: {len(merged_df):,}")
    print(f"📋 Total columns: {len(merged_df.columns)}")
    print(f"📁 Output file: {output_path}")
    print(f"💿 File size: {os.path.getsize(output_path) / (1024*1024):.2f} MB")
    
    # Show column names
    print(f"\n📝 Columns in merged file:")
    for i, col in enumerate(merged_df.columns, 1):
        print(f"   {i:2d}. {col}")
    
    # Show sample stats
    print(f"\n📈 Metacritic Stats:")
    if 'metascore' in merged_df.columns:
        metascore_count = merged_df['metascore'].notna().sum()
        print(f"   • Games with Metascore: {metascore_count:,} ({metascore_count/len(merged_df)*100:.1f}%)")
        if metascore_count > 0:
            print(f"   • Average Metascore: {merged_df['metascore'].mean():.1f}")
            print(f"   • Median Metascore: {merged_df['metascore'].median():.0f}")
            print(f"   • Min Metascore: {merged_df['metascore'].min():.0f}")
            print(f"   • Max Metascore: {merged_df['metascore'].max():.0f}")
    
    if 'critic_reviews' in merged_df.columns:
        critic_count = merged_df['critic_reviews'].notna().sum()
        print(f"   • Games with Critic Reviews: {critic_count:,} ({critic_count/len(merged_df)*100:.1f}%)")
        if critic_count > 0:
            print(f"   • Total Critic Reviews: {merged_df['critic_reviews'].sum():.0f}")
            print(f"   • Average Reviews per Game: {merged_df['critic_reviews'].mean():.1f}")
    
    print("\n🎉 Done! Your complete dataset is ready.")
    print(f"📂 Location: {OUTPUT_DIR}/{OUTPUT_FILENAME}\n")

# ==========================
# ENTRYPOINT
# ==========================
if __name__ == "__main__":
    merge_csv_files()