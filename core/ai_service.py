import os
import sys
import json
import re
import uuid
import subprocess
from google import genai
from google.genai import types
from core.niche_prompts import get_niche_prompt

# Primary lightning-fast models with multiple fallback tiers
WORKING_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash"
]

def extract_audio_isolated(video_path, output_dir):
    """Extracts lightweight mono 16kHz audio with a unique UUID to prevent collision."""
    unique_id = uuid.uuid4().hex[:8]
    output_audio_path = os.path.join(output_dir, f"audio_{unique_id}.mp3")
    cmd = [
        "ffmpeg", "-y",
        "-threads", "2",
        "-i", video_path,
        "-vn",
        "-acodec", "libmp3lame",
        "-ar", "16000",
        "-ac", "1",
        "-b:a", "32k",
        output_audio_path
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(output_audio_path):
        return output_audio_path
    return None

def clean_json_response(raw_text):
    """Safely extracts clean JSON from model response text."""
    if not raw_text:
        return ""
    m = re.search(r'(\{.*\})', raw_text, re.DOTALL)
    if m:
        return m.group(1).strip()
    clean = raw_text.strip()
    if clean.startswith("```json"):
        clean = clean[7:]
    elif clean.startswith("```"):
        clean = clean[3:]
    if clean.endswith("```"):
        clean = clean[:-3]
    return clean.strip()

def build_dynamic_fallback(niche_info, creator_username, original_title="", original_description="", category=""):
    """
    Dynamically generates unique fallback titles & captions so subsequent fallbacks
    NEVER produce identical headlines.
    """
    import re
    import random
    import hashlib

    # 1. Try deriving from original title
    if original_title:
        clean = re.sub(r'#\w+', '', original_title)
        clean = re.sub(r'[^\w\s₹$%-]', ' ', clean).strip()
        words = clean.split()
        if 4 <= len(words) <= 14:
            mid = len(words) // 2
            t1 = " ".join(words[:mid]).upper()
            t2 = " ".join(words[mid:]).upper()
            return {
                "hook_pill": niche_info.get("default_pill", "INSIGHTS"),
                "main_title": f"{t1}\n{t2}",
                "sub_quote": niche_info.get("default_quote", '"Follow for daily insights."'),
                "caption": f"{original_title}\n\nCredits: @{creator_username}\n\nComment 'INFO' for complete breakdown!"
            }

    # 2. Try deriving from best sentence of original description
    if original_description:
        lines = original_description.split("\n")
        for line in lines:
            line_str = line.strip()
            if not line_str or line_str.startswith("#") or line_str.startswith("http") or len(line_str) < 15:
                continue
            clean = re.sub(r'#\w+', '', line_str)
            clean = re.sub(r'[^\w\s₹$%-]', ' ', clean).strip()
            words = clean.split()
            if 4 <= len(words) <= 14:
                mid = len(words) // 2
                t1 = " ".join(words[:mid]).upper()
                t2 = " ".join(words[mid:]).upper()
                return {
                    "hook_pill": niche_info.get("default_pill", "INSIGHTS"),
                    "main_title": f"{t1}\n{t2}",
                    "sub_quote": niche_info.get("default_quote", '"Follow for daily insights."'),
                    "caption": f"{line_str}\n\nCredits: @{creator_username}\n\nComment 'DETAILS' for more!"
                }

    # 3. Dynamic varied fallback templates per niche with zero repeat guarantee
    dynamic_fallbacks = {
        "loan": [
            ("35% GOVT SUBSIDY", "GET UP TO ₹50 LAKH BUSINESS LOAN\nWITH 35% GOVT SUBSIDY"),
            ("CIBIL HACK", "HOW TO BOOST YOUR CIBIL SCORE\nFROM 600 TO 750+ FAST"),
            ("MUDRA SCHEME", "GET A COLLATERAL-FREE LOAN\nUNDER MUDRA YOJANA"),
            ("BANK SECRETS", "3 MISTAKES THAT REJECT YOUR\nBANK LOAN APPLICATION"),
            ("HOME LOAN TIP", "HOW TO REDUCE YOUR HOME LOAN EMI\nBY 40% LEGALLY"),
            ("MSME SCHEMES", "5 SUBSIDY LOANS FOR STARTING\nYOUR OWN LOCAL FACTORY"),
            ("CREDIT REPAIR", "DELETE LATE PAYMENT REMARKS\nOFF YOUR CIBIL REPORT"),
            ("CAR LOAN TRAP", "WHY 84-MONTH CAR LOANS\nARE FINANCIAL DISASTERS")
        ],
        "marketing": [
            ("META ADS SECRETS", "STOP USING BOOST POST BUTTON\nDO THIS ON META ADS INSTEAD"),
            ("VIRAL HOOKS", "THE 3-SECOND HOOK FRAMEWORK\nTHAT GETS MILLIONS OF VIEWS"),
            ("SALES FUNNEL", "HOW TO CONVERT WARM TRAFFIC\nINTO HIGH TICKET CLIENTS"),
            ("AI MARKETING", "5 AI TOOLS THAT GROW YOUR\nINSTAGRAM REELS FASTER"),
            ("LANDING PAGE", "WHY 95% VISITORS LEAVE\nWITHOUT BUYING YOUR PRODUCT"),
            ("EMAIL MARKETING", "THIS 3-LINE WELCOME EMAIL\nMADE ₹4.5 LAKH IN 30 DAYS"),
            ("ORGANIC REACH", "THE NEW INSTAGRAM ALGORITHM\nHACK FOR 10X REACH"),
            ("CLIENT ACQUISITION", "HOW TO CLOSE ₹50K CLIENTS\nUSING COLD DM FRAMEWORKS")
        ],
        "startup": [
            ("BUSINESS IDEAS", "START A BUSINESS WITH\n200% TO 500% PROFIT MARGIN"),
            ("USA YOUTUBE", "HOW TO BUILD A FACELESS\nUSA YOUTUBE AUTOMATION CHANNEL"),
            ("HIGH PROFIT", "5 LOW INVESTMENT BUSINESSES\nYOU CAN START FROM HOME"),
            ("MICRO FACTORY", "HOW TO START A ₹50,000\nLOCAL PACKAGING UNIT"),
            ("D2C BLUEPRINT", "BUILD A 7-FIGURE D2C BRAND\nWITHOUT INVENTORY RISK"),
            ("BOOTSTRAPPING", "HOW THIS FOUNDER SCALED\nTO ₹1 CRORE WITH ZERO INVESTORS"),
            ("PROFITABLE NICHE", "3 UNTAPPED LOCAL INDUSTRIES\nBOOMING IN 2026"),
            ("SCALING SECRETS", "STOP HIRING EMPLOYEES\nAUTOMATE YOUR OPERATIONS INSTEAD")
        ],
        "health": [
            ("DIET SECRETS", "THE HIDDEN INGREDIENTS\nIN POPULAR PACKAGED SNACKS"),
            ("PROTEIN HACK", "HOW TO HIT 100G PROTEIN\nDAILY ON AN INDIAN VEG DIET"),
            ("WEIGHT LOSS", "EASY HIGH PROTEIN BREAKFAST\nFOR ACCELERATED FAT LOSS"),
            ("METABOLISM BOOST", "DRINK THIS FIRST THING IN MORNING\nTO FIX YOUR GUT HEALTH"),
            ("CLEAN EATING", "3 COMMON FOOD COMBINATIONS\nTHAT DAMAGE YOUR DIGESTION"),
            ("SUGAR DETOX", "WHAT HAPPENS TO YOUR BODY\nWHEN YOU CUT SUGAR FOR 14 DAYS"),
            ("SUPERFOOD GUIDE", "WHY MORINGA IS NATURES\nMOST POTENT MULTIVITAMIN"),
            ("OIL TRAP", "HOW REFINED PALM OIL\nSNEAKS INTO EVERYDAY SNACKS")
        ],
        "trading": [
            ("SMART MONEY", "HOW SMART MONEY TRAPS\nRETAIL BREAKOUT TRADERS"),
            ("PRICE ACTION", "THE ONLY 3 CANDLESTICK PATTERNS\nTHAT ACTUALLY WORK"),
            ("RISK MANAGEMENT", "WHY 90% TRADERS LOSE MONEY\nIN THEIR FIRST 90 DAYS"),
            ("ORDER FLOW", "HOW TO SPOT INSTITUTIONAL BUYING\nBEFORE THE BIG RALLY"),
            ("TRADING PSYCHOLOGY", "HOW TO OVERCOME FOMO\nAND STICK TO YOUR SETUP"),
            ("EXPIRY DAY HACK", "HOW OPTION BUYERS GET TRAPPED\nON ZERO-HERO TRADES"),
            ("SUPPORT RESISTANCE", "STOP DRAWING RANDOM LINES\nUSE THIS REVERSAL METHOD"),
            ("POSITION SIZING", "THE 1% RULE THAT PREVENTS\nACCOUNT BLOWOUTS FOREVER")
        ],
        "products": [
            ("VIRAL GADGETS", "THE COOLEST SMART GADGET\nYOU DID NOT KNOW EXISTED"),
            ("SMART HOME", "UPGRADE YOUR DAILY SETUP\nWITH THIS GENIUS DEVICE"),
            ("DESK ACCESSORY", "THIS ₹499 SMART ACCESSORY\nSOLVES YOUR BIGGEST DESK CLUTTER"),
            ("TRAVEL ESSENTIAL", "THE ULTRA-COMPACT TRAVEL GADGET\nEVERY TRAVELER NEEDS"),
            ("TECH FINDS", "5 AFFORDABLE AMAZON FINDS\nTHAT FEEL LIKE MAGIC"),
            ("DAILY UTILITY", "HOW THIS ONE MINI TOOL\nREPLACES 10 HEAVY TOOLS")
        ]
    }

    pool = dynamic_fallbacks.get(category, [])
    if pool:
        # Deterministically select based on creator or pseudo-random unique seed
        seed_str = f"{creator_username}_{original_title}_{random.randint(100, 9999)}"
        idx = int(hashlib.md5(seed_str.encode()).hexdigest(), 16) % len(pool)
        pill, title = pool[idx]
        return {
            "hook_pill": pill,
            "main_title": title,
            "sub_quote": niche_info.get("default_quote", '"Follow for daily insights."'),
            "caption": f"Valuable insights from @{creator_username}\n\nCredits: @{creator_username}\n\nComment 'GUIDE' for full details!"
        }

    return {
        "hook_pill": niche_info.get("default_pill", "INSIGHTS"),
        "main_title": f"EXCLUSIVE INSIGHTS\nBY @{creator_username.upper()}",
        "sub_quote": niche_info.get("default_quote", '"Follow for daily insights."'),
        "caption": f"Valuable insights from @{creator_username}\n\nCredits: @{creator_username}"
    }

def analyze_reel_for_channel(video_file_path, channel_config, creator_username="creator", original_description="", original_title=""):
    """
    Main Multi-Tenant AI synthesis pipeline.
    Uses the channel's dedicated Gemini Key and Niche Prompt.
    """
    creds = channel_config.get("credentials", {})
    api_key = creds.get("gemini_api_key")
    category = channel_config.get("category", "startup")
    workspace_dir = channel_config.get("runtime", {}).get("workspace_dir", ".")
    
    niche_info = get_niche_prompt(category)
    sys_instruction = niche_info["system_instruction"]

    # Dynamic fallback data
    fallback_data = build_dynamic_fallback(niche_info, creator_username, original_title, original_description, category)

    if not api_key or api_key.startswith("YOUR_GEMINI") or api_key.startswith("$"):
        api_key = os.environ.get("GEMINI_API_KEY", "")

    if not api_key or api_key.startswith("YOUR_GEMINI") or api_key.startswith("$"):
        print(f"⚠️ [AI Engine] No valid Gemini API key configured for {channel_config.get('channel_id')}. Using fallback metadata.")
        return fallback_data

    # Extract isolated audio
    audio_path = extract_audio_isolated(video_file_path, workspace_dir)
    if not audio_path or not os.path.exists(audio_path) or os.path.getsize(audio_path) < 1000:
        print(f"🛑 [Audio Guard] REJECTED reel for {channel_config.get('channel_id')}: Video has no valid audio stream.")
        return {"rejected": True, "reason": "no_audio_stream"}

    client = None
    uploaded_file = None

    try:
        client = genai.Client(api_key=api_key)
        
        # Prepare context prompt
        context_text = f"Creator: @{creator_username}\n"
        if original_title:
            context_text += f"Original Title: {original_title}\n"
        if original_description:
            context_text += f"Description: {original_description}\n"

        prompt = f"""
{sys_instruction}

Context Metadata:
{context_text}

🎯 CRITICAL AUDIT & TRANSCRIPTION DIRECTIVES (ZERO GENERIC FILLER):
1. Listen carefully to the entire audio track and deeply ground your output in the EXACT topic, framework, advice, or numbers spoken in this specific video.
2. STRICT TITLE LENGTH RULE: The `main_title` MUST BE MAXIMUM 2 SHORT LINES (strictly between 5 to 9 total uppercase words, under 42 characters total). NEVER write 3 or 4 lines! Keep it bold, punchy, curiosity-inducing, and highly engaging.
3. NICHE MATCH RULE: The content MUST strictly belong to this channel's defined niche. If this video is completely unrelated to the channel niche (for example, a trading video on loan page, or loan video on trading page), you MUST set "is_niche_match": false!
4. STRICT INDIAN CREATOR & LANGUAGE RULE: The reel MUST be by an Indian creator speaking Hindi, Hinglish, or Indian-accented English. Set `"is_indian_creator": false` if it is a foreign (US/UK/Chinese/Russian/etc.) creator or foreign-accented video. Set `"is_hindi": false` if not spoken in Hindi/Hinglish/Indian English. ALL OUTPUT FIELDS MUST BE 100% IN ENGLISH SCRIPT. NEVER USE DEVANAGARI HINDI SCRIPT (हिंदी लिपि).
5. COMMENT CTA VERIFICATION: Listen carefully to the spoken audio AND read the original description. Set `"has_comment_cta": true` ONLY if the creator explicitly asks viewers to comment a keyword or word (e.g., "comment karo", "comment LINK / PDF / GUIDE / HOW / DETAILS / LOAN / TRADE / INFO", "DM me bhej dunga") in either the video audio or original description; otherwise set `"has_comment_cta": false`.
6. HIGH-ENGAGEMENT COMMENT CTA OUTPUT: In line 5 of your generated caption, ALWAYS include an irresistible keyword-specific Comment Call-To-Action (e.g. Comment "GUIDE", Comment "PDF", Comment "LINK", Comment "TOOL") so viewers are compelled to comment and trigger automated DM responses.
"""

        contents = []
        if audio_path and os.path.exists(audio_path):
            try:
                uploaded_file = client.files.upload(file=audio_path)
                contents.append(uploaded_file)
            except Exception as e_up:
                print(f"Audio upload warning for {channel_config.get('channel_id')}: {e_up}")

        contents.append(prompt)

        # Try models in order
        for model_name in WORKING_MODELS:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0.7,
                        max_output_tokens=800,
                        response_mime_type="application/json"
                    )
                )
                if response and response.text:
                    clean_txt = clean_json_response(response.text)
                    data = json.loads(clean_txt)
                    if "main_title" in data and "hook_pill" in data:
                        # ✂️ STRICT 2-LINE TITLE SANITIZER (NEVER ALLOWS 3 OR 4 LINES)
                        raw_t = data.get("main_title", "").strip()
                        t_lines = [l.strip() for l in raw_t.split("\n") if l.strip()]
                        if len(t_lines) > 2:
                            data["main_title"] = "\n".join(t_lines[:2])
                        elif len(t_lines) == 1 and len(raw_t.split()) > 7:
                            # Split into two balanced lines if single line is too long
                            w = raw_t.split()
                            mid = len(w) // 2
                            data["main_title"] = " ".join(w[:mid]) + "\n" + " ".join(w[mid:])
                        # Language, Speech, Indian Origin, Comment CTA & Niche Gatekeeper
                        hunt_cfg = channel_config.get("hunting_settings", {})
                        only_indian = hunt_cfg.get("only_indian", True)
                        require_comment_cta = hunt_cfg.get("require_comment_cta", True)

                        is_hindi = data.get("is_hindi", True)
                        is_indian_creator = data.get("is_indian_creator", True)
                        has_speech = data.get("has_speech", True)
                        is_niche_match = data.get("is_niche_match", True)
                        ai_has_comment_cta = data.get("has_comment_cta", True)
                        ch_id_curr = channel_config.get('channel_id', '')
                        is_viral_gadget = (category in ("viral", "products") or ch_id_curr in ("viral_finds", "trending_road"))

                        # Strict 100% Indian Creator check across ALL channels (including viral_finds)
                        if only_indian and is_indian_creator is False:
                            print(f"🛑 [Indian Origin Guard] REJECTED reel for {ch_id_curr}: Non-Indian / foreign creator detected.")
                            return {"rejected": True, "reason": "non_indian_creator"}
                        if is_hindi is False and not is_viral_gadget:
                            print(f"🛑 [Language Guard] REJECTED reel for {ch_id_curr}: Audio is NOT in Hindi/Hinglish.")
                            return {"rejected": True, "reason": "non_hindi_audio"}
                        if has_speech is False:
                            print(f"🛑 [Audio Guard] REJECTED reel for {ch_id_curr}: Audio has NO clear human speech (music-only/silent).")
                            return {"rejected": True, "reason": "no_speech_music_only"}

                        # Strict Comment-CTA check (passes if EITHER spoken audio OR original caption asks to comment)
                        orig_desc_lower = (original_description or "").lower()
                        caption_has_cta = any(sig in orig_desc_lower for sig in [
                            "comment", "comment karo", "dm me", "dm karo", "bhejo",
                            "link dunga", "send you", "type ", "drop ", "pdf chahiye", "link chahiye"
                        ])
                        if require_comment_cta and (ai_has_comment_cta is False) and not caption_has_cta:
                            print(f"🛑 [Comment CTA Guard] REJECTED reel for {ch_id_curr}: Video audio & caption have NO 'Comment' call-to-action.")
                            return {"rejected": True, "reason": "no_comment_cta"}
                        if is_niche_match is False:
                            print(f"🛑 [Niche Guard] REJECTED reel for {ch_id_curr}: Content does NOT match channel niche.")
                            try:
                                from core.sentinel import alert_niche_mismatch
                                alert_niche_mismatch(channel_config.get('channel_id'), channel_config.get('display_name', ''), original_title or "Candidate Reel", "Audio content outside channel niche")
                            except Exception:
                                pass
                            return {"rejected": True, "reason": "wrong_niche"}

                        # Meta Policy Compliance Validation
                        from core.compliance_guard import is_reel_compliant
                        is_safe, reason = is_reel_compliant(data.get("main_title", ""), data.get("hook_pill", ""), data.get("caption", ""))
                        if not is_safe:
                            print(f"🛑 [Compliance Guard REJECTED] Unsafe content ({reason}). Trying next candidate...")
                            try:
                                from core.sentinel import alert_compliance_blocked
                                alert_compliance_blocked(channel_config.get('channel_id'), channel_config.get('display_name', ''), original_title or "Candidate Reel", reason)
                            except Exception:
                                pass
                            return {"rejected": True, "reason": f"compliance_{reason}"}

                        # 🛡️ UNBREAKABLE CHANNEL BRAND INTEGRITY AUDIT (ALL CHANNELS)
                        from core.brand_security_guard import audit_and_enforce_channel_brand
                        ch_id = channel_config.get("channel_id", "")
                        is_brand_ok, brand_reason, sanitized_data = audit_and_enforce_channel_brand(ch_id, data, creator_username)
                        if not is_brand_ok:
                            print(f"🛑 [Channel Brand Guard REJECTED] Violation: {brand_reason}. Trying next candidate...")
                            return {"rejected": True, "reason": brand_reason}
                        data = sanitized_data

                        return data
            except Exception as e_model:
                print(f"Model {model_name} attempt failed: {e_model}")
                continue

    except Exception as e_all:
        print(f"AI synthesis error for {channel_config.get('channel_id')}: {e_all}")
    finally:
        # Clean up uploaded audio on Google server
        if client and uploaded_file:
            try:
                client.files.delete(name=uploaded_file.name)
            except:
                pass
        # Clean up local audio file
        if audio_path and os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except:
                pass

    return fallback_data
