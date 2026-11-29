"""
core/blacklist_registry.py
==========================
Master Copyright, Job Portal, EdTech, News/TV, OTT & Corporate IP Blacklist (~1,000+ rules).
Protects all channels from DMCA copyright strikes and commercial self-promo portals.
"""

JOB_PORTALS_AND_RECRUITERS = {
    "internshala", "unstop.world", "unstop", "naukri", "naukri_com", "naukridotcom",
    "apna.co", "apnaapp", "apnajobs", "workindia.in", "workindia", "freshersworld",
    "fresherslive", "freshersnow", "shine", "shine_com", "shinejobs", "foundit",
    "foundit_in", "monsterindia", "indeed", "indeedindia", "indeed_in", "timesjobs",
    "linkedin", "linkedincareers", "linkedinnews", "linkedinindia", "glassdoor",
    "glassdoor_in", "hirect.in", "hirect", "cutshort.io", "cutshort", "instahyre",
    "wellfound", "angellist", "hirist.tech", "hirist", "quikrjobs", "olxjobs",
    "freelancer", "upwork", "fiverr", "toptal", "flexjobs", "remotive", "weworkremotely",
    "ziprecruiter", "careerbuilder", "dice", "simplyhired", "snagajob", "jooble",
    "adzuna", "reedcouk", "totaljobs", "cwjobs", "seek", "jobstreet", "bayt", "gulftalent",
    "naukrigulf", "michaelpage", "randstad", "randstadindia", "adecco", "adeccoindia",
    "manpowergroup", "kellyservices", "robertHalf", "kornferry", "heidrick", "spencerstuart",
    "teamlease", "quesscorp", "sutherland", "concentrix", "teleperformance", "genpact",
    "wipro_careers", "tcs_careers", "infosys_careers", "accentureindia", "capgeminiindia",
    "cognizant", "hcltech", "techmahindra", "deloitteindia", "pwc_india", "ey_india",
    "kpmgindia", "zomato_careers", "swiggy_careers", "flipkart_careers", "amazon_jobs",
    "googlecareers", "microsoftlife", "applecareers", "metacareers", "netflixjobs",
    "ambitionbox", "fishbowlapp", "blind", "levels.fyi", "cuvette.tech", "internships_in",
    "jobrapido", "talent.com", "getwork", "snaphunt", "weekday_works", "expertia.ai",
    "ripplehire", "darwinbox", "keka", "zohorecruit", "freshersvoice", "offcampusjobs4u",
    "govtjobsalert", "sarkariresult", "sarkariresult.com", "freejobalert", "jagranjosh",
    "indgovtjobs", "mysarkarinaukri", "employmentnews", "ncs_india", "rojgarsamachar",
}

EDTECH_AND_COACHING = {
    "physicswallah", "pw_skills", "pw.vidyapeeth", "alakh_pandey", "unacademy",
    "unacademyupsc", "byjus", "byjusexamprep", "vedantu", "vedantu_learn", "adda247",
    "adda247_jobs", "adda247official", "bankersadda", "sscadda247", "testbook",
    "testbook_sarkari_naukri", "testbookselect", "oliveboard", "gradeup", "safalta_edu",
    "safalta", "geeksforgeeks_official", "gfg_official", "codingninjasindia",
    "codingninjas", "apnacollege", "apnacollegeofficial", "scaler_official", "scaler",
    "masaischool", "newton_school", "upgrad", "upgrad_official", "simplilearn",
    "coursera", "udemy", "edx", "khanacademy", "khanacademyindia", "duolingo",
    "drishtiias", "drishti_ias", "vajiramandravi", "vision_ias", "nextias", "forumias",
    "insightsias", "iasbaba", "studyiq", "studyiq_ias", "studyiq_education",
    "khangsresearchcentre", "khanglobalstudies", "rojgarwithankit", "rwa_official",
    "utkarshclasses", "exampur", "exampurofficial", "wifistudy", "mahendras",
    "careerwill", "gaganpratapmaths", "rakeshyadavreaders", "abhinaymaths",
    "neetu_singh_english", "supercoaching", "toppr", "doubtnut", "embibe",
    "cuemath", "whitehatjr", "campk12", "brightchamps", "codingblocks", "prepinsta",
    "prepinstaprime", "takeuforward", "striver_79", "lovebabbar", "codehelp",
    "almabetter", "nxtwave", "ccbp_nxtwave", "herovired", "greatlearning",
    "intellipaat", "edureka", "besanttechnologies", "nareshit", "durgasoft",
    "allenkota", "allencareerinstitute", "resonancekota", "fiitjee", "aakash_education",
    "aakashbyjus", "motionkota", "vibrantacademy", "bansalclasses", "narayanagroup",
    "srichaitanya", "time4education", "imsindia", "careerlauncher", "cl_cat",
    "iquanta", "catking", "hitbullseye", "toprankers", "legaledge", "lawpreptutorial",
    "supergrads", "madeeasy", "aceacademy", "gateacademy", "iesmaster", "plutus_ias",
    "shankariasacademy", "chahalacademy", "chronicleias", "clearias", "mrunal",
    "sleepyclasses", "onlyias", "pwonlyias", "sanskriti_ias", "gsscore", "rau_ias",
    "alsias", "kautilyaacademy", "samiksha_institute", "parchamclasses", "crazygktrick",
    "kumargaurav", "utkarsh", "viveksir_exampur", "ankitbhatisir", "pankaj_sir_pw",
    "rajwantsir", "tarunsir", "sachinsir", "physics_galaxy", "ashisharoraphysics",
    "mohit_tyagi", "competishun", "etoosindia", "esaral", "esaral_jee", "vedantu_jee",
    "vedantu_neet", "pw_jee", "pw_neet", "unacademy_jee", "unacademy_neet",
    "harappaeducation", "emeritus", "isb_executive", "iim_ahmedabad", "iim_bangalore",
    "iim_calcutta", "iit_bombay", "iit_delhi", "iit_madras", "iit_kanpur", "iit_kharagpur",
    "mitopencourseware", "stanford", "harvard", "yale", "oxford_uni", "cambridgeuniversity",
    "skillshare", "masterclass", "brilliantorg", "datacamp", "codecademy", "leetcode",
    "hackerrank", "codechef", "codeforces", "kaggle", "pluralsight", "linkedinlearning",
}

NEWS_TV_AND_DIGITAL_MEDIA = {
    "aajtak", "abpnewstv", "abpnews", "abpanandatv", "abpmajhatv", "zeenews", "zeebusiness",
    "zeehindustan", "ndtv", "ndtvindia", "ndtvprofit", "indiatoday", "indiatvnews",
    "republicworld", "republicbharat", "timesnow", "timesnow_navbharat", "mirrornow",
    "cnbctv18", "cnbctv18india", "cnbcawaaz", "moneycontrolcom", "moneycontrol",
    "economictimes", "etnow", "etnowswadesh", "livemint", "businessstandard",
    "financialexpress", "forbesindia", "forbes", "fortuneindia", "bloomberg", "bloombergquint",
    "bqprime", "reuters", "apnews", "afp", "bbcnews", "bbcnewshindi", "bbc", "cnn",
    "cnbc", "foxnews", "msnbc", "nytimes", "wsj", "washingtonpost", "theguardian",
    "economist", "ft", "financialtimes", "businessinsider", "insider", "techcrunch",
    "theverge", "wired", "mashable", "engadget", "gizmodo", "cnet", "zdnet",
    "yourstory", "inc42", "entrackr", "vccircle", "mint", "hindustantimes", "htcity",
    "timesofindia", "indianexpress", "thehindu", "deccanherald", "telegraphindia",
    "tribuneindia", "dnaindia", "news18", "news18india", "cnnnews18", "firstpost",
    "wionews", "ddnews", "sansadtv", "pibindia", "ani_trending", "ians_india", "pti_news",
    "theprint", "thewirein", "scroll_in", "newslaundry", "quint", "thequint",
    "lallantop", "thelallantop", "brut.india", "brutamerica", "vice", "viceindia",
    "vox", "buzzfeed", "buzzfeedindia", "scoopwhoop", "mensxp", "idiva", "popxo",
    "missmalini", "pinkvilla", "bollywoodhungama", "filmfare", "instantbollywood",
    "viralbhayani", "manav.manglani", "varindertchawla", "yogenshah_s", "koimoi",
    "thebetterindia", "curlytales", "tasteofindia", "ndtvfood", "timesfood",
    "ted", "tedx", "tedtalks", "josh_talks", "joshtalks_hindi", "beer_biceps",
    "trsclips", "figuringout", "nikhilkamathcio", "wtf_is_with_nikhil_kamath",
    "doac", "steven", "lexfridman", "joerogan", "powerfuljre", "hubermanlab",
    "diaryofaceo", "impacttheory", "tom_bilyeu", "valutainment", "pbdpodcast",
    "alux", "entrepreneur", "fastcompany", "hbr", "harvard_business_review",
    "nasdaily", "goalcast", "jay_shetty", "dhruvrathee", "mohak_mangal", "sochbymohak",
    "nitishrajput", "abhiandniyu", "deshbhakt", "akashbanerjee", "thinkschool",
    "ganeshprasad", "adityasaini", "casarthakahuja", "backstagewithmillionaires",
    "indian_express", "telegraph", "outlookindia", "indiatimes", "news24", "tv9bharatvarsh",
    "tv9marathi", "tv9telugu", "tv9kannada", "polimernews", "puthiyathalaimurai",
    "asianetnews", "manoramanews", "mathrubhumi", "sunnews", "kalingatv", "otv",
    "prabhatkhabar", "dainikbhaskar", "jagran", "amarujala", "navbharattimes",
    "rajasthanpatrika", "punjabkesari", "lokmat", "sakal", "divyabhaskar", "sandesh",
    "gujaratsamachar", "eenadu", "sakshi", "dinamalar", "dinathanthi", "anandabazar",
}

MUSIC_OTT_STUDIOS_AND_SPORTS = {
    "tseries", "tseries.official", "sonymusicindia", "sonymusic", "zeemusiccompany",
    "yrf", "yashrajfilms", "dharmamovies", "redchilliesent", "balajimotionpictures",
    "viacom18studios", "erosnow", "shemaroo", "tips", "saregama_official", "saregamamusic",
    "speedrecords", "desimusicfactory", "dmf", "kalamkaar", "gullygang", "massappealindia",
    "defjamindia", "warnermusicindia", "universalmusicindia", "spotifyindia", "spotify",
    "jiosaavn", "gaana", "wynkmusic", "applemusic", "youtubemusic",
    "netflix_in", "netflix", "primevideoin", "primevideo", "disneyplushotstar", "hotstar",
    "jiocinema", "sonylivindia", "sonyliv", "zee5", "zee5shows", "altbalaji", "mxplayer",
    "voot", "lionsgateplay", "mubi", "mubiindia", "hoichoi.tv", "aha_video", "sunnxt",
    "zeetv", "starplus", "colorstv", "setindia", "sabtv", "mtvindia", "channelv",
    "marvel", "marvel_india", "dc", "dcofficial", "warnerbros", "warnerbrosindia",
    "universalpictures", "sonypictures", "sonypicturesin", "paramountpics", "disney",
    "pixar", "dreamworks", "illumination", "a24", "hbo", "max", "appletv", "hulu",
    "toei_animation", "crunchyroll", "vizmedia", "shonenjump", "funimation", "mappa",
    "ufotable", "kyotoanimation", "studioghibli", "pokemon", "nintendo", "playstation",
    "xbox", "rockstargames", "ea", "ubisoft", "activision", "riotgames", "valorant",
    "krafton_india", "battlegroundsmobilein", "freefireindiaofficial",
    "icc", "bcci", "indiancricketteam", "iplt20", "wplt20", "starsportsindia",
    "sonysportsnetwork", "espn", "espnfc", "espncricinfo", "fifa", "uefa",
    "championsleague", "premierleague", "laliga", "nba", "nfl", "ufc", "wwe",
    "formula1", "f1", "motogp", "olympics", "prokabaddi", "indiansuperleague",
    "mumbaiindians", "chennaiipl", "royalchallengers.bengaluru", "kkriders",
    "rajasthanroyals", "delhicapitals", "sunrisershyd", "punjabkingsipl",
    "gujarat_titans", "lucknowsupergiants", "realmadrid", "fcbarcelona", "manchesterunited",
    "mancity", "liverpoolfc", "arsenal", "chelseafc", "psg", "fcbayern", "juventus",
}

STRICT_CELEBRITY_AND_CORPORATE_IP = {
    "sandeep__maheshwari", "sandeepmaheshwari", "vivekbindra", "dr.vivekbindra",
    "sonusharma", "sonusharmamotivation", "harshvardhanjain", "gaurgopaldas",
    "sadhguru", "ishafoundation", "bkshivani", "brahmakumaris", "artofliving",
    "srisriravishankar", "swamiramdev", "acharyaprashant", "jaya_kishori",
    "bageshwardham", "premanandjimaharaj", "ranveerallahbadia", "rajshamani",
    "ankurwarikoo", "tanmaybhat", "samayraina", "carryminati", "bhuvan.bam22",
    "ashishchanchlani", "harshbeniwal", "round2hell", "triggeredinsaan", "fukrainsaan",
    "souravjoshivlogs", "flyingbeast320", "mumbikernikhil", "technicalguruji",
    "techburner", "trakintech", "geekyranjitofficial", "beebomco",
    "virat.kohli", "rohitsharma45", "mahi7781", "sachintendulkar", "cristiano",
    "leomessi", "neymarjr", "k.mbappe", "iamsrk", "beingsalmankhan", "amitabhbachchan",
    "akshaykumar", "hrithikroshan", "ranveersingh", "ranbirkapoor", "aliaabhatt",
    "deepikapadukone", "priyankachopra", "katrinakaif", "alluarjunonline", "actorprabhas",
    "therock", "kevinhart4real", "mrbeast", "mkbhd", "mrwhosetheboss", "linustechtips",
    "apple", "samsung", "samsungindia", "oneplus_india", "xiaomiindia", "realmeindia",
    "vivo_india", "oppoindia", "motorolain", "nothing", "google", "googleindia",
    "microsoft", "nvidia", "amd", "intel", "tesla", "spacex", "openai", "anthropic",
    "reliancejio", "tata_companies", "tatamotors", "mahindra_auto", "bajajauto",
    "heromotocorp", "royalenfield", "marutisuzuki", "hyundaiindia", "kiaind",
    "zomato", "swiggyindia", "blinkit", "zepto", "bigbasketcom", "nykaa", "myntra",
    "ajio", "meesho", "flipkart", "amazon", "amazondotin", "paytm", "phonepe",
    "razorpay", "zerodhaonline", "groww_official", "cred_club", "lenskart", "boat.nirvana",
    "mamaearth.in", "sugarcosmetics", "plumgoodness", "themancompany", "beardo.official",
    "hdfcbank", "icicibank", "theofficialsbi", "axis_bank", "kotakbankltd",
    "airtelindia", "vodafoneidea", "asianpaints", "itc_limited", "hul", "nestleindia",
    "amul_india", "parleproducts", "britannia.ind", "haldirams", "bikanervala",
}

# Automated substring patterns that match thousands of portal, coaching, TV, studio & corporate handles
BLACKLIST_SUBSTRING_PATTERNS = (
    "naukri", "internshala", "unstop", "testbook", "adda247", "unacademy",
    "physicswallah", "byjus", "vedantu", "oliveboard", "safalta", "masaischool",
    "codingninjas", "geeksforgeeks", "apnacollege", "drishtiias", "vajiram",
    "rojgarwithankit", "utkarshclasses", "exampur", "allenkota", "fiitjee", "aakash",
    "aajtak", "zeenews", "zeetv", "ndtv", "abpnews", "republicworld", "timesnow",
    "cnbc", "moneycontrol", "economictimes", "livemint", "indiatoday", "news18",
    "hindustantimes", "timesofindia", "indianexpress", "thehindu", "lallantop",
    "tv9", "dainikbhaskar", "amarujala", "netflix", "hotstar", "primevideo",
    "jiocinema", "sonyliv", "zee5", "tseries", "sonymusic", "zeemusic", "saregama",
    "yrf", "dharmamovies", "redchillies", "viacom18", "starsports", "sonysports",
    "espn", "bcci", "iplt20", "fifa", "uefa", "marvel", "warnerbros", "crunchyroll",
    "coaching", "academy", "institute", "classes", "university", "college",
    "jobportal", "careers_official", "hiringportal", "staffing", "recruiters",
    "official_news", "newsnetwork", "broadcast", "tvchannel", "musiclabel",
    "recordlabel", "studios_official", "productions_official",
)

ALL_BLACKLISTED_HANDLES = (
    JOB_PORTALS_AND_RECRUITERS
    | EDTECH_AND_COACHING
    | NEWS_TV_AND_DIGITAL_MEDIA
    | MUSIC_OTT_STUDIOS_AND_SPORTS
    | STRICT_CELEBRITY_AND_CORPORATE_IP
)


def is_creator_blacklisted(username: str, extra_blacklist: set = None) -> tuple[bool, str]:
    """
    Checks if a creator username is blacklisted (Job Portal, EdTech, News/TV, OTT/Studio, or Copyright Striker).
    Returns (is_blocked, reason).
    """
    u = (username or "").strip().lower().lstrip("@")
    if not u:
        return False, ""
    if u in ALL_BLACKLISTED_HANDLES:
        return True, f"Exact match in master blacklist (@{u})"
    if extra_blacklist and u in extra_blacklist:
        return True, f"Exact match in channel blacklist (@{u})"
    for pat in BLACKLIST_SUBSTRING_PATTERNS:
        if pat in u:
            return True, f"Matched blacklist pattern '{pat}' (@{u})"
    return False, ""


def get_blacklist_stats() -> dict:
    return {
        "job_portals_recruiters": len(JOB_PORTALS_AND_RECRUITERS),
        "edtech_coaching": len(EDTECH_AND_COACHING),
        "news_tv_media": len(NEWS_TV_AND_DIGITAL_MEDIA),
        "music_ott_studios_sports": len(MUSIC_OTT_STUDIOS_AND_SPORTS),
        "celebrity_corporate_ip": len(STRICT_CELEBRITY_AND_CORPORATE_IP),
        "total_exact_handles": len(ALL_BLACKLISTED_HANDLES),
        "substring_patterns": len(BLACKLIST_SUBSTRING_PATTERNS),
    }
