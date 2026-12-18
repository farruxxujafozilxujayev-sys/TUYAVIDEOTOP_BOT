 
import os
import asyncio
import tempfile
import glob
import logging
from urllib.parse import urlparse

import yt_dlp

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# LOG
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

BOT_TOKEN = os.getenv("BOT_TOKEN")

ALLOWED_DOMAINS = {
    "youtube.com",
    "youtu.be",
    "tiktok.com",
    "instagram.com",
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
        raise Exception("Video topilmadi.")

    return files[0]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Assalomu Alaykum! 👋\n\n"
        "🎬 Tuya 🐫Video yuklovchi botga xush kelibsiz!\n\n"
        "YouTube, TikTok yoki Instagram "
        "video havolasini yuboring."
    )


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not update.message or not update.message.text:
        return

    url = update.message.text.strip()
    parsed = urlparse(url)

    host = (parsed.hostname or "").lower()

    if parsed.scheme not in ("http", "https"):
        await update.message.reply_text(
            "Iltimos, to'g'ri video havolasini yuboring."
        )
        return

    if not any(
        host == domain or host.endswith("." + domain)
        for domain in ALLOWED_DOMAINS
    ):
        await update.message.reply_text(
            "Faqat YouTube, TikTok yoki Instagram "
            "havolalarini yuboring."
        )
        return

    message = await update.message.reply_text(
        "⏳ Video yuklanmoqda, kuting..."
    )

    try:
        with tempfile.TemporaryDirectory() as folder:

            file_path = await asyncio.to_thread(
                download_video, url, folder
            )

            await message.edit_text(
                "✅ Video tayyor! Yuborilmoqda..."
            )

            with open(file_path, "rb") as video_file:
                await update.message.reply_video(
                    video=video_file,
                    caption="🎬 Video tayyor!"
                )

            await message.delete()

    except Exception as e:
        logging.exception("Video yuklashda xato:")

        await message.edit_text(
            "❌ Video yuklab olinmadi.\n\n"
            "Havolani tekshiring yoki boshqa video yuboring."
        )


def main():

    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN sozlanmagan!")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_link
        )
    )

    print("Bot ishga tushdi!")

    app.run_polling()


if __name__ == "__main__":
    main()
