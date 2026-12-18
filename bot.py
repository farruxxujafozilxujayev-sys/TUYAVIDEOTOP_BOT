
import os
import re
import glob
import shutil
import asyncio
import logging
import tempfile

import yt_dlp

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# =====================================
# 1. BOT SOZLAMALARI
# =====================================

BOT_TOKEN = os.getenv("BOT_TOKEN")

MAX_FILE_SIZE = 49 * 1024 * 1024
MAX_CONCURRENT_DOWNLOADS = 3

DOWNLOAD_SEMAPHORE = asyncio.Semaphore(
    MAX_CONCURRENT_DOWNLOADS
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)


# =====================================
# 2. HAVOLANI ANIQLASH
# =====================================

def get_url(text):
    if not text:
        return None

    match = re.search(
        r"https?://[^\s<>]+",
        text
    )

    if not match:
        return None

    url = match.group(0).rstrip(".,!?)]}'\"")

    return url


# =====================================
# 3. VIDEONI YUKLAB OLISH
# =====================================

def download_video(url):

    temp_dir = tempfile.mkdtemp(
        prefix="tuya_video_"
    )

    try:

        options = {
            "outtmpl": os.path.join(
                temp_dir,
                "%(id)s.%(ext)s"
            ),

            "format": "best[ext=mp4]/best",

            "merge_output_format": "mp4",

            "noplaylist": True,

            "quiet": True,

            "no_warnings": True,

            "ignoreerrors": False,

            "retries": 3,

            "fragment_retries": 3,

            "socket_timeout": 30,

            "restrictfilenames": True,

            "overwrites": True,
        }

        with yt_dlp.YoutubeDL(options) as ydl:

            info = ydl.extract_info(
                url,
                download=True
            )

            if not info:
                raise Exception(
                    "Video haqida ma'lumot olinmadi"
                )

            title = info.get(
                "title",
                "Video"
            )

        # Yuklangan videoni topish
        video_files = []

        for extension in [
            "mp4",
            "mkv",
            "webm",
            "mov",
            "m4v"
        ]:

            video_files.extend(
                glob.glob(
                    os.path.join(
                        temp_dir,
                        f"*.{extension}"
                    )
                )
            )

        if not video_files:
            raise Exception(
                "Yuklangan video fayli topilmadi"
            )

        video_path = max(
            video_files,
            key=os.path.getsize
        )

        # Fayl hajmini tekshirish
        file_size = os.path.getsize(
            video_path
        )

        if file_size > MAX_FILE_SIZE:

            raise Exception(
                "Video hajmi Telegram bot limiti uchun katta"
            )

        return video_path, title, temp_dir

    except Exception:

        shutil.rmtree(
            temp_dir,
            ignore_errors=True
        )

        raise


# =====================================
# 4. /START BUYRUG'I
# =====================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    text = (
        "👋 Assalomu alaykum!\n\n"
        "🎬 TUYA 🐫 VIDEO TOP botiga xush kelibsiz!\n\n"
        "📥 Videoni yuklab olish uchun "
        "YouTube, TikTok, Instagram yoki "
        "Facebook havolasini yuboring.\n\n"
        "🚀 Havolani yuboring — videoni "
        "tayyorlab beramiz!"
    )

    await update.message.reply_text(text)


# =====================================
# 5. VIDEO YUKLASH FUNKSIYASI
# =====================================

async def handle_video(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    message = update.message

    if not message or not message.text:
        return

    url = get_url(message.text)

    if not url:

        await message.reply_text(
            "❌ Havola topilmadi.\n\n"
            "Iltimos, video havolasini yuboring."
        )

        return

    status = await message.reply_text(
        "⏳ Video yuklanmoqda...\n"
        "Iltimos, biroz kuting."
    )

    temp_dir = None

    try:

        async with DOWNLOAD_SEMAPHORE:

            video_path, title, temp_dir = (
                await asyncio.to_thread(
                    download_video,
                    url
                )
            )

            await status.edit_text(
                "📤 Video tayyor!\n"
                "Telegramga yuborilmoqda..."
            )

            with open(video_path, "rb") as video:

                await message.reply_video(
                    video=video,
                    caption=(
                        f"✅ Video muvaffaqiyatli yuklandi!\n\n"
                        f"🎬 {title[:700]}"
                    ),
                    supports_streaming=True,
                    read_timeout=180,
                    write_timeout=180,
                    connect_timeout=30
                )

            await status.delete()

    except Exception as error:

        logger.exception(
            "Video yuklashda xatolik"
        )

        error_text = str(error).lower()

        if "telegram bot limiti" in error_text:

            user_message = (
                "❌ Video hajmi juda katta.\n"
                "Kichikroq videoni yuborib ko‘ring."
            )

        elif "unsupported url" in error_text:

            user_message = (
                "❌ Bu havolani qo‘llab-quvvatlab bo‘lmadi.\n"
                "Boshqa video havolasini yuboring."
            )

        else:

            user_message = (
                "❌ Video yuklab olinmadi.\n\n"
                "Havolani tekshiring yoki boshqa "
                "video yuboring."
            )

        try:

            await status.edit_text(
                user_message
            )

        except Exception:

            await message.reply_text(
                user_message
            )

    finally:

        if temp_dir:

            shutil.rmtree(
                temp_dir,
                ignore_errors=True
            )


# =====================================
# 6. XATO XABARLARINI USHLASH
# =====================================

async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE
):

    logger.error(
        "Botda kutilmagan xatolik:",
        exc_info=context.error
    )


# =====================================
# 7. BOTNI ISHGA TUSHIRISH
# =====================================

def main():

    if not BOT_TOKEN:

        raise RuntimeError(
            "BOT_TOKEN topilmadi! "
            "GitHub Secrets ichiga BOT_TOKEN kiriting."
        )

    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    application.add_handler(
        CommandHandler(
            "start",
            start
        )
    )

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_video
        )
    )

    application.add_error_handler(
        error_handler
    )

    logger.info(
        "TUYA KÖRDIM BOT ISHGA TUSHDI"
    )

    application.run_polling(
        drop_pending_updates=True
    )


# =====================================
# 8. DASTURNI BOSHLASH
# =====================================

if __name__ == "__main__":
    main()
