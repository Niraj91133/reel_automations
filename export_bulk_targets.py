import csv
import subprocess

rows = [
    [
        'Sr No',
        'Niche / Category',
        'Target Sector & Decision Maker',
        'Top Geographic Hubs',
        'Exact Search Query (Paste in Google to get Direct Profiles)',
        'Why They Need 30 Reels/Day Bulk Engine',
        'Custom High-Converting LinkedIn Note (Copy-Paste)',
        'Target Retainer ($/month)'
    ],
    [
        '1',
        'Web3 & Memecoin Projects',
        'Token Founders, Head of Growth, Community Leads',
        'US, Dubai, Singapore',
        'site:linkedin.com/in ("Head of Growth" OR "Founder") AND ("Web3" OR "Crypto" OR "Memecoin" OR "DeFi") AND ("Dubai" OR "United States")',
        'Paid ads are strictly banned on Meta & Google. Their only growth hack is algorithmic flooding across multiple accounts to pump hype & airdrop volume.',
        'Hey {{Name}}, saw your momentum with {{Project}}. Given Meta ad restrictions on Web3, we built an engine that pumps 30 branded viral market reels + 20 stories daily on autopilot with auto-airdrop DM triggers. Open to seeing a 10s preview?',
        '$800 - $1,500'
    ],
    [
        '2',
        'Creator & OFM Growth Agencies',
        'Agency Founders, Growth Directors, Mother-Slave Network Leads',
        'Miami, Los Angeles, London',
        'site:linkedin.com/in ("Founder" OR "CEO") AND ("Creator Agency" OR "Digital Talent Management" OR "OFM") AND ("Miami" OR "London" OR "Los Angeles")',
        'They run 10 to 30 lifestyle & aesthetic funnel pages per model. Manual editor costs exceed $3,000/mo. They need robot scale to flood the explore page.',
        'Hey {{Name}}, love what you guys are scaling at {{Agency}}. We deploy 24/7 automated mother-slave lifestyle reels (30 reels + 20 stories daily per account) completely hands-free with 0 manual editing. Would love to share our architecture if curious.',
        '$1,200 - $2,500'
    ],
    [
        '3',
        'AI Tools & B2B SaaS Startups',
        'SaaS Founders, Head of Organic Growth, Product Marketers',
        'San Francisco, Austin, New York',
        'site:linkedin.com/in ("Founder" OR "Head of Growth") AND ("AI Tool" OR "SaaS" OR "Generative AI") AND ("United States")',
        'Paid customer acquisition cost is unsustainably high. They desperately need organic tech-hack pages that auto-DM "Comment TOOL" directly to free trial signups.',
        'Hey {{Name}}, congrats on building {{Tool}}. We run automated faceless tech-hack theme pages that curate viral AI use-cases, brand them, and auto-DM "Comment AI" leads directly to your sign-up link on autopilot. Happy to send a quick workflow demo?',
        '$600 - $1,200'
    ],
    [
        '4',
        'Theme Page Brokers & Flippers',
        'Digital Asset Investors, Instagram Page Flippers, Media Network Leads',
        'US, UK, Canada',
        'site:linkedin.com/in ("Digital Asset Investor" OR "Media Publisher" OR "Theme Page" OR "Content Network") AND ("United States" OR "United Kingdom")',
        'Need to scale 5 to 10 pages from 0 to 100k fast via sheer volume (30 slots/day) to flip them on Fameswap/escrow for $2,000 to $10,000 per page.',
        'Hey {{Name}}, noticed you scale digital media assets. We built a zero-touch pipeline that pre-bakes 180 reels overnight and automates 30 multi-slot posts + 20 stories daily with anti-ban circuit breakers. Open to exploring a bulk license?',
        '$500 - $1,000'
    ],
    [
        '5',
        'Amazon US & TikTok Shop Affiliates',
        'Super-Affiliates, E-commerce Growth Hackers, Dropshipping Leads',
        'US, UK, Australia',
        'site:linkedin.com/in ("Affiliate Marketer" OR "E-commerce Growth" OR "Amazon Associate" OR "TikTok Shop") AND ("United States")',
        'Amazon affiliate commissions require hundreds of product reels with auto "Comment LINK" DM triggers to achieve $5,000+/mo in revenue.',
        'Hey {{Name}}, saw your work in e-com affiliate scaling. We automated a 24/7 Amazon Finds curation pipeline: it auto-hunts top 25k+ view gadgets, brands them, and auto-DMs your affiliate tag to commenters. Worth a 2-min peek?',
        '$400 - $800'
    ],
    [
        '6',
        'High-Volume Real Estate Mega-Teams',
        'Brokerage Owners, Mega-Team Leads (Top 1% Producers)',
        'Florida, Texas, California',
        'site:linkedin.com/in ("Broker Owner" OR "Real Estate Team Lead" OR "Managing Broker") AND ("Miami" OR "Dallas" OR "Los Angeles")',
        'Need constant local brand omnipresence (walkthroughs + market stats) across multiple team accounts without hiring an in-house production team.',
        'Hey {{Name}}, noticed your listings across {{City}}. We help high-producing teams dominate local reach by auto-packaging property clips with 5-sec zoom hooks and 15 daily story spotlights on autopilot. Open to a 10s custom sample for your team?',
        '$500 - $1,000'
    ],
    [
        '7',
        'Crypto & Forex Trading Communities',
        'Trading Educators, Discord VIP Owners, Prop Firm Marketers',
        'Dubai, London, US',
        'site:linkedin.com/in ("Founder" OR "Community Manager") AND ("Prop Firm" OR "Forex Trading" OR "Trading Education") AND ("Dubai" OR "London")',
        'Need 24/7 educational chart reels with strict CFTC/SEBI safe disclaimers that funnel "Comment TRADE" DMs straight into their VIP Discord / Telegram.',
        'Hey {{Name}}, impressive community at {{Brand}}. We automate 24/7 compliant chart analysis reels with custom hook pills & auto "Comment TRADE" DMs that drive warm retail traders straight into your VIP Discord. Care to see how it works?',
        '$600 - $1,200'
    ],
    [
        '8',
        'Short-Form Repurposing Agencies',
        'Founders of Content Repurposing & Video Distribution Agencies',
        'US, Canada, UK',
        'site:linkedin.com/in ("Founder" OR "CEO") AND ("Content Repurposing" OR "Short Form Agency" OR "Podcast Repurposing") AND ("United States")',
        'They sell volume distribution to podcasters but are choked by hiring manual editors; need a 24/7 backend robot to boost margins from 30% to 80%.',
        'Hey {{Name}}, big fan of how {{Agency}} repurposes content. We offer a white-label GPU pipeline that pre-bakes 180 branded 9:16 reels overnight with auto-first comments and stories, cutting your editor overhead by 70%. Up for a quick demo?',
        '$1,000 - $2,000'
    ]
]

csv_file = 'high_volume_targets.csv'
with open(csv_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(rows)
print('CSV written successfully.')
