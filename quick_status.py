import sqlite3, os, glob
from datetime import datetime

channels = ['thestartup_street', 'healthy_diet', 'marketing_road24', 'viral_finds', 'theloan_road', 'trading_road24']
today = datetime.now().strftime('%Y-%m-%d')

print(f"============================================================")
print(f"        LIVE FLEET AUDIT: {datetime.now().strftime('%Y-%m-%d %I:%M:%S %p')} IST")
print(f"============================================================")

total_today = 0
all_recent = []

for ch in channels:
    db_path = f"databases/{ch}_history.db"
    cache_dir = f"C:/reel_cache/{ch}/tomorrow_reels"
    ready = len(glob.glob(f"{cache_dir}/*.mp4")) if os.path.exists(cache_dir) else 0
    cnt_today = 0
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM processed_reels WHERE created_at LIKE ? AND permalink LIKE 'http%'", (f"{today}%",))
        cnt_today = c.fetchone()[0]
        c.execute("SELECT shortcode, username, permalink, created_at FROM processed_reels WHERE permalink LIKE 'http%' ORDER BY created_at DESC LIMIT 5")
        for row in c.fetchall():
            all_recent.append((row[3], ch, row[1], row[2]))
        conn.close()
    total_today += cnt_today
    print(f"  {ch:20}: Posted Today = {cnt_today:2d} | Cache Ready = {ready:2d}")

print(f"------------------------------------------------------------")
print(f"  TOTAL FLEET POSTED TODAY : {total_today} REELS")
print(f"============================================================")

print("\n--- RECENT 10 POSTED REELS ACROSS FLEET ---")
all_recent.sort(key=lambda x: x[0], reverse=True)
for item in all_recent[:10]:
    print(f"  [{item[0]}] {item[1]:18} | @{item[2]:15} | {item[3]}")
