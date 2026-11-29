import os
import sys
import yt_dlp

sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

DEFAULT_COOKIE_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cookies/thestartup_street_cookies.txt")

def download_reel_video(reel_url, output_path="downloaded_reel.mp4", return_meta=False, cookie_file=None):
    """
    Downloads highest quality reel video using yt-dlp with multi-tier resilient fallback:
    1. Try with requested cookie_file
    2. Fallback to clean download WITHOUT cookies (prevents HTTP 400 Bad Request on challenged/suspended sessions)
    3. Fallback to known-healthy master cookie (thestartup_street_cookies.txt)
    Optionally extracts original description, title, view_count, and creator metadata.
    """
    print(f"Downloading reel via yt-dlp: {reel_url}")
    
    primary_cfile = cookie_file or (DEFAULT_COOKIE_FILE if os.path.exists(DEFAULT_COOKIE_FILE) else None)
    
    # Define fallback strategies in order
    attempts = [
        ("primary_cookie", primary_cfile),
        ("no_cookies", None)
    ]
    if primary_cfile != DEFAULT_COOKIE_FILE and os.path.exists(DEFAULT_COOKIE_FILE):
        attempts.append(("master_cookie", DEFAULT_COOKIE_FILE))

    meta = {}
    last_err = None

    for label, cfile in attempts:
        for fmt in ['bestvideo+bestaudio/best', 'best']:
            ydl_opts = {
                'cookiefile': cfile if cfile and os.path.exists(cfile) else None,
                'outtmpl': output_path,
                'format': fmt,
                'merge_output_format': 'mp4',
                'quiet': True,
                'no_warnings': True,
                'overwrites': True
            }
            try:
                # Remove any existing incomplete file before downloading
                if os.path.exists(output_path):
                    try: os.remove(output_path)
                    except: pass
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(reel_url, download=True)
                    if info:
                        meta = {
                            "title": info.get("title", ""),
                            "description": info.get("description", ""),
                            "like_count": info.get("like_count", 0),
                            "view_count": info.get("view_count", 0),
                            "comment_count": info.get("comment_count", 0),
                            "creator": info.get("uploader", "")
                        }
                if os.path.exists(output_path) and os.path.getsize(output_path) > 10_000:
                    print(f"Successfully downloaded via [{label} / {fmt}]: {output_path} ({os.path.getsize(output_path)} bytes)")
                    return (output_path, meta) if return_meta else output_path
            except Exception as e:
                last_err = e
                # Clean up corrupt or zero-byte file
                if os.path.exists(output_path):
                    try: os.remove(output_path)
                    except: pass
                continue

    print(f"Download error across all fallback strategies: {last_err}")
    return (None, meta) if return_meta else None
