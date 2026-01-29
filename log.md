✅ MERGE COMPLETE!
==================

📊 Total rows merged: 69,430
📋 Total columns: 16
📁 Output file: output_csv_merged/gamalytic_complete_with_metacritic.csv
💿 File size: 18.77 MB

📝 Columns in merged file:
    1. id
    2. steamId
    3. name
    4. firstReleaseDate
    5. copiesSold
    6. price
    7. revenue
    8. reviewScore
    9. publisherClass
   10. publishers
   11. developers
   12. headerUrl
   13. metascore
   14. critic_reviews
   15. metacritic_url
   16. metacritic_status

📈 Metacritic Stats:
   • Games with Metascore: 2,867 (4.1%)
   • Average Metascore: 73.1
   • Median Metascore: 75
   • Min Metascore: 6
   • Max Metascore: 96
   • Games with Critic Reviews: 4,100 (5.9%)
   • Total Critic Reviews: 67321
   • Average Reviews per Game: 16.4

🎉 Done! Your complete dataset is ready.
📂 Location: output_csv_merged/gamalytic_complete_with_metacritic.csv

(.venv) mrscraper03@MacBook-Air-MrScraper Gamalytic % python filter_csv.py
📖 Reading gamalytic_complete_with_metacritic.csv...
   ✓ Total rows: 69,430

🔍 FILTER 1: Creating population.csv
   Criteria: Has metascore AND critic_reviews
   ✓ Rows after filter: 2,867
   ✓ Rows removed: 66,563
   ✓ Retention rate: 4.1%

   💾 Saved: output_result/population.csv

🔍 FILTER 2: Creating sample.csv
   Criteria: copiesSold >= 10,000 AND critic_reviews >= 4
   ✓ Rows after filter: 1,836
   ✓ Rows removed from population: 1,031
   ✓ Retention rate from population: 64.0%
   ✓ Retention rate from original: 2.6%

   💾 Saved: output_result/sample.csv

📊 SUMMARY STATISTICS
=====================

📁 Original Data:
   • Total games: 69,430
   • Columns: 16

📁 Population (population.csv):
   • Total games: 2,867
   • Games with metascore: 2,867 (100%)
   • Games with critic reviews: 2,867 (100%)
   • Average metascore: 73.1
   • Median metascore: 75
   • Average critic reviews: 18.3
   • File size: 0.81 MB

📁 Sample (sample.csv):
   • Total games: 1,836
   • Min copies sold: 10,000
   • Min critic reviews: 4
   • Average copies sold: 566,352
   • Median copies sold: 85,752
   • Average metascore: 75.3
   • Median metascore: 76
   • Average critic reviews: 23.8
   • Median critic reviews: 14
   • File size: 0.53 MB

📂 Output Location: output_result/
   • population.csv
   • sample.csv

🎉 Filtering complete!
