import os
import asyncio
import tempfile
import glob
from urllib.parse import urlparse

import yt_dlp
from telegram import Update, FSInputFile
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")

ALLOWED_DOMAINS = {
    "youtube.com", "www.youtube.com", "youtu.be",
    "tiktok.com", "www.tiktok.com", "vm.tiktok.com",
    "instagram.com", "www.instagram.com",
}


def download_video(url, folder):
    options = {
        "format": "best[filesize<45M][ext=mp4]/best[filesize<45M]/best[height<=720]",
        "outtmpl": os.path.join(folder, "video.%(ext)s"),
        "max_filesize": 45 * 1024 * 1024,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "merge_output_format": "mp4",
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])

    files = glob.glob(os.path.join(folder, "video.*"))
    if not files:
        raise Exception("Video topilmadi yoki yuklab bo'lmadi.")

    return files[0]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salom! 👋\n"
        "YouTube, TikTok yoki Instagram video havolasini yuboring."
    )


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    host = urlparse(url).hostname

    if not host or host.lower() not in ALLOWED_DOMAINS:
        await update.message.reply_text("Iltimos, to'g'ri video havolasini yuboring.")
        return

    message = await update.message.reply_text(
        "⏳ Video qidirilmoqda, kuting..."
    )

    try:
        with tempfile.TemporaryDirectory() as folder:
            file_path = await asyncio.to_thread(
                download_video, url, folder
            )

            await message.edit_text("✅ Video tayyor! Yuborilmoqda...")

            await update.message.reply_video(
                video=FSInputFile(file_path),
                caption="Video tayyor! 🎬"
            )

    except Exception:
        await message.edit_text(
            "Video yuklab olinmadi. Havola ochiq ekanini va "
            "yuklab olishga ruxsat borligini tekshiring."
        )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN sozlanmagan!")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link)
    )

    print("Bot ishga tushdi!")
    app.run_polling()


if name == "main":
    main()
