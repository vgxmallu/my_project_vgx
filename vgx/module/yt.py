import asyncio
import hashlib
import os
import re
import shutil
import time
from pathlib import Path
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, Message
from pyrogram.errors import MessageNotModified
import yt_dlp
from config import Config
from vgx import app



# ==========================================
# ⚙️ CONFIG & SESSION CACHE
# ==========================================
DOWNLOAD_DIR = Path("./downloads/ytdlp")
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG_LOCATION = (
    getattr(Config, "FFMPEG_LOCATION", None) or os.getenv("FFMPEG_LOCATION", "")
).strip()

URL_PATTERN = re.compile(r"https?://[^\s<>\"']+")

# Short-lived in-memory URL store so callback_data stays well within Telegram's 64-byte limit
# Key: short_id (10 chars) -> {"url": str, "title": str, "duration": int, "created_at": float}
_url_sessions: dict[str, dict] = {}
SESSION_TTL_SECONDS = 3600


def ffmpeg_available() -> bool:
    if FFMPEG_LOCATION:
        target = Path(FFMPEG_LOCATION)
        if target.is_dir():
            return (target / "ffmpeg").exists() or (target / "ffmpeg.exe").exists()
        return target.exists()
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def register_url_session(url: str, title: str = "Media", duration: int = 0) -> str:
    now = time.time()
    expired = [k for k, v in _url_sessions.items() if now - v["created_at"] > SESSION_TTL_SECONDS]
    for k in expired:
        _url_sessions.pop(k, None)

    short_id = hashlib.sha1(f"{url}:{now}".encode()).hexdigest()[:10]
    _url_sessions[short_id] = {
        "url": url,
        "title": title,
        "duration": duration or 0,
        "created_at": now,
    }
    return short_id


def format_duration(seconds: int | None) -> str:
    if not seconds or seconds < 0:
        return "Live / N/A"
    mins, secs = divmod(int(seconds), 60)
    hrs, mins = divmod(mins, 60)
    if hrs:
        return f"{hrs}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"


def cleanup_files(prefix: str):
    for file_path in DOWNLOAD_DIR.glob(f"{prefix}*"):
        try:
            file_path.unlink(missing_ok=True)
        except Exception:
            pass


# ==========================================
# 🎬 YT-DLP METADATA & FORMAT DISCOVERY
# ==========================================
def _extract_info_sync(url: str) -> dict:
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
    }
    if FFMPEG_LOCATION:
        ydl_opts["ffmpeg_location"] = FFMPEG_LOCATION

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return ydl.sanitize_info(info)


async def fetch_media_info(url: str) -> tuple[bool, dict | str]:
    try:
        info = await asyncio.to_thread(_extract_info_sync, url)
        if not info:
            return False, "No metadata returned for this URL."
        return True, info
    except yt_dlp.utils.DownloadError as e:
        return False, str(e).splitlines()[-1] if str(e) else "DownloadError"
    except Exception as e:
        return False, str(e)


def get_available_heights(info: dict) -> list[int]:
    heights = set()
    for fmt in info.get("formats") or []:
        h = fmt.get("height")
        vcodec = fmt.get("vcodec")
        if h and vcodec and vcodec != "none" and isinstance(h, int) and h >= 144:
            heights.add(h)
    preferred = [1080, 720, 480, 360, 240]
    picked = [h for h in preferred if h in heights]
    if not picked and heights:
        picked = sorted(heights, reverse=True)[:4]
    return picked[:4]


# ==========================================
# 🎨 UI KEYBOARDS & CARD BUILDER (CALLBACK ONLY)
# ==========================================
def build_format_keyboard(sid: str, heights: list[int], mode: str = "main"):
    rows = []

    if mode == "mp3":
        rows.append([
            InlineKeyboardButton("🎵 MP3 128kbps", callback_data=f"ytdl_dl_{sid}_a128"),
            InlineKeyboardButton("🎵 MP3 192kbps", callback_data=f"ytdl_dl_{sid}_a192"),
        ])
        rows.append([
            InlineKeyboardButton("🎵 MP3 320kbps", callback_data=f"ytdl_dl_{sid}_a320"),
            InlineKeyboardButton("🎧 Best Audio", callback_data=f"ytdl_dl_{sid}_abest"),
        ])
        rows.append([
            InlineKeyboardButton("🎬 MP4 Formats", callback_data=f"ytdl_menu_{sid}_mp4"),
            InlineKeyboardButton("🔙 Main Menu", callback_data=f"ytdl_menu_{sid}_main"),
        ])
    elif mode == "mp4":
        h_buttons = []
        for h in heights:
            h_buttons.append(
                InlineKeyboardButton(f"🎬 MP4 {h}p", callback_data=f"ytdl_dl_{sid}_v{h}")
            )
        for i in range(0, len(h_buttons), 2):
            rows.append(h_buttons[i : i + 2])
        rows.append([
            InlineKeyboardButton("⚡ Best MP4", callback_data=f"ytdl_dl_{sid}_vbest"),
            InlineKeyboardButton("🎵 MP3 Formats", callback_data=f"ytdl_menu_{sid}_mp3"),
        ])
        rows.append([
            InlineKeyboardButton("🔙 Main Menu", callback_data=f"ytdl_menu_{sid}_main"),
        ])
    else:
        rows.append([
            InlineKeyboardButton("🎵 MP3 Audio", callback_data=f"ytdl_menu_{sid}_mp3"),
            InlineKeyboardButton("🎬 MP4 Video", callback_data=f"ytdl_menu_{sid}_mp4"),
        ])
        rows.append([
            InlineKeyboardButton("⚡ Quick Best MP4", callback_data=f"ytdl_dl_{sid}_vbest"),
            InlineKeyboardButton("🎧 Quick MP3 192k", callback_data=f"ytdl_dl_{sid}_a192"),
        ])

    rows.append([
        InlineKeyboardButton("✖️ Close", callback_data=f"ytdl_close_{sid}"),
    ])
    return InlineKeyboardMarkup(rows)


def render_media_card(info: dict, mode: str = "main", status_note: str = "") -> str:
    title = info.get("title") or "Untitled Media"
    uploader = info.get("uploader") or info.get("channel") or "Unknown"
    duration = format_duration(info.get("duration"))
    extractor = info.get("extractor_key") or "yt-dlp"

    mode_label = {
        "main": "Select **MP3** or **MP4** format below:",
        "mp3": "Choose an **MP3** audio bitrate/format:",
        "mp4": "Choose an **MP4** video resolution format:",
    }.get(mode, "Select a format:")

    text = (
        f"📥 **yt-dlp Media Downloader** (`{extractor}`)\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"📌 **Title:** `{title[:90]}`\n"
        f"👤 **Channel:** `{uploader[:50]}`\n"
        f"⏱ **Duration:** `{duration}`\n\n"
        f"{mode_label}"
    )
    if status_note:
        text += f"\n\n{status_note}"
    return text


# ==========================================
# ⬇️ YT-DLP DOWNLOAD & CONVERSION WORKER
# ==========================================
def _download_media_sync(url: str, preset: str, out_prefix: str) -> tuple[str, str]:
    out_template = str(DOWNLOAD_DIR / f"{out_prefix}_%(id)s.%(ext)s")

    if preset.startswith("a"):
        bitrate_map = {
            "a128": "128",
            "a192": "192",
            "a320": "320",
            "abest": "192",
        }
        abr = bitrate_map.get(preset, "192")
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "format": "bestaudio/best",
            "outtmpl": out_template,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": abr,
                }
            ],
        }
        kind = "audio"
    else:
        if preset == "vbest":
            fmt_selector = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
        else:
            height = preset[1:]
            fmt_selector = (
                f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
                f"bestvideo[height<={height}]+bestaudio/"
                f"best[height<={height}]/best"
            )
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "format": fmt_selector,
            "merge_output_format": "mp4",
            "outtmpl": out_template,
        }
        kind = "video"

    if FFMPEG_LOCATION:
        ydl_opts["ffmpeg_location"] = FFMPEG_LOCATION

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filepath = None
        req_downloads = info.get("requested_downloads") or []
        if req_downloads and req_downloads[0].get("filepath"):
            filepath = req_downloads[0]["filepath"]
        else:
            prepared = ydl.prepare_filename(info)
            if kind == "audio":
                mp3_candidate = str(Path(prepared).with_suffix(".mp3"))
                filepath = mp3_candidate if os.path.exists(mp3_candidate) else prepared
            else:
                mp4_candidate = str(Path(prepared).with_suffix(".mp4"))
                filepath = mp4_candidate if os.path.exists(mp4_candidate) else prepared

    if not filepath or not os.path.exists(filepath):
        matches = list(DOWNLOAD_DIR.glob(f"{out_prefix}*"))
        if matches:
            filepath = str(matches[0])
        else:
            raise FileNotFoundError("Downloaded file not found on disk.")

    return kind, filepath


# ==========================================
# ⚡ COMMANDS & CALLBACK HANDLERS
# ==========================================
@app.on_message(filters.command(["ytdl", "yt"]))
async def cmd_ytdl(client: Client, message: Message):
    text_source = " ".join(message.command[1:]) if len(message.command) > 1 else ""
    if not text_source and message.reply_to_message:
        text_source = message.reply_to_message.text or message.reply_to_message.caption or ""

    match = URL_PATTERN.search(text_source)
    if not match:
        return await message.reply_text(
            "❌ Please provide a valid URL.\nExample: `/ytdl https://www.youtube.com/watch?v=...`"
        )

    url = match.group(0)
    status_msg = await message.reply_text("🔍 **Fetching formats with `yt-dlp`...**")

    ok, result = await fetch_media_info(url)
    if not ok:
        return await status_msg.edit_text(f"❌ **Could not inspect URL:**\n`{str(result)[:300]}`")

    info = result
    sid = register_url_session(
        url=url,
        title=info.get("title") or "Media",
        duration=info.get("duration") or 0,
    )
    info["_heights"] = get_available_heights(info)
    _url_sessions[sid]["info"] = info

    ff_note = "" if ffmpeg_available() else "\n⚠️ *Note: `ffmpeg` not detected; MP3/merged MP4 may fail without it.*"
    card_text = render_media_card(info, mode="main", status_note=ff_note)
    kb = build_format_keyboard(sid, info["_heights"], mode="main")
    await status_msg.edit_text(card_text, reply_markup=kb)


@app.on_callback_query(filters.regex(r"^ytdl_(menu|dl|close)_([a-f0-9]{10})(?:_(.+))?$"))
async def ytdl_callback_router(client: Client, query: CallbackQuery):
    action = query.matches[0].group(1)
    sid = query.matches[0].group(2)
    extra = query.matches[0].group(3) or ""

    session = _url_sessions.get(sid)
    if not session:
        return await query.answer("⚠️ Session expired. Send the URL again with /ytdl.", show_alert=True)

    if action == "close":
        _url_sessions.pop(sid, None)
        try:
            await query.message.delete()
        except Exception:
            await query.message.edit_text("✖️ Closed.")
        return await query.answer()

    info = session.get("info") or {}
    heights = info.get("_heights") or []

    if action == "menu":
        target_mode = extra if extra in ("main", "mp3", "mp4") else "main"
        card_text = render_media_card(info, mode=target_mode)
        kb = build_format_keyboard(sid, heights, mode=target_mode)
        try:
            await query.message.edit_text(card_text, reply_markup=kb)
        except MessageNotModified:
            pass
        return await query.answer()

    if action == "dl":
        preset = extra
        if not ffmpeg_available() and (preset.startswith("a") or preset == "vbest"):
            return await query.answer(
                "⚠️ ffmpeg/ffprobe not found. Install ffmpeg or set FFMPEG_LOCATION.",
                show_alert=True,
            )

        await query.answer("⬇️ Starting download...", show_alert=False)

        processing_text = render_media_card(
            info,
            mode="mp3" if preset.startswith("a") else "mp4",
            status_note=f"⏳ **Downloading & processing (`{preset}`)...** Please wait.",
        )
        try:
            await query.message.edit_text(processing_text, reply_markup=None)
        except MessageNotModified:
            pass

        prefix = f"{sid}_{int(time.time())}"
        try:
            kind, filepath = await asyncio.to_thread(
                _download_media_sync,
                session["url"],
                preset,
                prefix,
            )

            file_size_mb = os.path.getsize(filepath) / (1024 * 1024)
            if file_size_mb > 2000:
                cleanup_files(prefix)
                return await query.message.edit_text(
                    f"❌ File is too large (`{file_size_mb:.1f} MB`) for Telegram upload."
                )

            caption = (
                f"✅ **{info.get('title', 'Media')[:120]}**\n"
                f"🎚 **Format:** `{preset}` • `{file_size_mb:.1f} MB`"
            )

            await query.message.edit_text(
                render_media_card(info, status_note=f"⬆️ **Uploading to Telegram (`{file_size_mb:.1f} MB`)...**"),
                reply_markup=None,
            )

            if kind == "audio":
                await client.send_audio(
                    chat_id=query.message.chat.id,
                    audio=filepath,
                    caption=caption,
                    title=(info.get("track") or info.get("title") or "Audio")[:64],
                    performer=(info.get("artist") or info.get("uploader") or "Unknown")[:64],
                    duration=int(info.get("duration") or 0),
                    reply_to_message_id=query.message.reply_to_message_id,
                )
            else:
                await client.send_video(
                    chat_id=query.message.chat.id,
                    video=filepath,
                    caption=caption,
                    duration=int(info.get("duration") or 0),
                    supports_streaming=True,
                    reply_to_message_id=query.message.reply_to_message_id,
                )

            cleanup_files(prefix)
            kb = build_format_keyboard(sid, heights, mode="main")
            await query.message.edit_text(
                render_media_card(info, mode="main", status_note="✅ **Sent!** Pick another format or close."),
                reply_markup=kb,
            )

        except Exception as e:
            cleanup_files(prefix)
            kb = build_format_keyboard(sid, heights, mode="main")
            await query.message.edit_text(
                render_media_card(
                    info,
                    mode="main",
                    status_note=f"❌ **Download/Upload Failed:**\n`{str(e)[:280]}`",
                ),
                reply_markup=kb,
            )
