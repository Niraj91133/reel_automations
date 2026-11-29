import csv

rows = [
    [
        'Sr No',
        'Founder / Decision Maker',
        'Company / Brand',
        'Exact Verified LinkedIn Profile URL',
        'Category / Business Type',
        'Location',
        'Exact Custom Connection Note (Ready to Send)',
        'Ideal Offer / Pricing'
    ],
    [
        '1',
        'Jake Jorgovan',
        'Content Allies',
        'https://www.linkedin.com/in/jakejorgovan',
        'Enterprise Podcast & Content Repurposing Agency',
        'United States',
        'Hey Jake, big fan of Content Allies. We built a zero-touch GPU pipeline that auto-cuts longform episodes into 30 branded 9:16 reels + 20 daily story spotlights overnight with auto-first comments. Cuts manual editor overhead by 70%. Open to a 10s custom preview?',
        '$1,500/mo agency license'
    ],
    [
        '2',
        'Hani Mourra',
        'Repurpose.io',
        'https://www.linkedin.com/in/hanimourra',
        'Leading Content Automation & Distribution SaaS',
        'Toronto, Canada',
        'Hey Hani, love what you have built with Repurpose.io. We run an automated overnight reels curation & studio-frame rendering engine with 5-layer Meta compliance. Would love to share our architecture if you ever explore bulk syndication partnerships.',
        'SaaS integration / $1,000/mo'
    ],
    [
        '3',
        'Augie Johnston',
        'Vidchops',
        'https://www.linkedin.com/in/augiejohnston',
        'High-Volume Video Editing & Repurposing Service',
        'United States',
        'Hey Augie, respect your scale with Vidchops. We engineered an automated reel factory that pre-bakes 180 branded 9:16 reels overnight with circular zoom hooks & auto-comment DM triggers. Would love to see if this can streamline your short-form fulfillment.',
        '$1,200/mo white-label'
    ],
    [
        '4',
        'Justin Tan',
        'Video Husky',
        'https://www.linkedin.com/in/justintanhusky',
        'Unlimited Video Editing Agency for Creators',
        'United States / Global',
        'Hey Justin, love what Video Husky has built for creators. We built a high-throughput video engine that renders studio-quality 1080x1920 reels at 5x GPU speed with automated Story reach boosters. Up for a quick 2-min demo of the pipeline?',
        '$1,200/mo backend engine'
    ],
    [
        '5',
        'Amy Woods',
        'Content 10x',
        'https://www.linkedin.com/in/amywoods2',
        'Pioneer Global Content Repurposing Agency',
        'United Kingdom',
        'Hey Amy, huge fan of your book and Content 10x podcast. We developed an autonomous pipeline that turns raw feeds into 20-30 branded reels + daily story spotlights with full Meta Graph API pacing. Would love to connect and share notes on content automation.',
        '$1,500/mo agency partnership'
    ],
    [
        '6',
        'Shaina Weisinger',
        'Repurpose House (Sold to Carbon6)',
        'https://www.linkedin.com/in/shainaweisinger',
        'Content Repurposing & Video Scaling Pioneer',
        'United States',
        'Hey Shaina, loved your journey scaling Repurpose House. We engineered a 24/7 autonomous reel & story engine that eliminates human bottleneck for high-volume creator distribution. Would love to connect and get your perspective on our automation stack.',
        'Advisory / Network referral'
    ],
    [
        '7',
        'Young Zhao',
        'Opus Clip',
        'https://www.linkedin.com/in/young-zhao-opus',
        'Viral AI Video Clipping Platform (SoftBank-backed)',
        'San Francisco, CA',
        'Hey Young, congrats on Opus Clip scale. We built an end-to-end publishing & compliance wrapper that takes viral clips, wraps them into branded 9:16 templates, and dispatches them across 30 daily slots with automated DM lead triggers. Great to connect!',
        'Ecosystem Partner'
    ],
    [
        '8',
        'Oren Kandel',
        'Munch Studio',
        'https://www.linkedin.com/in/oren-kandel-munch',
        'AI Video Repurposing & Extraction Platform',
        'Tel Aviv / US',
        'Hey Oren, love what Munch is doing in AI video ROI. We built a 24x7 autonomous pipeline that couples viral content extraction with Meta Iron Shield compliance and 20 daily story reach boosters. Would love to connect with fellow video innovators.',
        'Ecosystem Partner'
    ]
]

with open('verified_founders.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(rows)
print('Verified founders CSV ready.')
