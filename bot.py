import os
import json
import logging
from datetime import datetime, date
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes, ConversationHandler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("BOT_TOKEN", "8711153724:AAFS0Z9Ohn_s1KBcNf-9l017aZyMOreWtLU")
DATA_FILE = "data.json"

# ═══ MA'LUMOTLAR ═══
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "bosh_admin": [],
        "admin": [],
        "ishchilar": {},
        "davomat": {}
    }

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_role(user_id, data):
    uid = str(user_id)
    if uid in [str(x) for x in data["bosh_admin"]]:
        return "bosh_admin"
    if uid in [str(x) for x in data["admin"]]:
        return "admin"
    for ism, info in data["ishchilar"].items():
        if str(info.get("telegram_id")) == uid:
            return "ishchi"
    return None

def get_worker_name(user_id, data):
    for ism, info in data["ishchilar"].items():
        if str(info.get("telegram_id")) == str(user_id):
            return ism
    return None

# ═══ BOSHLASH ═══
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    uid = str(update.effective_user.id)
    role = get_role(update.effective_user.id, data)

    # Birinchi marta ishga tushganda bosh admin o'rnatish
    if not data["bosh_admin"]:
        data["bosh_admin"].append(int(uid))
        save_data(data)
        await update.message.reply_text(
            "✅ Siz *Bosh Admin* sifatida ro'yxatdan o'tdingiz!\n\n"
            "Buyruqlar:\n"
            "/admin\\_qosh - Admin qo'shish\n"
            "/ishchi\\_qosh - Ishchi qo'shish\n"
            "/ishchilar - Barcha ishchilar\n"
            "/hisobot - Umumiy hisobot",
            parse_mode="Markdown"
        )
        return

    if role == "bosh_admin":
        await show_bosh_admin_menu(update)
    elif role == "admin":
        await show_admin_menu(update)
    elif role == "ishchi":
        name = get_worker_name(update.effective_user.id, data)
        await show_ishchi_menu(update, name)
    else:
        await update.message.reply_text(
            "👋 Salom! Siz ro'yxatdan o'tmagansiz.\n"
            "Admin bilan bog'laning."
        )

async def show_bosh_admin_menu(update):
    keyboard = [
        ["👥 Ishchilar ro'yxati", "➕ Ishchi qo'shish"],
        ["👨‍💼 Admin qo'shish", "📊 Umumiy hisobot"],
        ["📅 Bugungi davomat", "💰 Oylik hisob"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        "👑 *Bosh Admin Paneli*\n\nNimani qilmoqchisiz?",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

async def show_admin_menu(update):
    keyboard = [
        ["✅ Davomat belgilash", "📋 Ishchilar ro'yxati"],
        ["📅 Bugungi davomat", "📊 Haftalik hisobot"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        "👨‍💼 *Admin Paneli*\n\nNimani qilmoqchisiz?",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

async def show_ishchi_menu(update, name):
    keyboard = [
        ["📊 Mening davomatim"],
        ["📅 Haftalik hisobot", "📆 Oylik hisobot"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        f"👷 Salom, *{name}*!\n\nO'z ma'lumotlaringizni ko'ring:",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

# ═══ ISHCHI QO'SHISH ═══
ISHCHI_ISM, ISHCHI_SMENA, ISHCHI_PAROL = range(3)

async def ishchi_qosh_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    role = get_role(update.effective_user.id, data)
    if role not in ["bosh_admin", "admin"]:
        await update.message.reply_text("❌ Ruxsat yo'q!")
        return ConversationHandler.END
    await update.message.reply_text("👷 Ishchining ismini kiriting:")
    return ISHCHI_ISM

async def ishchi_ism(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["yangi_ism"] = update.message.text.strip()
    keyboard = [["Kunduz (08:00-17:00)", "Noch (20:00-08:00)"], ["Erkin smena"]]
    await update.message.reply_text(
        "⏰ Smena turini tanlang:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )
    return ISHCHI_SMENA

async def ishchi_smena(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["smena"] = update.message.text.strip()
    await update.message.reply_text("🔑 Ishchi uchun parol o'rnating (raqam yoki so'z):")
    return ISHCHI_PAROL

async def ishchi_parol(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    ism = context.user_data["yangi_ism"]
    smena = context.user_data["smena"]
    parol = update.message.text.strip()

    data["ishchilar"][ism] = {
        "smena": smena,
        "parol": parol,
        "telegram_id": None,
        "qoshilgan": str(date.today())
    }
    save_data(data)

    await update.message.reply_text(
        f"✅ *{ism}* muvaffaqiyatli qo'shildi!\n\n"
        f"📋 Smena: {smena}\n"
        f"🔑 Parol: `{parol}`\n\n"
        f"Ishchi botga `/start` yozib, parolini kiritsin.",
        parse_mode="Markdown"
    )
    await show_bosh_admin_menu(update) if get_role(update.effective_user.id, data) == "bosh_admin" else await show_admin_menu(update)
    return ConversationHandler.END

# ═══ ISHCHI KIRISH (PAROL) ═══
PAROL_KIRISH = range(1)

async def kirish_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔑 Parolingizni kiriting:")
    return PAROL_KIRISH

async def parol_tekshir(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    parol = update.message.text.strip()
    uid = update.effective_user.id

    for ism, info in data["ishchilar"].items():
        if info.get("parol") == parol:
            if info.get("telegram_id") and str(info["telegram_id"]) != str(uid):
                await update.message.reply_text("❌ Bu parol boshqa foydalanuvchiga tegishli!")
                return ConversationHandler.END
            data["ishchilar"][ism]["telegram_id"] = uid
            save_data(data)
            await update.message.reply_text(f"✅ Xush kelibsiz, *{ism}*!", parse_mode="Markdown")
            await show_ishchi_menu(update, ism)
            return ConversationHandler.END

    await update.message.reply_text("❌ Parol noto'g'ri! Qayta urinib ko'ring yoki admin bilan bog'laning.")
    return ConversationHandler.END

# ═══ DAVOMAT BELGILASH ═══
DAVOMAT_ISHCHI, DAVOMAT_TURI, DAVOMAT_SOAT = range(3)

async def davomat_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    role = get_role(update.effective_user.id, data)
    if role not in ["bosh_admin", "admin"]:
        await update.message.reply_text("❌ Ruxsat yo'q!")
        return ConversationHandler.END

    ishchilar = list(data["ishchilar"].keys())
    if not ishchilar:
        await update.message.reply_text("❌ Hali ishchi qo'shilmagan!")
        return ConversationHandler.END

    keyboard = [[ism] for ism in ishchilar]
    keyboard.append(["❌ Bekor qilish"])
    await update.message.reply_text(
        "👷 Qaysi ishchi uchun davomat belgilaysiz?",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )
    return DAVOMAT_ISHCHI

async def davomat_ishchi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "❌ Bekor qilish":
        return ConversationHandler.END
    context.user_data["davomat_ishchi"] = update.message.text.strip()
    keyboard = [
        ["✅ Keldi", "🌙 Noch smena"],
        ["🤒 Kasal", "🏖 Ta'til"],
        ["❌ Kelmadi"]
    ]
    await update.message.reply_text(
        f"*{context.user_data['davomat_ishchi']}* uchun holat tanlang:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        parse_mode="Markdown"
    )
    return DAVOMAT_TURI

async def davomat_turi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    holat = update.message.text.strip()
    context.user_data["davomat_holat"] = holat

    if holat in ["✅ Keldi", "🌙 Noch smena"]:
        await update.message.reply_text(
            "⏰ Ish vaqtini kiriting (masalan: 08:00-17:00 yoki 20:00-08:00):"
        )
        return DAVOMAT_SOAT
    else:
        # Ta'til yoki kasal - soat kerak emas
        await save_davomat(update, context, soat=None)
        return ConversationHandler.END

async def davomat_soat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["davomat_soat"] = update.message.text.strip()
    await save_davomat(update, context, soat=context.user_data["davomat_soat"])
    return ConversationHandler.END

async def save_davomat(update, context, soat):
    data = load_data()
    ism = context.user_data["davomat_ishchi"]
    holat = context.user_data["davomat_holat"]
    bugun = str(date.today())

    if bugun not in data["davomat"]:
        data["davomat"][bugun] = {}

    data["davomat"][bugun][ism] = {
        "holat": holat,
        "soat": soat,
        "vaqt": datetime.now().strftime("%H:%M")
    }
    save_data(data)

    soat_text = f"\n⏰ Vaqt: {soat}" if soat else ""
    await update.message.reply_text(
        f"✅ Davomat saqlandi!\n\n"
        f"👷 Ishchi: *{ism}*\n"
        f"📋 Holat: {holat}{soat_text}\n"
        f"📅 Sana: {bugun}",
        parse_mode="Markdown"
    )

    role = get_role(update.effective_user.id, data)
    if role == "bosh_admin":
        await show_bosh_admin_menu(update)
    else:
        await show_admin_menu(update)

# ═══ BUGUNGI DAVOMAT ═══
async def bugungi_davomat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    role = get_role(update.effective_user.id, data)
    if role not in ["bosh_admin", "admin"]:
        await update.message.reply_text("❌ Ruxsat yo'q!")
        return

    bugun = str(date.today())
    bugungi = data["davomat"].get(bugun, {})

    if not bugungi:
        await update.message.reply_text(f"📅 {bugun} - Hali davomat kiritilmagan.")
        return

    text = f"📅 *{bugun} davomati:*\n\n"
    for ism, info in bugungi.items():
        soat = f" ({info['soat']})" if info.get('soat') else ""
        text += f"• {ism}: {info['holat']}{soat}\n"

    # Kelmaganlar
    barcha = set(data["ishchilar"].keys())
    kelganlar = set(bugungi.keys())
    kelmaganlar = barcha - kelganlar
    if kelmaganlar:
        text += f"\n❓ Belgilanmagan: {', '.join(kelmaganlar)}"

    await update.message.reply_text(text, parse_mode="Markdown")

# ═══ ISHCHI O'Z DAVOMATI ═══
async def mening_davomatim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    uid = update.effective_user.id
    ism = get_worker_name(uid, data)
    if not ism:
        await update.message.reply_text("❌ Siz ro'yxatdan o'tmagansiz. /kirish yozing.")
        return

    # So'nggi 7 kun
    text = f"📊 *{ism} - So'nggi davomatlar:*\n\n"
    jami_soat = 0
    kelgan_kun = 0

    for kun, davom in sorted(data["davomat"].items(), reverse=True)[:30]:
        if ism in davom:
            info = davom[ism]
            soat_text = ""
            if info.get("soat") and "-" in info["soat"]:
                try:
                    bosh, oxir = info["soat"].split("-")
                    bh, bm = map(int, bosh.strip().split(":"))
                    oh, om = map(int, oxir.strip().split(":"))
                    soat = (oh * 60 + om - bh * 60 - bm) / 60
                    if soat < 0:
                        soat += 24
                    jami_soat += soat
                    soat_text = f" | {soat:.0f}s"
                except:
                    pass
            if info["holat"] in ["✅ Keldi", "🌙 Noch smena"]:
                kelgan_kun += 1
            text += f"📅 {kun}: {info['holat']}{soat_text}\n"

    text += f"\n📈 Jami: {kelgan_kun} kun | {jami_soat:.0f} soat"
    await update.message.reply_text(text, parse_mode="Markdown")

# ═══ HAFTALIK HISOBOT ═══
async def haftalik_hisobot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    uid = update.effective_user.id
    role = get_role(uid, data)

    if role == "ishchi":
        ism = get_worker_name(uid, data)
        await ishchi_hisobot(update, data, ism, "hafta")
    elif role in ["bosh_admin", "admin"]:
        await admin_hisobot(update, data, "hafta")

async def oylik_hisobot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    uid = update.effective_user.id
    role = get_role(uid, data)

    if role == "ishchi":
        ism = get_worker_name(uid, data)
        await ishchi_hisobot(update, data, ism, "oy")
    elif role in ["bosh_admin", "admin"]:
        await admin_hisobot(update, data, "oy")

async def ishchi_hisobot(update, data, ism, tur):
    bugun = date.today()
    if tur == "hafta":
        boshlanish = bugun.replace(day=bugun.day - bugun.weekday())
        sarlavha = "Haftalik"
    else:
        boshlanish = bugun.replace(day=1)
        sarlavha = "Oylik"

    text = f"📊 *{ism} - {sarlavha} hisobot:*\n\n"
    jami_soat = 0
    kelgan = 0
    kelmagan = 0
    kasal = 0
    tatil = 0

    for kun, davom in data["davomat"].items():
        try:
            kun_date = date.fromisoformat(kun)
        except:
            continue
        if kun_date < boshlanish or kun_date > bugun:
            continue
        if ism not in davom:
            continue
        info = davom[ism]
        holat = info["holat"]
        if holat in ["✅ Keldi", "🌙 Noch smena"]:
            kelgan += 1
            if info.get("soat") and "-" in info["soat"]:
                try:
                    bosh, oxir = info["soat"].split("-")
                    bh, bm = map(int, bosh.strip().split(":"))
                    oh, om = map(int, oxir.strip().split(":"))
                    soat = (oh * 60 + om - bh * 60 - bm) / 60
                    if soat < 0:
                        soat += 24
                    jami_soat += soat
                except:
                    pass
        elif holat == "❌ Kelmadi":
            kelmagan += 1
        elif holat == "🤒 Kasal":
            kasal += 1
        elif holat == "🏖 Ta'til":
            tatil += 1

    text += f"✅ Kelgan: {kelgan} kun\n"
    text += f"❌ Kelmagan: {kelmagan} kun\n"
    text += f"🤒 Kasal: {kasal} kun\n"
    text += f"🏖 Ta'til: {tatil} kun\n"
    text += f"⏰ Jami soat: {jami_soat:.1f} soat"

    await update.message.reply_text(text, parse_mode="Markdown")

async def admin_hisobot(update, data, tur):
    bugun = date.today()
    if tur == "hafta":
        boshlanish = bugun.replace(day=bugun.day - bugun.weekday())
        sarlavha = "Haftalik"
    else:
        boshlanish = bugun.replace(day=1)
        sarlavha = "Oylik"

    text = f"📊 *{sarlavha} umumiy hisobot:*\n\n"

    for ism in data["ishchilar"]:
        kelgan = 0
        jami_soat = 0
        for kun, davom in data["davomat"].items():
            try:
                kun_date = date.fromisoformat(kun)
            except:
                continue
            if kun_date < boshlanish or kun_date > bugun:
                continue
            if ism not in davom:
                continue
            info = davom[ism]
            if info["holat"] in ["✅ Keldi", "🌙 Noch smena"]:
                kelgan += 1
                if info.get("soat") and "-" in info["soat"]:
                    try:
                        bosh, oxir = info["soat"].split("-")
                        bh, bm = map(int, bosh.strip().split(":"))
                        oh, om = map(int, oxir.strip().split(":"))
                        soat = (oh * 60 + om - bh * 60 - bm) / 60
                        if soat < 0:
                            soat += 24
                        jami_soat += soat
                    except:
                        pass
        text += f"👷 *{ism}*: {kelgan} kun | {jami_soat:.0f} soat\n"

    await update.message.reply_text(text, parse_mode="Markdown")

# ═══ ISHCHILAR RO'YXATI ═══
async def ishchilar_royxati(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    role = get_role(update.effective_user.id, data)
    if role not in ["bosh_admin", "admin"]:
        await update.message.reply_text("❌ Ruxsat yo'q!")
        return

    if not data["ishchilar"]:
        await update.message.reply_text("📋 Hali ishchi qo'shilmagan.")
        return

    text = "👥 *Ishchilar ro'yxati:*\n\n"
    for ism, info in data["ishchilar"].items():
        ulangan = "✅" if info.get("telegram_id") else "❌"
        text += f"{ulangan} *{ism}*\n"
        text += f"   ⏰ Smena: {info['smena']}\n"
        text += f"   🔑 Parol: `{info['parol']}`\n\n"

    await update.message.reply_text(text, parse_mode="Markdown")

# ═══ ADMIN QO'SHISH ═══
ADMIN_ID = range(1)

async def admin_qosh_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if get_role(update.effective_user.id, data) != "bosh_admin":
        await update.message.reply_text("❌ Faqat Bosh Admin qo'sha oladi!")
        return ConversationHandler.END
    await update.message.reply_text(
        "👨‍💼 Admin qo'shish uchun uning Telegram ID sini kiriting.\n\n"
        "ID ni bilish uchun: @userinfobot ga /start yozing"
    )
    return ADMIN_ID

async def admin_id_kirish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    try:
        new_admin_id = int(update.message.text.strip())
        if new_admin_id not in data["admin"]:
            data["admin"].append(new_admin_id)
            save_data(data)
            await update.message.reply_text(f"✅ Admin qo'shildi! ID: `{new_admin_id}`", parse_mode="Markdown")
        else:
            await update.message.reply_text("ℹ️ Bu foydalanuvchi allaqachon admin!")
    except ValueError:
        await update.message.reply_text("❌ Noto'g'ri ID! Faqat raqam kiriting.")
    await show_bosh_admin_menu(update)
    return ConversationHandler.END

# ═══ XABARLARNI QAYTA ISHLASH ═══
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    data = load_data()
    role = get_role(update.effective_user.id, data)

    if text == "👥 Ishchilar ro'yxati" or text == "📋 Ishchilar ro'yxati":
        await ishchilar_royxati(update, context)
    elif text == "📅 Bugungi davomat":
        await bugungi_davomat(update, context)
    elif text == "📊 Umumiy hisobot" or text == "📊 Haftalik hisobot":
        await haftalik_hisobot(update, context)
    elif text == "💰 Oylik hisob" or text == "📆 Oylik hisobot":
        await oylik_hisobot(update, context)
    elif text == "📊 Mening davomatim":
        await mening_davomatim(update, context)
    elif role in ["bosh_admin", "admin"]:
        await show_bosh_admin_menu(update) if role == "bosh_admin" else await show_admin_menu(update)
    elif role == "ishchi":
        ism = get_worker_name(update.effective_user.id, data)
        await show_ishchi_menu(update, ism)
    else:
        await update.message.reply_text("Iltimos /start yozing yoki /kirish orqali tizimga kiring.")

# ═══ ASOSIY ═══
def main():
    app = Application.builder().token(TOKEN).build()

    # Ishchi qo'shish
    ishchi_conv = ConversationHandler(
        entry_points=[
            CommandHandler("ishchi_qosh", ishchi_qosh_start),
            MessageHandler(filters.Regex("^➕ Ishchi qo'shish$"), ishchi_qosh_start),
            MessageHandler(filters.Regex("^✅ Davomat belgilash$"), davomat_start),
        ],
        states={
            ISHCHI_ISM: [MessageHandler(filters.TEXT & ~filters.COMMAND, ishchi_ism)],
            ISHCHI_SMENA: [MessageHandler(filters.TEXT & ~filters.COMMAND, ishchi_smena)],
            ISHCHI_PAROL: [MessageHandler(filters.TEXT & ~filters.COMMAND, ishchi_parol)],
        },
        fallbacks=[CommandHandler("start", start)]
    )

    davomat_conv = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^✅ Davomat belgilash$"), davomat_start),
        ],
        states={
            DAVOMAT_ISHCHI: [MessageHandler(filters.TEXT & ~filters.COMMAND, davomat_ishchi)],
            DAVOMAT_TURI: [MessageHandler(filters.TEXT & ~filters.COMMAND, davomat_turi)],
            DAVOMAT_SOAT: [MessageHandler(filters.TEXT & ~filters.COMMAND, davomat_soat)],
        },
        fallbacks=[CommandHandler("start", start)]
    )

    kirish_conv = ConversationHandler(
        entry_points=[CommandHandler("kirish", kirish_start)],
        states={
            PAROL_KIRISH: [MessageHandler(filters.TEXT & ~filters.COMMAND, parol_tekshir)],
        },
        fallbacks=[CommandHandler("start", start)]
    )

    admin_conv = ConversationHandler(
        entry_points=[
            CommandHandler("admin_qosh", admin_qosh_start),
            MessageHandler(filters.Regex("^👨‍💼 Admin qo'shish$"), admin_qosh_start),
        ],
        states={
            ADMIN_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_id_kirish)],
        },
        fallbacks=[CommandHandler("start", start)]
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(ishchi_conv)
    app.add_handler(davomat_conv)
    app.add_handler(kirish_conv)
    app.add_handler(admin_conv)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))  

    print("Bot ishga tushdi! ✅")
    app.run_polling()

if __name__ == "__main__":
    main()
