import os
import subprocess
import shutil
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes

# ===== CONFIGURATION =====
TOKEN = os.environ.get("TOKEN")  # Token from environment variable
STREAMLINK_PATH = "streamlink"  # ffmpeg के बजाय streamlink
VIDEO_PATH = "video.mp4"
MAX_TELEGRAM_SIZE = 2 * 1024 * 1024 * 1024  # 2 GB
CHUNK_SIZE = 1024 * 1024 * 1024  # 1 GB प्रति chunk
COUNTER_FILE = "counter.txt"
# =========================

def get_next_number():
    if not os.path.exists(COUNTER_FILE):
        with open(COUNTER_FILE, "w") as f:
            f.write("85")
    with open(COUNTER_FILE, "r") as f:
        num = int(f.read().strip())
    next_num = num + 1
    with open(COUNTER_FILE, "w") as f:
        f.write(str(next_num))
    return f"{next_num:03}"

def get_caption(video_title):
    lecture_num = get_next_number()
    return (
        f"╭┈✰┈┈┈╮\n"
        f"{lecture_num}\n"
        "╰┈┈┈✰┈╯\n\n"
        f"📹 𝗩𝗜𝗗𝗘𝗢 𝗧𝗜𝗧𝗟𝗘 ➬  {video_title}\n\n"
        "🧿 𝗕𝗔𝗧𝗖𝗛 𝗡𝗔𝗠𝗘 ➲ LAKSHAYA JEE HINDI\n\n"
        "💎 𝗗𝗢𝗪𝗡𝗟𝗢𝗔𝗗 𝗕𝗬 ➫\n\n"
        "╔.★. .═════════════╗\n"
        " 𓇼Sumit kumawat𓇼 \n"
        "╚═════════════. .★.╝\n\n"
        "『────⟡Sumit kumawat⟡────』"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if url.startswith("http") and ".m3u8" in url:
        if not shutil.which(STREAMLINK_PATH):
            await update.message.reply_text("⚠️ Streamlink इस hosting पर install नहीं है।")
            return

        await update.message.reply_text("⏳ Download शुरू हो रहा है...")

        command = [
            STREAMLINK_PATH,
            url,
            "best",
            "-o",
            VIDEO_PATH
        ]

        process = subprocess.Popen(command, stderr=subprocess.PIPE, universal_newlines=True)
        process.wait()

        if process.returncode == 0 and os.path.exists(VIDEO_PATH):
            await update.message.reply_text("✅ Download पूरा हुआ! Local में save कर दिया गया।")

            size = os.path.getsize(VIDEO_PATH)
            video_title = os.path.basename(VIDEO_PATH)
            caption_text = get_caption(video_title)

            if size <= MAX_TELEGRAM_SIZE:
                try:
                    with open(VIDEO_PATH, 'rb') as vid:
                        await context.bot.send_document(
                            chat_id=update.effective_chat.id,
                            document=vid,
                            filename=video_title,
                            caption=caption_text
                        )
                except Exception as e:
                    await update.message.reply_text(f"⚠️ Telegram पर भेजने में समस्या: {e}")
            else:
                await update.message.reply_text("⚠️ फाइल 2GB से बड़ी है, ऑटो स्प्लिट हो रही है...")
                await split_and_send(VIDEO_PATH, update, context, caption_text)
        else:
            await update.message.reply_text("❌ Download fail हो गया।")
    else:
        await update.message.reply_text("कृपया सही .m3u8 लिंक भेजें।")

async def split_and_send(filepath, update, context, caption_text):
    part_num = 1
    try:
        with open(filepath, 'rb') as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                part_path = f"{filepath}.part{part_num}"
                with open(part_path, 'wb') as part_file:
                    part_file.write(chunk)

                await update.message.reply_text(f"📦 Part {part_num} upload हो रहा है...")
                try:
                    with open(part_path, 'rb') as p:
                        await context.bot.send_document(
                            chat_id=update.effective_chat.id,
                            document=p,
                            filename=os.path.basename(part_path),
                            caption=f"{caption_text}\n\n(Part {part_num})"
                        )
                except Exception as e:
                    await update.message.reply_text(f"⚠️ Part {part_num} भेजने में समस्या: {e}")

                os.remove(part_path)
                part_num += 1
    except Exception as e:
        await update.message.reply_text(f"⚠️ स्प्लिटिंग में समस्या: {e}")

if __name__ == "__main__":
    if not TOKEN:
        raise ValueError("⚠️ Telegram Bot Token not found. Set TOKEN environment variable.")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("✅ Bot चालू हो गया है...")
    app.run_polling()
