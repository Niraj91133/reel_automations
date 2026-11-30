import os
import time
import requests

class TelegramHub:
    """
    Multi-channel Telegram router.
    Routes video previews, status alerts, and approval requests to dedicated channels.
    """
    def __init__(self, bot_token, default_chat_id=None):
        self.bot_token = bot_token
        self.default_chat_id = default_chat_id

    def send_message(self, text, chat_id=None, parse_mode="HTML"):
        """Sends text message to Telegram. Muted if notifications disabled by user."""
        if os.getenv("DISABLE_TELEGRAM_NOTIFICATIONS", "true").lower() == "true":
            # User explicitly requested no Telegram notification spam
            return True

        target_chat = str(chat_id or self.default_chat_id)
        if not target_chat or not self.bot_token:
            return False
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": target_chat,
            "text": text,
            "parse_mode": parse_mode
        }
        try:
            r = requests.post(url, json=payload, timeout=15)
            if r.status_code == 200:
                return True
            elif r.status_code == 400 and parse_mode:
                payload.pop("parse_mode", None)
                r2 = requests.post(url, json=payload, timeout=15)
                return r2.status_code == 200
        except Exception as e:
            print(f"Failed to send Telegram message to {target_chat}: {e}")
        return False

    def send_photo_with_cdn_url(self, photo_path, caption="", chat_id=None):
        """
        Sends high-res image to Telegram and retrieves public CDN link via getFile API.
        Used for 1080x1920 Instagram Stories auto-publishing.
        """
        target_chat = str(chat_id or self.default_chat_id)
        if not target_chat or not self.bot_token:
            return False, None
        url = f"https://api.telegram.org/bot{self.bot_token}/sendPhoto"
        try:
            with open(photo_path, "rb") as photo_file:
                files = {"photo": photo_file}
                data = {"chat_id": target_chat, "caption": caption[:1024]}
                r = requests.post(url, data=data, files=files, timeout=60)
            if r.status_code == 200:
                resp = r.json()
                photos = resp.get("result", {}).get("photo", [])
                if photos:
                    file_id = photos[-1].get("file_id")
                    f_info = requests.get(f"https://api.telegram.org/bot{self.bot_token}/getFile?file_id={file_id}", timeout=15)
                    if f_info.status_code == 200:
                        file_path = f_info.json().get("result", {}).get("file_path")
                        if file_path:
                            return True, f"https://api.telegram.org/file/bot{self.bot_token}/{file_path}"
        except Exception as e:
            print(f"Error sending photo to Telegram: {e}")
        return False, None

    def send_video_with_cdn_url(self, video_path, caption, chat_id=None):
        """
        Sends video to Telegram and retrieves public CDN link via getFile API.
        This public link is passed directly to Meta Graph API for publishing.
        """
        target_chat = str(chat_id or self.default_chat_id)
        if not target_chat or not self.bot_token:
            print("Telegram credentials missing.")
            return False, None

        url = f"https://api.telegram.org/bot{self.bot_token}/sendVideo"
        success = False
        public_url = None
        upload_path = video_path
        temp_comp = None
        
        try:
            # Strictly enforce < 18MB for Telegram getFile CDN compatibility (<20MB limit)
            if os.path.exists(video_path) and os.path.getsize(video_path) > 18 * 1024 * 1024:
                temp_comp = video_path + ".tg_comp.mp4"
                import subprocess
                probe_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", video_path]
                try:
                    dur_res = subprocess.run(probe_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
                    duration = float(dur_res.stdout.strip())
                except:
                    duration = 60.0

                # Max target size: 16 MB = 16 * 8192 kbits = 131,072 kbits
                target_kbits = 131072
                calc_bitrate = int((target_kbits / max(duration, 1.0)) - 128)
                safe_video_bitrate = max(400, min(1800, calc_bitrate))
                max_rate = int(safe_video_bitrate * 1.25)
                buf_size = safe_video_bitrate * 2

                cmd_cpu = [
                    "ffmpeg", "-y", "-i", video_path, "-threads", "2",
                    "-c:v", "libx264", "-b:v", f"{safe_video_bitrate}k",
                    "-maxrate", f"{max_rate}k", "-bufsize", f"{buf_size}k",
                    "-preset", "faster", "-c:a", "aac", "-b:a", "128k", temp_comp
                ]
                subprocess.run(cmd_cpu, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if os.path.exists(temp_comp) and os.path.getsize(temp_comp) < 19 * 1024 * 1024:
                    upload_path = temp_comp

            resp_obj = None
            for attempt in range(1, 3):
                try:
                    with open(upload_path, "rb") as video_file:
                        files = {"video": video_file}
                        data = {
                            "chat_id": target_chat,
                            "disable_notification": True,
                            "supports_streaming": True
                        }
                        r = requests.post(url, data=data, files=files, timeout=300)
                    if r.status_code == 200:
                        success = True
                        resp_obj = r.json()
                        break
                    else:
                        # Retry plain text / minimal data if failed
                        with open(upload_path, "rb") as video_file:
                            files = {"video": video_file}
                            data = {
                                "chat_id": target_chat,
                                "disable_notification": True,
                                "supports_streaming": True
                            }
                            r2 = requests.post(url, data=data, files=files, timeout=300)
                            if r2.status_code == 200:
                                success = True
                                resp_obj = r2.json()
                                break
                except Exception as e_upload:
                    if attempt < 2:
                        print(f"⚠️ Telegram upload attempt {attempt} failed ({e_upload}). Retrying in 3s...")
                        time.sleep(3)
                    else:
                        raise e_upload

            if success and resp_obj:
                msg_id = resp_obj.get("result", {}).get("message_id")
                for get_attempt in range(3):
                    try:
                        file_id = resp_obj.get("result", {}).get("video", {}).get("file_id")
                        if file_id:
                            f_info = requests.get(f"https://api.telegram.org/bot{self.bot_token}/getFile?file_id={file_id}", timeout=60)
                            if f_info.status_code == 200:
                                file_path = f_info.json().get("result", {}).get("file_path")
                                if file_path:
                                    public_url = f"https://api.telegram.org/file/bot{self.bot_token}/{file_path}"
                                    # Instantly delete temporary video from Telegram chat so user chat has 0 clutter/spam
                                    msg_id = resp_obj.get("result", {}).get("message_id")
                                    if msg_id and target_chat:
                                        try:
                                            requests.post(
                                                f"https://api.telegram.org/bot{self.bot_token}/deleteMessage",
                                                data={"chat_id": target_chat, "message_id": msg_id},
                                                timeout=10
                                            )
                                        except Exception:
                                            pass
                                    break
                    except Exception as e:
                        if get_attempt < 2:
                            time.sleep(2)
                        else:
                            print(f"Could not retrieve CDN URL: {e}")

                # Auto-delete temporary message immediately so user's chat has 0 spam
                if msg_id and target_chat:
                    try:
                        requests.post(f"https://api.telegram.org/bot{self.bot_token}/deleteMessage", data={"chat_id": target_chat, "message_id": msg_id}, timeout=10)
                    except Exception:
                        pass

                # Instantly delete temporary video message from Telegram chat so user receives ZERO clutter
                msg_id = resp_obj.get("result", {}).get("message_id")
                if msg_id and target_chat:
                    try:
                        requests.post(f"https://api.telegram.org/bot{self.bot_token}/deleteMessage", data={"chat_id": target_chat, "message_id": msg_id}, timeout=10)
                    except:
                        pass

        except Exception as e:
            print(f"Error sending video to Telegram: {e}")
        finally:
            if temp_comp and os.path.exists(temp_comp):
                try: os.remove(temp_comp)
                except: pass

        return success, public_url
