#!/usr/bin/env python3
"""
AI Voice Generator Telegram Bot
Runs FREE 24/7 on Railway / Render / Koyeb
No phone, no battery, no data needed!
"""

import os
import asyncio
import logging
import edge_tts
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# ─── CONFIG (uses environment variables — safe!) ───────────────────────────────
TOKEN = os.environ.get("TELEGRAM_TOKEN", "your_token_here")
# ──────────────────────────────────────────────────────────────────────────────

logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

VOICES = {
    "Male 1 (Guy)":         "en-US-GuyNeural",
    "Male 2 (Christopher)": "en-US-ChristopherNeural",
    "Male 3 (Ryan)":        "en-GB-RyanNeural",
    "Female 1 (Jenny)":     "en-US-JennyNeural",
    "Female 2 (Michelle)":  "en-US-MichelleNeural",
    "Female 3 (Sonia)":     "en-GB-SoniaNeural"
}

user_data = {}

def get_user_settings(user_id):
    if user_id not in user_data:
        user_data[user_id] = {
            'voice': 'en-US-JennyNeural',
            'speed': '+0%',
            'pitch': '+0Hz'
        }
    return user_data[user_id]

# ─── /start ───────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎙️ *AI Voice Generator Bot*\n\n"
        "✨ Send me any text and I'll turn it into a downloadable MP3!\n\n"
        "⚙️ Use /settings to change Voice or Speed.\n"
        "ℹ️ Use /help to see all commands.",
        parse_mode="Markdown"
    )

# ─── /help ────────────────────────────────────────────────────────────────────
async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 *Commands:*\n\n"
        "/start — Welcome message\n"
        "/settings — Change voice & speed\n"
        "/help — Show this message\n\n"
        "💬 Just send any text to generate voice!",
        parse_mode="Markdown"
    )

# ─── /settings ────────────────────────────────────────────────────────────────
async def settings_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    s = get_user_settings(user_id)

    keyboard = [
        [InlineKeyboardButton("👤 Change Voice Actor", callback_data="menu_voice")],
        [InlineKeyboardButton("⏩ Change Speed",        callback_data="menu_speed")],
        [InlineKeyboardButton("✅ Done",                callback_data="menu_done")]
    ]

    v_name = next((n for n, c in VOICES.items() if c == s['voice']), "Default")
    text = f"⚙️ *Current Settings:*\n🗣 Voice: {v_name}\n⚡ Speed: {s['speed']}"

    if update.message:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")
    else:
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

# ─── BUTTON CALLBACKS ─────────────────────────────────────────────────────────
async def handle_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data
    await query.answer()

    s = get_user_settings(user_id)

    if data == "menu_voice":
        kb = [[InlineKeyboardButton(name, callback_data=f"set_v_{code}")] for name, code in VOICES.items()]
        kb.append([InlineKeyboardButton("⬅️ Back", callback_data="back_to_main")])
        await query.edit_message_text("🎙️ Select a Voice Actor:", reply_markup=InlineKeyboardMarkup(kb))

    elif data == "menu_speed":
        speeds = ["-50%", "-25%", "+0%", "+25%", "+50%", "+100%"]
        kb = [[InlineKeyboardButton(sp, callback_data=f"set_s_{sp}")] for sp in speeds]
        kb.append([InlineKeyboardButton("⬅️ Back", callback_data="back_to_main")])
        await query.edit_message_text("⚡ Select Speed:", reply_markup=InlineKeyboardMarkup(kb))

    elif data == "back_to_main":
        await settings_menu(update, context)

    elif data.startswith("set_v_"):
        s['voice'] = data.replace("set_v_", "")
        await settings_menu(update, context)

    elif data.startswith("set_s_"):
        s['speed'] = data.replace("set_s_", "")
        await settings_menu(update, context)

    elif data == "menu_done":
        await query.edit_message_text("✅ Settings saved! Send me some text now.")

# ─── TEXT → VOICE ─────────────────────────────────────────────────────────────
async def generate_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text    = update.message.text
    user_id = update.effective_user.id
    s       = get_user_settings(user_id)

    if len(text) > 2000:
        await update.message.reply_text("⚠️ Too long! Please send less than 2000 characters.")
        return

    status_msg = await update.message.reply_text("⏳ Generating audio...")
    output_file = f"/tmp/voice_{user_id}.mp3"   # /tmp works on all cloud servers

    try:
        communicate = edge_tts.Communicate(text, s['voice'], rate=s['speed'], pitch=s['pitch'])
        await communicate.save(output_file)

        v_short = s['voice'].split('-')[2]

        with open(output_file, 'rb') as audio:
            await update.message.reply_audio(
                audio=audio,
                title="AI Voice",
                performer="AI Voice Bot",
                filename="AI_Voice.mp3",
                caption=(
                    f"✅ *Done!*\n"
                    f"🗣 Voice: {v_short}\n"
                    f"⚡ Speed: {s['speed']}"
                ),
                parse_mode="Markdown"
            )

        await status_msg.delete()

    except Exception as e:
        logging.error(f"TTS Error: {e}")
        await status_msg.edit_text(f"❌ Error: {str(e)}")

    finally:
        if os.path.exists(output_file):
            os.remove(output_file)

# ─── MAIN ─────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    if TOKEN == "your_token_here":
        print("❌ Please set TELEGRAM_TOKEN environment variable!")
        exit(1)

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start",    start))
    app.add_handler(CommandHandler("help",     help_cmd))
    app.add_handler(CommandHandler("settings", settings_menu))
    app.add_handler(CallbackQueryHandler(handle_callbacks))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), generate_voice))

    print("🎙️ AI Voice Bot is LIVE!")
    print("   Running 24/7 on cloud...")

    app.run_polling(drop_pending_updates=True)
