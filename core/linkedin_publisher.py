"""
core/linkedin_publisher.py
==========================
Official LinkedIn REST API Video Publisher (v2/assets + v2/ugcPosts).
Uploads local .mp4 files directly to LinkedIn DMS and publishes to Personal Profile.
"""

import os
import re
import time
import requests


LINKEDIN_BANNED_PHRASES = [
    "dm me", "link in bio", "tag 3 friends", "tag your friends", "follow for follow",
    "guaranteed profit", "guaranteed income", "get rich quick", "100% guaranteed",
    "double your money", "crypto signal", "forex signal", "binary option",
    "whatsapp me", "join telegram", "t.me/", "bit.ly/", "tinyurl.com/",
    "cure cancer", "miracle cure", "instant weight loss", "illegal", "scam",
]


def sanitize_and_guard_linkedin_text(text: str) -> tuple[bool, str, str]:
    """
    Brutal Pre-Flight LinkedIn Safety Guard:
    1. Strips all external URLs (http/https/www) to prevent spam/throttling flags.
    2. Checks against LinkedIn banned engagement-bait & policy-violating phrases.
    3. Enforces max 5 hashtags and <= 1500 chars to avoid spam detection.
    Returns (is_safe, cleaned_text, reason).
    """
    if not text or not text.strip():
        return False, "", "Empty post text"

    # Strip any external URLs (LinkedIn penalizes outbound links in post body)
    cleaned = re.sub(r"https?://\S+|www\.\S+", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    lowered = cleaned.lower()
    for phrase in LINKEDIN_BANNED_PHRASES:
        if phrase in lowered:
            return False, cleaned, f"Blocked banned/spam phrase: '{phrase}'"

    # Limit hashtags to max 5 (LinkedIn flags >5 hashtags as spam)
    hashtags = re.findall(r"#\w+", cleaned)
    if len(hashtags) > 5:
        keep = set(hashtags[:5])
        for extra in hashtags[5:]:
            cleaned = cleaned.replace(extra, "")
        cleaned = re.sub(r"[ \t]{2,}", " ", cleaned).strip()

    if len(cleaned) > 1500:
        cleaned = cleaned[:1497].rstrip() + "..."

    return True, cleaned, "OK"


class LinkedInCircuitError(RuntimeError):
    """Raised on HTTP 401/403/429 to trigger immediate dispatcher backoff/lockout."""
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(message)


class LinkedInPublisher:
    """Publishes video posts to LinkedIn using OAuth 2.0 Access Token."""

    def __init__(self, access_token: str, person_urn: str):
        self.access_token = (access_token or "").strip()
        self.person_urn = (person_urn or "").strip()

    def is_configured(self) -> bool:
        return bool(self.access_token and self.person_urn)

    def _headers(self, json_content: bool = True) -> dict:
        h = {
            "Authorization": f"Bearer {self.access_token}",
            "X-Restli-Protocol-Version": "2.0.0",
        }
        if json_content:
            h["Content-Type"] = "application/json"
        return h

    def verify_profile(self) -> dict:
        """Verifies token validity via OpenID userinfo endpoint."""
        r = requests.get(
            "https://api.linkedin.com/v2/userinfo",
            headers={"Authorization": f"Bearer {self.access_token}"},
            timeout=15,
        )
        r.raise_for_status()
        return r.json()

    def _register_video_upload(self) -> tuple[str, str]:
        """Registers a video upload with LinkedIn and returns (upload_url, asset_urn)."""
        payload = {
            "registerUploadRequest": {
                "recipes": ["urn:li:digitalmediaRecipe:feedshare-video"],
                "owner": self.person_urn,
                "serviceRelationships": [
                    {
                        "relationshipType": "OWNER",
                        "identifier": "urn:li:userGeneratedContent",
                    }
                ],
            }
        }
        r = requests.post(
            "https://api.linkedin.com/v2/assets?action=registerUpload",
            headers=self._headers(json_content=True),
            json=payload,
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()["value"]
        asset_urn = data["asset"]
        upload_url = data["uploadMechanism"][
            "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"
        ]["uploadUrl"]
        return upload_url, asset_urn

    def _upload_binary(self, upload_url: str, video_path: str):
        """Uploads raw MP4 bytes directly to LinkedIn DMS uploadUrl."""
        with open(video_path, "rb") as f:
            r = requests.put(
                upload_url,
                data=f,
                headers={
                    "Authorization": f"Bearer {self.access_token}",
                    "Content-Type": "application/octet-stream",
                },
                timeout=180,
            )
        if r.status_code not in (200, 201):
            raise RuntimeError(f"LinkedIn binary upload failed: {r.status_code} {r.text[:250]}")

    def publish_video(self, video_path: str, commentary: str, title: str = "") -> dict:
        """
        Full 3-step LinkedIn video publishing flow:
        1. Register upload
        2. Upload local MP4
        3. Publish UGC post
        Returns dict with 'post_id' and 'post_url'.
        """
        if not self.is_configured():
            raise ValueError("LinkedIn access_token and person_urn must be configured.")
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        fsize = os.path.getsize(video_path)
        if fsize < 100 * 1024 or fsize > 150 * 1024 * 1024:
            raise ValueError(f"Video size {fsize} bytes outside safe LinkedIn bounds (100KB - 150MB).")

        is_safe, clean_commentary, reason = sanitize_and_guard_linkedin_text(commentary)
        if not is_safe:
            raise ValueError(f"LinkedIn Compliance Guard Blocked Post: {reason}")

        upload_url, asset_urn = self._register_video_upload()
        self._upload_binary(upload_url, video_path)

        post_payload = {
            "author": self.person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": clean_commentary},
                    "shareMediaCategory": "VIDEO",
                    "media": [
                        {
                            "status": "READY",
                            "media": asset_urn,
                            "title": {"text": (title or "Video Insight")[:200]},
                        }
                    ],
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }

        r = requests.post(
            "https://api.linkedin.com/v2/ugcPosts",
            headers=self._headers(json_content=True),
            json=post_payload,
            timeout=30,
        )
        if r.status_code in (401, 403, 429):
            raise LinkedInCircuitError(r.status_code, f"LinkedIn API {r.status_code}: {r.text[:250]}")
        if r.status_code not in (200, 201):
            raise RuntimeError(f"LinkedIn ugcPosts failed: {r.status_code} {r.text[:300]}")

        post_id = r.headers.get("x-restli-id") or r.json().get("id", "")
        post_url = f"https://www.linkedin.com/feed/update/{post_id}/" if post_id else ""
        return {"post_id": post_id, "post_url": post_url, "asset_urn": asset_urn}


def generate_linkedin_post_text(
    display_name: str,
    niche_desc: str,
    title: str,
    ig_caption: str = "",
    creator: str = "",
    gemini_api_key: str = "",
) -> str:
    """
    Rewrites an Instagram reel hook/caption into a sharp, high-authority LinkedIn post
    using Gemini (with deterministic fallback if API is unavailable).
    """
    clean_title = (title or "Industry Insight").replace("\n", " ").strip()
    credit_line = f"Credits: @{creator}" if creator and creator not in ("creator", "unknown") else ""

    api_key = (gemini_api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if api_key and not api_key.startswith("${"):
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            prompt = (
                f"You are a LinkedIn growth strategist for '{display_name}' ({niche_desc}).\n"
                f"Convert this short video topic into an engaging, crisp LinkedIn post.\n"
                f"Video Hook/Title: {clean_title}\n"
                f"Original Context: {(ig_caption or '')[:400]}\n\n"
                "Rules:\n"
                "- Open with 1 punchy curiosity/insight line (no generic 'In today's fast-paced world').\n"
                "- Add 2-3 short, scannable lines explaining the practical takeaway.\n"
                "- End with 1 short discussion question to invite comments.\n"
                "- Add 4-5 relevant LinkedIn hashtags at the bottom.\n"
                "- Keep total length under 1100 characters. Plain text + max 2-3 tasteful emojis.\n"
                "- Do NOT invent fake stats."
            )
            for model_name in ("gemini-flash-lite-latest", "gemini-2.5-flash"):
                try:
                    resp = client.models.generate_content(model=model_name, contents=prompt)
                    text = (resp.text or "").strip()
                    if text and len(text) > 60:
                        if credit_line and credit_line.lower() not in text.lower():
                            text = f"{text}\n\n{credit_line}"
                        return text
                except Exception:
                    continue
        except Exception:
            pass

    # Deterministic fallback
    tag_slug = "".join(ch for ch in display_name if ch.isalnum()) or "Insights"
    parts = [
        f"💡 {clean_title}",
        "",
        "Most people overlook the real details behind this — until they look closely at the numbers and ingredients.",
        "",
        "What is your take on this? Share your perspective in the comments! 👇",
    ]
    if credit_line:
        parts.extend(["", credit_line])
    parts.extend(["", f"#{tag_slug} #IndustryInsights #BusinessIndia #Awareness"])
    return "\n".join(parts)

