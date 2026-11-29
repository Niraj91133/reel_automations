import csv

# 1. Master Tab: "All_Leads_Master" (Combines Verified Decision Makers + 100 Bulk Global Leads + Starter Agency Leads)
all_leads = []

# Header
header = [
    'Sr No',
    'Lead / Company Name',
    'Exact LinkedIn URL',
    'Type of Lead',
    'Decision Maker / Target Role',
    'Niche / Industry',
    'Country / Region',
    'Why They Need 30 Reels/Day Bulk Engine',
    'Custom LinkedIn Connection Note (Ready to Send)',
    'Deal Potential / Retainer'
]

# Section A: Direct Decision Makers (Founders with Personal Profiles)
direct_founders = [
    ("Jake Jorgovan", "https://www.linkedin.com/in/jakejorgovan", "Personal Profile", "Founder & CEO (Content Allies)", "Enterprise Podcast Repurposing Agency", "United States", "Cuts manual editor overhead by 70% with 24/7 overnight 30 reels + 20 stories engine", "Hey Jake, big fan of Content Allies. We built a zero-touch GPU pipeline that auto-cuts longform episodes into 30 branded 9:16 reels + 20 daily story spotlights overnight with auto-first comments. Cuts manual editor overhead by 70%. Open to a 10s custom preview?", "$1,500/mo"),
    ("Hani Mourra", "https://www.linkedin.com/in/hanimourra", "Personal Profile", "Founder & CEO (Repurpose.io)", "Content Automation & Syndication SaaS", "Toronto, Canada", "Overnight reels curation & studio-frame rendering engine with 5-layer Meta compliance", "Hey Hani, love what you have built with Repurpose.io. We run an automated overnight reels curation & studio-frame rendering engine with 5-layer Meta compliance. Would love to share our architecture if you ever explore bulk syndication partnerships.", "$1,000/mo"),
    ("Augie Johnston", "https://www.linkedin.com/in/augiejohnston", "Personal Profile", "Founder (Vidchops)", "High-Volume Video Editing Agency", "United States", "Pre-bakes 180 branded 9:16 reels overnight with circular zoom hooks & auto-comment DM triggers", "Hey Augie, respect your scale with Vidchops. We engineered an automated reel factory that pre-bakes 180 branded 9:16 reels overnight with circular zoom hooks & auto-comment DM triggers. Would love to see if this can streamline your short-form fulfillment.", "$1,200/mo"),
    ("Justin Tan", "https://www.linkedin.com/in/justintanhusky", "Personal Profile", "Founder (Video Husky)", "Unlimited Video Editing for Creators", "United States / Global", "Renders studio-quality 1080x1920 reels at 5x GPU speed with automated Story reach boosters", "Hey Justin, love what Video Husky has built for creators. We built a high-throughput video engine that renders studio-quality 1080x1920 reels at 5x GPU speed with automated Story reach boosters. Up for a quick 2-min demo of the pipeline?", "$1,200/mo"),
    ("Amy Woods", "https://www.linkedin.com/in/amywoods2", "Personal Profile", "Founder & CEO (Content 10x)", "Pioneer Content Repurposing Agency", "United Kingdom", "Autonomous pipeline turning raw feeds into 20-30 branded reels + daily story spotlights", "Hey Amy, huge fan of your book and Content 10x podcast. We developed an autonomous pipeline that turns raw feeds into 20-30 branded reels + daily story spotlights with full Meta Graph API pacing. Would love to connect and share notes on content automation.", "$1,500/mo"),
    ("Shaina Weisinger", "https://www.linkedin.com/in/shainaweisinger", "Personal Profile", "Founder (Repurpose House)", "Content Repurposing & Video Scaling", "United States", "24/7 autonomous reel & story engine that eliminates human bottleneck for creators", "Hey Shaina, loved your journey scaling Repurpose House. We engineered a 24/7 autonomous reel & story engine that eliminates human bottleneck for high-volume creator distribution. Would love to connect and get your perspective on our automation stack.", "Advisory / Network"),
    ("Young Zhao", "https://www.linkedin.com/in/young-zhao-opus", "Personal Profile", "Co-Founder & CEO (Opus Clip)", "Viral AI Video Clipping Platform", "San Francisco, CA", "Wraps viral AI clips into branded 9:16 templates & dispatches across 30 daily slots with DM triggers", "Hey Young, congrats on Opus Clip scale. We built an end-to-end publishing & compliance wrapper that takes viral clips, wraps them into branded 9:16 templates, and dispatches them across 30 daily slots with automated DM lead triggers. Great to connect!", "Ecosystem Partner"),
    ("Oren Kandel", "https://www.linkedin.com/in/oren-kandel-munch", "Personal Profile", "Co-Founder & CEO (Munch Studio)", "AI Video Repurposing SaaS", "Tel Aviv / US", "Couples viral content extraction with Meta Iron Shield compliance and 20 daily stories", "Hey Oren, love what Munch is doing in AI video ROI. We built a 24x7 autonomous pipeline that couples viral content extraction with Meta Iron Shield compliance and 20 daily story reach boosters. Would love to connect with fellow video innovators.", "Ecosystem Partner")
]

# Section B: 100 Bulk Global Companies
from export_100_leads import raw_leads

count = 1
for item in direct_founders:
    all_leads.append([
        str(count),
        item[0],
        item[1],
        item[2],
        item[3],
        item[4],
        item[5],
        item[6],
        item[7],
        item[8]
    ])
    count += 1

for item in raw_leads:
    all_leads.append([
        str(count),
        item[0], # Company
        item[1], # URL
        "Company Page",
        item[2], # Role
        item[3], # Category
        item[4], # Country
        item[5], # Why need
        item[6], # Custom note
        "$500 - $1,500/mo"
    ])
    count += 1

with open('all_leads_master.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(header)
    writer.writerows(all_leads)

print(f"Master Leads CSV created with {len(all_leads)} leads.")
