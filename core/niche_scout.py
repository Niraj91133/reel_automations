import os
import sys
import time
import random
import sqlite3
import gc
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

COOKIE_FILE = os.path.join(BASE_DIR, "cookies/thestartup_street_cookies.txt")
if not os.path.exists(COOKIE_FILE):
    COOKIE_FILE = os.path.join(BASE_DIR, "cookies.txt")
STARTUP_THREAD_URL = "https://www.instagram.com/direct/t/101996904536119/"

NICHE_DISCOVERY_PROFILES = {
    "startup_road": {
        "display_name": "Startup Road (Practical Business & Small Machines)",
        "keywords": [
            "small manufacturing machine business comment",
            "low investment business ideas hindi comment",
            "chhoti machine se dhandha comment supplier",
            "pouch packing machine business hindi",
            "scrap recycling business model hindi comment",
            "wholesale to retail business profit margin",
            "petrol pump franchise codo model comment",
            "offline business ideas comment for pdf"
        ],
        "creators": [
            "ideas_logix", "businessidea_841", "speedgyaan", "kartikcreatebusiness",
            "abhirathore_1", "favourite.engineer", "himanshhh.ai",
            "sajalgoell", "actual.abhishek", "ecom.deep", "aikathekedaar",
            "noob.to.ai", "adovionlabs", "pushkarrajthakur", "rajshamani",
            "beerbiceps", "dhandho_business", "business_junction", "factory_bazaar",
            "small_industry_hub", "udyog_darshan", "businessgrowth_hindi", "theindianfounder",
            "business_baat", "startuphustle_india", "dhandha_india", "bizideas_hindi",
            "kaam_dhandha", "vyapar_vridhi", "business_baba_hindi", "the_startup_guy",
            "ujjwal_patni", "business__mantra", "businesspathshala", "dhandha_shala",
            "factory_tour_hindi", "laghu_udyog_india", "startup_charcha", "vyapar_jagath",
            "desi_entrepreneur", "indian_business_fact", "smart_business_ideas_in",
            "startup_gyaan", "vyapar_guru", "dhandha_gyan"
        ]
    },
    "healthy_diet": {
        "display_name": "Gudtree (Diet & Snacks)",
        "keywords": [
            "eating healthy on a budget high protein india",
            "hidden protein indian street food swaps",
            "wrong food combinations gut health hindi",
            "daily protein myths eggs dal paneer hindi",
            "foodpharmer label padho india hidden sugar",
            "packaged food scam india palm oil",
            "smart food swaps fat loss indian diet"
        ],
        "creators": [
            "foodpharmer", "dr.pal.manickam", "lukecoutinho", "nutritionbylovneet",
            "gunjanoutspeaks", "dietician_shreya", "thewholetruthfoods", "simrun.chopra",
            "chandnisinhaa", "simonekathuria", "digvijaylifestyle", "muscle_mehta",
            "harshfit7", "figuring.out.diet", "fit.khurana", "thebigboyzbody",
            "healthypodcastofficial", "dr.shikhasharma", "dietitian.mac.singh", "nutrition_with_raman",
            "dr_arun_health", "health_ka_punch", "nutritionist_pooja", "clean_food_guide",
            "satvicmovement", "dietitian_garima", "health_with_ayush", "food_truth_india",
            "pure_nutrition_hindi", "trustified_in"
        ]
    },
    "trading_pulse": {
        "display_name": "Trading Road",
        "keywords": [
            "price action hindi",
            "candlestick pattern trading",
            "trading psychology rules",
            "risk management trading",
            "support resistance trading"
        ],
        "creators": [
            "tradingwithkarol", "thelost_trader", "chahalvermaa", "valuebullinsights",
            "powerofstocks", "boomingbulls", "pushkarrajthakur", "ghanshyamtech", "artofoptionlearning",
            "tradewithmayank", "neerajjoshi", "baapofchart", "sidhant_sharma_trader", "stock_market_commando",
            "shariq_shamsi", "theta_gainers", "pranjalkamra", "financewithsharan", "warikoo",
            "ca_rachanaranade", "asset_yogi", "ca_sahil_jain", "groww_official", "zerodhaonline",
            "upstox.pro", "angelone", "trader_chetan", "intraday_hunter", "trading_ke_nuskhe",
            "ghanshyamtech_official", "sunil_minglani", "trader_paras", "market_gurukul", "trade_with_tahir",
            "thechartistt", "trading_with_sid", "option_scalper_india", "bullish_baba", "equity_master_hindi",
            "invest_with_akshat", "nitin_murarka", "subhashish_pani", "sharebazaar_hindi", "pro_trader_india", "tradewithrahul"
        ]
    },
    "viral_finds": {
        "display_name": "Trending Road (Viral Gadgets)",
        "keywords": [
            "amazon finds india comment link",
            "amazon gadgets hindi comment",
            "smart gadgets india comment link",
            "useful gadgets hindi comment",
            "viral unboxing gadgets hindi comment"
        ],
        "creators": [
            "technoruhez", "gyantherapy", "gadgetstouse", "manojsaru", "vaasutechvlogs",
            "trakintech", "techlusive", "gizmoddict", "thegadgetwire", "gadgets_guru_official",
            "smartgadgetshub", "amazon_finds_india", "amazonmusthavesindia", "techielash", "gadgetstrending",
            "gadget_bites", "unboxinggadgetsindia", "technicalguruji", "techburner", "beebomco", "geekyranjitofficial",
            "gadget_caze", "techzone_hindi", "gadget_zone_india", "mr_gadget_hindi", "smart_gadget_bazaar",
            "amazongadgets_daily", "tech_secrets_hindi", "cooltechguide", "unboxing_dude", "gadgets360",
            "gadget_freak_india", "tech_bites_hindi", "smart_home_gadgets_in", "viral_amazon_finds_in", "budget_gadgets_in",
            "gadget_junction_in", "trendygadgets_hub", "tech_unboxing_hindi",
            "gadget_byte_hindi", "tech_junction_in", "unboxing_factory_india", "amazon_gadgets_point", "best_gadgets_india",
            "gadgets_under_500", "smart_life_gadgets_in", "trending_gadgets_reels", "daily_amazon_finds", "gadget_insider_in",
            "gadgets_world_india"
        ]
    },
    "thestartup_street": {
        "display_name": "The Startup Street (Startup Stories & Practical Business)",
        "keywords": [
            "truth about revenue profit margin business hindi",
            "import export booming products india china",
            "high margin manufacturing business reality hindi",
            "small manufacturing machine business hindi",
            "scrap recycling business model hindi",
            "startup case study hidden profit hindi"
        ],
        "creators": [
            "ideas_logix", "businessidea_841", "speedgyaan", "kartikcreatebusiness",
            "actual.abhishek", "ecom.deep", "pushkarrajthakur",
            "abhirathore_1", "favourite.engineer", "himanshhh.ai", "sajalgoell",
            "rajshamani", "beerbiceps", "dhandho_business", "business_junction",
            "factory_bazaar", "small_industry_hub", "udyog_darshan", "businessgrowth_hindi",
            "business_baat", "startuphustle_india", "dhandha_india", "bizideas_hindi",
            "kaam_dhandha", "vyapar_vridhi", "business_baba_hindi", "the_startup_guy",
            "ujjwal_patni", "business__mantra", "businesspathshala", "dhandha_shala",
            "factory_tour_hindi", "laghu_udyog_india", "startup_charcha", "vyapar_jagath",
            "desi_entrepreneur", "indian_business_fact", "smart_business_ideas_in",
            "startup_gyaan", "vyapar_guru", "dhandha_gyan"
        ]
    },
    "theloan_road": {
        "display_name": "The Loan Road (Loans, Mudra & CIBIL)",
        "keywords": [
            "govt schemes subsidy irctc personal finance hacks",
            "high margin business loan dealership funding hindi",
            "home loan prepayment 20 years vs 7 years emi hack",
            "mudra loan apply kaise kare hindi",
            "cibil score kaise badhaye hindi",
            "fake loan app scam alert hindi"
        ],
        "creators": [
            "iamnehanagar", "casumitmehta", "bekifaayati", "labourlawadvisor", "tax2win", "finology_legal",
            "casahilgrover", "shreyas_jaju", "anand_mandhana", "financewithsharan",
            "ca_sahil_jain", "bekhisabi", "paisa_wise", "financial_adda",
            "loan_advice_india", "mudra_yojana_guide", "cibil_score_hindi", "banking_secrets_hindi",
            "msme_subsidy_portal", "govt_schemes_india", "financial_guru_hindi", "loan_dost",
            "sarkari_yojana_alert", "banking_awareness_in", "cibil_repair_india", "business_loans_hindi",
            "ca_neeraj_arora", "tax_buddy", "finology_hindi", "paisa_mandir", "finance_with_garima",
            "loan_guru_hindi", "sarkari_yojana_news", "cibil_score_expert", "mudra_loan_help",
            "pradhanmantri_yojana_in", "bank_sathi", "paisabazaar_official", "bankbazaar_in", "rupeek_gold",
            "credit_mantri", "finance_baba_hindi"
        ]
    },
    "marketing_road24": {
        "display_name": "Marketing Road 24 (Digital Marketing & Meta Ads)",
        "keywords": [
            "ai video generator tools social media viral comment",
            "earn in us dollars remote freelancing india",
            "ai automation lead generation cold email outreach",
            "meta ads targeting hack hindi comment",
            "content creation hook formula hindi",
            "how to get high paying clients agency hindi"
        ],
        "creators": [
            "himanshhh.ai", "actual.abhishek", "ecom.deep", "adovionlabs",
            "noob.to.ai", "soravjain", "digitalsatish", "iamdigitalpratik",
            "digital_deepak", "aviraltomarofficial", "ritikjamwal_rj", "aiforbusinesses247",
            "ishanllb", "digitaldhairya", "pritika.loonia", "sagardecodes_",
            "sarthakvirmani_", "hartimedigital", "godigitalwithaakriti", "marketingmind.in",
            "marketing_ke_funde", "growth_school_india", "ads_specialist_hindi", "digital_marketing_baba",
            "copywriting_hindi", "funnel_builder_india", "meta_ads_hacks", "agency_growth_hindi"
        ]
    },
    "trading_road24": {
        "display_name": "Trading Road 24 (Price Action & Charts)",
        "keywords": [
            "how smart money traps retail breakouts hindi comment",
            "fake breakout trap trading hindi comment",
            "why traders overtrade psychology trading hindi comment",
            "price action trading strategy india comment",
            "option trading rules hindi comment"
        ],
        "creators": [
            "tradingwithkarol", "thelost_trader", "chahalvermaa", "valuebullinsights",
            "powerofstocks", "boomingbulls", "pushkarrajthakur", "ghanshyamtech", "artofoptionlearning",
            "tradewithmayank", "neerajjoshi", "baapofchart", "sidhant_sharma_trader", "stock_market_commando",
            "shariq_shamsi", "theta_gainers", "pranjalkamra", "financewithsharan", "warikoo",
            "ca_rachanaranade", "asset_yogi", "ca_sahil_jain", "groww_official", "zerodhaonline",
            "upstox.pro", "angelone", "trader_chetan", "intraday_hunter", "trading_ke_nuskhe",
            "ghanshyamtech_official", "sunil_minglani", "trader_paras", "market_gurukul", "trade_with_tahir",
            "thechartistt", "trading_with_sid", "option_scalper_india", "bullish_baba", "equity_master_hindi",
            "invest_with_akshat", "nitin_murarka", "subhashish_pani", "sharebazaar_hindi", "pro_trader_india", "tradewithrahul"
        ]
    },
    "vacancy_road": {
        "display_name": "Vacancy Road (Indian Job Vacancies)",
        "blacklist_creators": [
            "internshala", "unstop.world", "naukri", "naukri_com", "apna.co", "apnaapp",
            "workindia.in", "freshersworld", "shine", "shine_com", "foundit", "monsterindia",
            "indeed", "indeedindia", "timesjobs", "linkedin", "linkedincareers", "glassdoor",
            "hirect.in", "cutshort.io", "instahyre", "wellfound", "hirist.tech", "quikrjobs",
            "bankersadda", "adda247", "adda247_jobs", "testbook", "testbook_sarkari_naukri",
            "oliveboard", "safalta_edu", "pw_skills", "physicswallah", "alakh_pandey",
            "unacademy", "byjus", "vedantu", "geeksforgeeks_official", "codingninjasindia",
            "apnacollege", "scaler_official", "masaischool", "newton_school", "upgrad",
            "simplilearn", "coursera", "udemy", "drishtiias", "vajiramandravi",
            "khangsresearchcentre", "rojgarwithankit", "utkarshclasses", "exampur"
        ],
        "keywords": [
            "indian job vacancy 2026 comment apply",
            "work from home jobs india hindi comment",
            "govt job vacancy latest india comment link",
            "freshers hiring mnc india comment",
            "sarkari naukri update hindi comment"
        ],
        "creators": [
            "coco.bhaii", "shreyamahendru_", "private.job.india", "freshercareers4u",
            "fresherjobs24", "yashaswi.careers", "unnatibagga", "vedikabhaia",
            "private_job_7834", "jobalertindiaofficial1", "jobupdates_hindi",
            "offcampus_jobs_daily", "sarkari_yojana_alert", "indian_jobs_update",
            "remote_jobs_india", "sarkari_result_official", "rojgar_samachar_in",
            "job_khabar_hindi", "all_india_govt_jobs", "tech_jobs_update_in",
            "naukri_alert_hindi", "freshers_career_hub"
        ]
    }
}
NICHE_DISCOVERY_PROFILES["gud_tree"] = dict(NICHE_DISCOVERY_PROFILES["healthy_diet"], display_name="GudTree (Food & Nutrition)")

ORDERED_CHANNELS = ["thestartup_street", "theloan_road", "viral_finds"]

def get_channel_cookie_file(channel_id):
    """
    Resolves account-specific cookie file for Option 2:
    e.g. cookies/healthy_diet_cookies.txt for @gudtree_
         cookies/trading_road24_cookies.txt for @trading_road_
         cookies/viral_finds_cookies.txt for @trending_road
         cookies/thestartup_street_cookies.txt for @startup_road
    Falls back to root cookies.txt if account cookie not found.
    """
    alias_map = {
        "startup_road": "thestartup_street",
        "startup": "thestartup_street",
        "the_startuproad": "thestartup_street",
        "trading_pulse": "trading_road24",
        "trading_road": "trading_road24",
        "the_loan_road": "theloan_road",
        "loan_road": "theloan_road",
        "marketing_road": "marketing_road24",
        "trending_road": "viral_finds"
    }
    canonical_id = alias_map.get(channel_id, channel_id)
    # Known accounts whose session redirects to login screen fall back to healthy master cookie
    if canonical_id in ["theloan_road", "vacancy_road"]:
        return COOKIE_FILE

    candidates = [
        f"cookies/{canonical_id}_cookies.txt",
        f"cookies/{channel_id}_cookies.txt",
        f"cookies_{canonical_id}.txt",
        f"{canonical_id}_cookies.txt",
        COOKIE_FILE
    ]
    for c in candidates:
        if os.path.exists(c) and os.path.getsize(c) > 10:
            return c
    return COOKIE_FILE

def parse_cookie_file(cookie_file):
    cookies = []
    if not os.path.exists(cookie_file):
        return cookies
    with open(cookie_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            parts = line.strip().split('\t')
            if len(parts) >= 7:
                cookies.append({
                    'domain': parts[0],
                    'path': parts[2],
                    'secure': parts[3].lower() == 'true',
                    'expires': int(parts[4]) if parts[4].isdigit() else -1,
                    'name': parts[5],
                    'value': parts[6]
                })
    return cookies

def init_scout_table():
    """Initializes scouted_reels history table."""
    try:
        conn = sqlite3.connect("reels_history.db")
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS scouted_reels (
                shortcode TEXT PRIMARY KEY,
                creator TEXT,
                reel_url TEXT,
                views_str TEXT,
                niche TEXT,
                scouted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        # Check if niche column exists; if not, add it
        c.execute("PRAGMA table_info(scouted_reels)")
        cols = [r[1] for r in c.fetchall()]
        if "niche" not in cols:
            try:
                c.execute("ALTER TABLE scouted_reels ADD COLUMN niche TEXT")
            except:
                pass
        conn.commit()
        conn.close()
    except Exception as e:
        pass

def mark_scouted(shortcode, creator, reel_url, views_str="", niche=""):
    """Marks a shortcode as scouted in history db to avoid sending it again."""
    init_scout_table()
    try:
        conn = sqlite3.connect("reels_history.db")
        c = conn.cursor()
        c.execute("""
            INSERT OR REPLACE INTO scouted_reels (shortcode, creator, reel_url, views_str, niche)
            VALUES (?, ?, ?, ?, ?)
        """, (shortcode, creator, reel_url, views_str, niche))
        conn.commit()
        conn.close()
    except Exception as e:
        try:
            conn = sqlite3.connect("reels_history.db")
            c = conn.cursor()
            c.execute("INSERT OR IGNORE INTO scouted_reels (shortcode, creator, reel_url, views_str) VALUES (?, ?, ?, ?)",
                      (shortcode, creator, reel_url, views_str))
            conn.commit()
            conn.close()
        except:
            pass

def is_shortcode_scouted(shortcode):
    """Checks if reel was already scouted or processed across any channel DB."""
    if not shortcode:
        return False
    # Check scouted_reels
    if os.path.exists("reels_history.db"):
        try:
            conn = sqlite3.connect("reels_history.db")
            c = conn.cursor()
            c.execute("SELECT 1 FROM scouted_reels WHERE shortcode = ?", (shortcode,))
            if c.fetchone():
                conn.close()
                return True
            conn.close()
        except:
            pass

    # Check processed_reels dynamically across all channel DBs
    try:
        from core.database import is_reel_processed_globally
        if is_reel_processed_globally(shortcode):
            return True
    except Exception:
        pass

    return False

def parse_views_count(view_text):
    vt = (view_text or "").strip().upper().replace(',', '')
    if not vt:
        return 0
    try:
        if 'M' in vt:
            return int(float(vt.replace('M', '')) * 1_000_000)
        elif 'K' in vt:
            return int(float(vt.replace('K', '')) * 1_000)
        elif vt.isdigit():
            return int(vt)
    except:
        pass
    return 0

def scout_batch_viral_reels(channel_id, target_count=30, exclude_shortcodes=None):
    """
    Directly scouts up to target_count fresh viral reels from top niche creators
    using a single, ultra-fast, lightweight Chromium session (blocking images/media).
    Returns: list of candidate dicts
      [{"shortcode": code, "url": f"https://www.instagram.com/reel/{code}/", "creator": creator, "views": card_text}, ...]
    """
    alias_map = {
        "startup_road": "thestartup_street",
        "startup": "thestartup_street",
        "the_startuproad": "thestartup_street",
        "trading_pulse": "trading_road24",
        "trading_road": "trading_road24",
        "the_loan_road": "theloan_road",
        "loan_road": "theloan_road",
        "trending_road": "viral_finds",
        "marketing_road": "marketing_road24"
    }
    canon_id = alias_map.get(channel_id, channel_id)
    profile = NICHE_DISCOVERY_PROFILES.get(canon_id) or NICHE_DISCOVERY_PROFILES.get(channel_id)
    if not profile:
        print(f"❌ No niche discovery profile found for [{channel_id}].")
        return []

    display_name = profile.get("display_name", channel_id)
    from core.blacklist_registry import is_creator_blacklisted
    channel_bl = {b.strip().lower() for b in profile.get("blacklist_creators", [])}
    creators = [
        c for c in profile.get("creators", [])
        if not is_creator_blacklisted(c, channel_bl)[0]
    ]
    random.shuffle(creators)

    cookie_file = get_channel_cookie_file(channel_id)
    cookies = parse_cookie_file(cookie_file)

    excluded = set(exclude_shortcodes or [])

    # ⚡ 10x FAST CONCURRENT HUNTER (parallel tabs + strict creator diversity + high-comment priority)
    min_comments = 150
    min_views = 25000
    ch_cfg = None
    try:
        from core.config_manager import get_channel_config
        ch_cfg = get_channel_config(channel_id)
        hs = ch_cfg.get("hunting_settings", {})
        min_comments = int(hs.get("min_comments", 150))
        min_views = int(hs.get("min_views", 25000))
    except Exception:
        pass

    fast_results = []
    try:
        from core.fast_hunter import fast_hunt_niche_batch
        fast_results = fast_hunt_niche_batch(
            channel_id=channel_id,
            display_name=display_name,
            creators=creators,
            cookies=cookies,
            exclude_shortcodes=excluded,
            is_scouted_fn=is_shortcode_scouted,
            target_count=target_count,
            min_comments=min_comments,
            min_views=min_views,
        ) or []
    except Exception as e_fast:
        print(f"⚠️ [Fast Hunter fallback to sequential]: {e_fast}")

    # Also top up using config's Indian CTA keywords & hashtags via niche_hunter if deficit remains
    if len(fast_results) < target_count and ch_cfg:
        try:
            from core.niche_hunter import hunt_niche_reels
            deficit = target_count - len(fast_results)
            kw_results = hunt_niche_reels(ch_cfg, target_count=deficit, headless=True) or []
            seen_fast = {x["shortcode"] for x in fast_results}
            for item in kw_results:
                sc = item.get("shortcode")
                if sc and sc not in seen_fast and sc not in excluded:
                    fast_results.append({
                        "shortcode": sc,
                        "creator": item.get("creator", "creator"),
                        "niche": channel_id,
                        "url": item.get("url") or f"https://www.instagram.com/reel/{sc}/",
                        "views": item.get("views_text", "Keyword Hunt"),
                        "source": f"Keyword/Hashtag ({item.get('source_query', '')})"
                    })
                    seen_fast.add(sc)
        except Exception as e_kw:
            print(f"⚠️ [Keyword/Hashtag top-up notice]: {e_kw}")

    if fast_results and len(fast_results) >= min(target_count, 3):
        return fast_results[:target_count]

    discovered = []
    discovered_codes = set()
    # CREATOR DIVERSITY: Up to 3 viral reels per creator to balance speed & variety
    max_per_creator = 3

    chromium_args = [
        "--disable-dev-shm-usage",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-software-rasterizer",
        "--renderer-process-limit=2",
        "--blink-settings=imagesEnabled=false",
        "--mute-audio",
        "--disable-background-networking"
    ]

    print(f"🔍 [Batch Niche Scout] Hunting up to {target_count} viral reels for [{display_name}]...")
    browser = None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=chromium_args)
            ctx = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                viewport={"width": 1280, "height": 900}
            )
            if cookies:
                ctx.add_cookies(cookies)
            page = ctx.new_page()

            def block_heavy_assets(route):
                if route.request.resource_type in ["image", "media", "font"]:
                    route.abort()
                else:
                    route.continue_()
            page.route("**/*", block_heavy_assets)

            for creator in creators:
                if len(discovered) >= target_count:
                    break

                creator_count = 0
                try:
                    url = f"https://www.instagram.com/{creator}/reels/"
                    page.goto(url, timeout=12000, wait_until='domcontentloaded')
                    try:
                        page.wait_for_selector('a[href*="/reel/"]', timeout=4000)
                    except:
                        pass
                    time.sleep(0.5)
                    if "/suspended" in page.url or "/challenge" in page.url:
                        print("⚠️ Cookie session challenged. Clearing cookies to continue public scouting...")
                        ctx.clear_cookies()
                        page.goto(url, timeout=12000, wait_until='domcontentloaded')
                        try:
                            page.wait_for_selector('a[href*="/reel/"]', timeout=4000)
                        except:
                            pass
                        time.sleep(0.5)

                    links = page.query_selector_all('a[href*="/reel/"]')
                    if len(links) < 12:
                        page.evaluate("window.scrollBy(0, 900)")
                        time.sleep(0.8)
                        links = page.query_selector_all('a[href*="/reel/"]')

                    for link in links[:24]:
                        href = link.get_attribute("href")
                        if not href or "/reel/" not in href:
                            continue

                        code = href.split("/reel/")[1].split("/")[0].strip()
                        if not code or code in discovered_codes or code in excluded or is_shortcode_scouted(code):
                            continue

                        card_text = link.inner_text().strip().replace('\n', ' ')
                        views_num = parse_views_count(card_text)

                        is_viral = False
                        if 'M' in card_text.upper():
                            is_viral = True
                        elif 'K' in card_text.upper() and views_num >= 20_000:
                            is_viral = True
                        elif views_num >= 20_000 or not card_text:
                            is_viral = True

                        if is_viral:
                            discovered.append({
                                "shortcode": code,
                                "creator": creator,
                                "niche": channel_id,
                                "url": f"https://www.instagram.com/reel/{code}/",
                                "views": card_text or "Viral",
                                "source": f"Self-Hunt (@{creator})"
                            })
                            discovered_codes.add(code)
                            creator_count += 1
                            print(f"  🔥 [{len(discovered)}/{target_count}] Found: @{creator} -> {code} ({card_text})")

                            if len(discovered) >= target_count or creator_count >= max_per_creator:
                                break
                except Exception as e_cr:
                    pass

            browser.close()
    except Exception as e_scout:
        print(f"⚠️ [Batch Scout Error] {e_scout}")
    finally:
        if browser:
            try: browser.close()
            except: pass
        gc.collect()

    print(f"✅ [Batch Niche Scout] Sourced {len(discovered)} fresh viral candidates for [{display_name}].")
    return discovered

def scout_and_send_single_account(channel_id, target_count=10, notify_telegram=True):
    """
    Lightweight, Anti-Crash Viral Reel Scout for a SINGLE account:
    - Blocks images/media/fonts in Chromium: uses ~90MB RAM instead of 2GB+
    - Finds up to target_count fresh viral reels (allows up to 2-3 per top creator)
    - Delivers links to @im_raaaj_ DM chat with gentle 2.5s pauses
    - Completely terminates browser and cleans RAM when finished
    """
    if channel_id not in NICHE_DISCOVERY_PROFILES:
        print(f"❌ Unknown account ID: {channel_id}")
        return 0

    init_scout_table()
    cookie_file = get_channel_cookie_file(channel_id)
    cookies = parse_cookie_file(cookie_file)
    if not cookies:
        print(f"❌ Error: Cookie file missing for [{channel_id}] (Tried: {cookie_file}).")
        return 0

    profile = NICHE_DISCOVERY_PROFILES[channel_id]
    display_name = profile["display_name"]
    creators = list(profile["creators"])
    random.shuffle(creators)

    print(f"\n{'='*60}")
    print(f"🎯 STARTING BATCH: [{display_name}] (ID: {channel_id})")
    print(f"   Target: {target_count} Viral Reels")
    print(f"   Sender Session: Using {cookie_file}")
    print(f"   Creators: {', '.join(creators[:4])}... ({len(creators)} total)")
    print(f"{'='*60}")

    discovered_candidates = []
    discovered_codes = set()
    max_per_creator = max(3, (target_count // max(1, len(creators))) + 2)

    # Launch lightweight Chromium instance
    chromium_args = [
        "--disable-dev-shm-usage",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-software-rasterizer",
        "--renderer-process-limit=2",
        "--blink-settings=imagesEnabled=false",
        "--mute-audio",
        "--disable-background-networking"
    ]

    browser = None
    sent_count = 0

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=chromium_args)
            ctx = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
                viewport={"width": 1280, "height": 900}
            )
            ctx.add_cookies(cookies)
            page = ctx.new_page()

            # Anti-Crash Memory Saver: Abort all heavy images, video media, and webfonts
            def block_heavy_assets(route):
                if route.request.resource_type in ["image", "media", "font"]:
                    route.abort()
                else:
                    route.continue_()
            page.route("**/*", block_heavy_assets)

            print(f"🔍 Searching viral reels for [{display_name}]...")
            for creator in creators:
                if len(discovered_candidates) >= target_count:
                    break

                creator_reels_found = 0
                try:
                    url = f"https://www.instagram.com/{creator}/reels/"
                    page.goto(url, timeout=22000, wait_until='domcontentloaded')
                    time.sleep(1.5)

                    links = page.query_selector_all('a[href*="/reel/"]')
                    if len(links) < 16:
                        page.evaluate("window.scrollBy(0, 900)")
                        time.sleep(1.0)
                        links = page.query_selector_all('a[href*="/reel/"]')

                    for link in links[:24]:
                        href = link.get_attribute("href")
                        if not href or "/reel/" not in href:
                            continue

                        code = href.split("/reel/")[1].split("/")[0].strip()
                        if not code or code in discovered_codes or is_shortcode_scouted(code):
                            continue

                        card_text = link.inner_text().strip().replace('\n', ' ')
                        views_num = parse_views_count(card_text)

                        # Viral filter: >= 25k views or 'M'
                        is_viral = False
                        if 'M' in card_text.upper():
                            is_viral = True
                        elif 'K' in card_text.upper() and views_num >= 25_000:
                            is_viral = True
                        elif views_num >= 25_000 or not card_text:
                            is_viral = True

                        if is_viral:
                            discovered_candidates.append({
                                "shortcode": code,
                                "creator": creator,
                                "niche": channel_id,
                                "url": f"https://www.instagram.com/reel/{code}/",
                                "views": card_text or "Viral"
                            })
                            discovered_codes.add(code)
                            creator_reels_found += 1
                            print(f"  🔥 [{len(discovered_candidates)}/{target_count}] Found: @{creator} -> {code} ({card_text})")

                            if len(discovered_candidates) >= target_count or creator_reels_found >= max_per_creator:
                                break
                except Exception as e_cr:
                    pass

            if not discovered_candidates:
                print(f"⚠️ No fresh viral candidates found for [{display_name}].")
                browser.close()
                return 0

            # Step 2: Deliver discovered reels to @im_raaaj_ DM chat
            # Unroute media blocker so Instagram chat renders 100% cleanly
            try:
                page.unroute("**/*")
            except:
                pass

            print(f"\n📨 Delivering {len(discovered_candidates)} viral reels for [{display_name}] to @im_raaaj_ DM...")
            page.goto(STARTUP_THREAD_URL, timeout=35000, wait_until='domcontentloaded')
            time.sleep(3)

            not_now_dm = page.query_selector("button:has-text('Not Now')")
            if not_now_dm:
                try: not_now_dm.click()
                except: pass

            try:
                page.wait_for_selector('div[role="textbox"], div[contenteditable="true"]', timeout=15000)
            except:
                pass

            # Send batch header announcement in chat
            try:
                header_box = page.query_selector('div[role="textbox"]') or page.query_selector('div[contenteditable="true"]')
                if header_box:
                    header_text = f"🎯 [{display_name.upper()} - {len(discovered_candidates)} REELS BATCH]"
                    header_box.click()
                    time.sleep(0.3)
                    page.keyboard.type(header_text, delay=15)
                    time.sleep(0.8)
                    page.keyboard.press("Enter")
                    time.sleep(2.0)
            except:
                pass

            for item in discovered_candidates:
                try:
                    input_box = page.query_selector('div[role="textbox"]') or page.query_selector('div[contenteditable="true"]')
                    if not input_box:
                        time.sleep(1)
                        input_box = page.query_selector('div[role="textbox"]') or page.query_selector('div[contenteditable="true"]')

                    if not input_box:
                        print(f"⚠️ Input box missing, skipping {item['shortcode']}.")
                        continue

                    reel_link = item["url"]
                    input_box.click()
                    time.sleep(0.4)
                    page.keyboard.type(reel_link, delay=15)
                    time.sleep(1.0)

                    # Press Enter to send natively in Instagram chat
                    page.keyboard.press("Enter")
                    time.sleep(1.5)

                    # If text still in box, try Enter once more
                    remaining = input_box.inner_text().strip()
                    if remaining:
                        page.keyboard.press("Enter")
                        time.sleep(1.0)

                    time.sleep(2.0) # Safe pause to avoid rate limits and CPU spikes

                    mark_scouted(item["shortcode"], item["creator"], item["url"], item["views"], channel_id)
                    sent_count += 1
                    print(f"  ✅ [Sent {sent_count}/{len(discovered_candidates)}] {reel_link} (@{item['creator']})")
                except Exception as e_send:
                    print(f"  ❌ Error sending {item['shortcode']}: {e_send}")

            try:
                page.screenshot(path="scratch/last_dm_delivery.png")
            except:
                pass

            browser.close()

    except Exception as e_main:
        print(f"❌ Error during account run [{channel_id}]: {e_main}")
    finally:
        # Force complete garbage collection and memory release
        if browser:
            try: browser.close()
            except: pass
        gc.collect()

    # Step 3: Telegram Notification Summary for this Account
    if notify_telegram and sent_count > 0:
        try:
            import requests
            bot_token = "8149202459:AAGRZBE4uZY7UXUV4HySazIuc-M5V2hHK8A"
            chat_id = "711598335"
            lines = [
                f"🎯 <b>[{display_name}] REEL BATCH DELIVERED!</b>",
                f"Sent <b>{sent_count} viral reels</b> into @im_raaaj_ Instagram DM chat:\n"
            ]
            for idx, c in enumerate(discovered_candidates[:sent_count], 1):
                lines.append(f"{idx}. @{c['creator']} - {c['url']}")
            requests.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={"chat_id": chat_id, "text": "\n".join(lines), "parse_mode": "HTML"},
                timeout=15
            )
        except Exception as e_tg:
            pass

    print(f"🏆 [{display_name}] Finished! Delivered {sent_count} reels.\n")
    return sent_count

def run_all_accounts_sequentially(target_count_per_account=10, cooldown_sec=15):
    """
    Executes each account one-by-one:
    1. Account 1 (Startup Road) -> sends 10 reels -> closes browser -> RAM flushed
    2. Cooldown pause (15s) -> lets CPU & RAM rest
    3. Account 2 (Gudtree) -> sends 10 reels -> closes browser -> RAM flushed
    4. Cooldown pause (15s)
    5. Account 3 (Trading Road) -> sends 10 reels -> closes browser -> RAM flushed
    6. Cooldown pause (15s)
    7. Account 4 (Trending Road) -> sends 10 reels -> closes browser -> RAM flushed
    """
    print("\n" + "=" * 65)
    print("🚀 SEQUENTIAL MULTI-ACCOUNT VIRAL REEL ENGINE")
    print(f"   Quota: {target_count_per_account} reels per account")
    print(f"   Accounts: Startup Road -> Gudtree -> Trading Road -> Trending Road")
    print(f"   Anti-Crash: Isolated browser per account + RAM flush + Cooldown")
    print("=" * 65)

    total_all_sent = 0

    for idx, channel_id in enumerate(ORDERED_CHANNELS, start=1):
        disp_name = NICHE_DISCOVERY_PROFILES[channel_id]["display_name"]
        print(f"\n========================================================")
        print(f"▶ STEP [{idx}/{len(ORDERED_CHANNELS)}]: Processing Account [{disp_name}]")
        print(f"========================================================")

        sent = scout_and_send_single_account(
            channel_id=channel_id,
            target_count=target_count_per_account,
            notify_telegram=True
        )
        total_all_sent += sent

        # Cooldown between accounts so system CPU & RAM reset back to zero
        if idx < len(ORDERED_CHANNELS):
            print(f"\n❄️ [SYSTEM COOLDOWN] Account [{disp_name}] complete ({sent} reels sent).")
            print(f"   Pausing {cooldown_sec}s to flush system RAM & CPU before next account...")
            for remaining in range(cooldown_sec, 0, -1):
                sys.stdout.write(f"\r   ⏳ Cooldown remaining: {remaining:2d} seconds...")
                sys.stdout.flush()
                time.sleep(1)
            print("\r   ✅ System ready! Starting next account...                \n")

    print("\n" + "=" * 65)
    print(f"🎉 ALL 4 ACCOUNTS COMPLETED! Total viral reels sent: {total_all_sent}")
    print("=" * 65)
    return total_all_sent

def scout_and_send_to_imraj(target_count=10, specific_niche=None, notify_telegram=True):
    """Backward compatible entrypoint."""
    if specific_niche and specific_niche in NICHE_DISCOVERY_PROFILES:
        return scout_and_send_single_account(specific_niche, target_count=target_count, notify_telegram=notify_telegram)
    else:
        return run_all_accounts_sequentially(target_count_per_account=target_count)

if __name__ == '__main__':
    # Parse CLI arguments cleanly
    # Usage:
    #   python core/niche_scout.py 10 all
    #   python core/niche_scout.py 10 startup_road
    #   python core/niche_scout.py startup_road 10
    args = sys.argv[1:]
    target_count = 10
    target_channel = "all"

    for a in args:
        if a.isdigit():
            target_count = int(a)
        elif a.lower() in NICHE_DISCOVERY_PROFILES:
            target_channel = a.lower()
        elif a.lower() == "all":
            target_channel = "all"

    if target_channel == "all":
        run_all_accounts_sequentially(target_count_per_account=target_count)
    else:
        scout_and_send_single_account(target_channel, target_count=target_count)
