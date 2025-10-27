import os
import json
import random
from dotenv import load_dotenv
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters, ContextTypes
)

# === ENV yuklash ===
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
PAYMENT_USERNAME = os.getenv("PAYMENT_USERNAME")
CHANNEL_SOURCE_ID = os.getenv("CHANNEL_SOURCE_ID")
REQUIRED_CHANNELS = os.getenv("REQUIRED_CHANNELS", "").split(",")

DATA_FILE = "bot_data.json"

# === JSON saqlovchi funksiya ===
def load_data():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump({"premium_users": [], "coupons": []}, f)
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

data = load_data()

# === Majburiy obuna tekshiruvi ===
async def check_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    for channel in REQUIRED_CHANNELS:
        try:
            member = await context.bot.get_chat_member(channel, user_id)
            if member.status not in ["member", "administrator", "creator"]:
                return False
        except:
            return False
    return True

# === Start komandasi ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    subscribed = await check_subscription(update, context)
    if not subscribed:
        keyboard = [[InlineKeyboardButton("Obuna bo'lish", url=f"https://t.me/{ch.replace('@','')}")] for ch in REQUIRED_CHANNELS]
        await update.message.reply_text("Botdan foydalanish uchun quyidagi kanallarga obuna bo‘ling:", reply_markup=InlineKeyboardMarkup(keyboard))
        return
    
    keyboard = [
        [InlineKeyboardButton("🎬 Kinolar", callback_data="films")],
        [InlineKeyboardButton("💎 Premium sotib olish", callback_data="buy_premium")]
    ]
    await update.message.reply_text(f"Salom, {user.first_name}! Kino botga xush kelibsiz!", reply_markup=InlineKeyboardMarkup(keyboard))

# === Kino menyusi ===
async def films_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("Kino raqamini yuboring (masalan: 1, 2, 3...)")

# === Premium sotib olish ===
async def buy_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text(
        f"💎 Premium olish uchun @{PAYMENT_USERNAME} bilan bog‘laning."
    )

# === Kino yuborish ===
async def send_film(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    msg = update.message.text.strip()
    if not msg.isdigit():
        return
    film_id = int(msg)

    is_premium = user_id in data["premium_users"]
    tag = "#hd" if is_premium else "#sd"
    try:
        await context.bot.copy_message(
            chat_id=user_id,
            from_chat_id=CHANNEL_SOURCE_ID,
            message_id=film_id
        )
        await update.message.reply_text(f"{tag} versiya yuborildi.")
    except Exception as e:
        await update.message.reply_text("Xatolik: Kino topilmadi yoki mavjud emas.")
        print(e)

# === Admin panel ===
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != ADMIN_ID:
        await update.message.reply_text("Sizda admin huquqi yo‘q.")
        return

    keyboard = [
        [InlineKeyboardButton("🎟 Kupon yaratish", callback_data="create_coupon")],
        [InlineKeyboardButton("👥 Premiumlar ro‘yxati", callback_data="list_premium")],
        [InlineKeyboardButton("📊 Statistika", callback_data="stats")]
    ]
    await update.message.reply_text("Admin panel:", reply_markup=InlineKeyboardMarkup(keyboard))

# === Kupon yaratish ===
async def create_coupon(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    coupon = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", k=16))
    data["coupons"].append(coupon)
    save_data(data)
    await query.message.reply_text(f"Yangi kupon yaratildi:\n`{coupon}`", parse_mode="Markdown")

# === Callback handler ===
async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data_call = query.data

    if data_call == "films":
        await films_menu(update, context)
    elif data_call == "buy_premium":
        await buy_premium(update, context)
    elif data_call == "create_coupon":
        await create_coupon(update, context)
    elif data_call == "list_premium":
        users = "\n".join(map(str, data["premium_users"])) or "Bo‘sh"
        await query.message.reply_text(f"Premium foydalanuvchilar:\n{users}")
    elif data_call == "stats":
        await query.message.reply_text(f"👥 Premium: {len(data['premium_users'])}\n🎟 Kuponlar: {len(data['coupons'])}")

# === Asosiy funksiya ===
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("adminpanel", admin_panel))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, send_film))
    app.add_handler(CallbackQueryHandler(callback_handler))

    print("✅ Kino bot ishga tushdi.")
    app.run_polling()

if __name__ == "__main__":
    main()