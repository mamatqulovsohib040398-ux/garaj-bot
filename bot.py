import os
import json
import logging
from datetime import datetime, date, timedelta
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (Application, CommandHandler, MessageHandler,
                          filters, ContextTypes, ConversationHandler)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("BOT_TOKEN", "8711153724:AAFS0Z9Ohn_s1KBcNf-9l017aZyMOreWtLU")
DATA_FILE = "data.json"

# ════════════════════════════════════════
#  MA'LUMOTLAR
# ════════════════════════════════════════
def load():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"nazoratchi": [], "adminlar": [], "ishchilar": {}, "davomat": {}}

def dump(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

def role(uid):
    d = load()
    uid = str(uid)
    if uid in [str(x) for x in d["nazoratchi"]]:
        return "nazoratchi"
    if uid in [str(x) for x in d["adminlar"]]:
        return "admin"
    for ism, info in d["ishchilar"].items():
        if str(info.get("telegram_id")) == uid:
            return "ishchi"
    return None

def ishchi_ismi(uid):
    d = load()
    for ism, info in d["ishchilar"].items():
        if str(info.get("telegram_id")) == str(uid):
            return ism
    return None

def soat_hisob(bosh, oxir):
    try:
        bh, bm = map(int, bosh.strip().split(":"))
        oh, om = map(int, oxir.strip().split(":"))
        s = (oh * 60 + om - bh * 60 - bm) / 60
        if s < 0:
            s += 24
        return round(s, 1)
    except:
        return 0

# ════════════════════════════════════════
#  MENYULAR
# ════════════════════════════════════════
async def nazoratchi_menu(update):
    kb = [
        ["👷 Ishchi qo'shish", "🧑‍💻 Admin qo'shish"],
        ["📋 Ishchilar ro'yxati", "👥 Adminlar ro'yxati"],
        ["📊 Barcha hisobot", "📅 Bugungi davomat"],
        ["📆 Oylik hisobot", "📈 Yillik hisobot"],
        ["⚙️ Ishchini bloklash", "🔑 Parol o'zgartirish"]
    ]
    await update.message.reply_text(
        "👑 *Nazoratchi Paneli*",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True),
        parse_mode="Markdown"
    )

async def admin_menu(update):
    kb = [
        ["✅ Davomat belgilash"],
        ["📅 Bugungi davomat", "📊 Haftalik hisobot"],
        ["📋 Ishchilar ro'yxati"]
    ]
    await update.message.reply_text(
        "🧑‍💻 *Admin Paneli*",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True),
        parse_mode="Markdown"
    )

async def ishchi_menu(update, ism):
    kb = [
        ["📊 Mening davomatim"],
        ["📅 Haftalik hisobot", "📆 Oylik hisobot"],
        ["📈 Yillik hisobot", "⏰ Ishlagan soatlar"]
    ]
    await update.message.reply_text(
        f"👷 Salom, *{ism}*!",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True),
        parse_mode="Markdown"
    )

# ════════════════════════════════════════
#  START
# ════════════════════════════════════════
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    uid = str(update.effective_user.id)
    r = role(uid)

    if not d["nazoratchi"]:
        d["nazoratchi"].append(int(uid))
        dump(d)
        await update.message.reply_text("✅ Siz *Nazoratchi* sifatida ro'yxatdan o'tdingiz!", parse_mode="Markdown")
        await nazoratchi_menu(update)
        return

    if r == "nazoratchi":
        await nazoratchi_menu(update)
    elif r == "admin":
        await admin_menu(update)
    elif r == "ishchi":
        await ishchi_menu(update, ishchi_ismi(uid))
    else:
        await update.message.reply_text(
            "👋 Salom! Botga kirish uchun parolingizni kiriting:\n\n/kirish"
        )

# ════════════════════════════════════════
#  ISHCHI KIRISH
# ════════════════════════════════════════
PAROL = 0

async def kirish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔑 Parolingizni kiriting:")
    return PAROL

async def parol_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    parol = update.message.text.strip()
    uid = update.effective_user.id

    for ism, info in d["ishchilar"].items():
        if info.get("parol") == parol and not info.get("bloklangan"):
            if info.get("telegram_id") and str(info["telegram_id"]) != str(uid):
                await update.message.reply_text("❌ Bu parol boshqa foydalanuvchiga tegishli!")
                return ConversationHandler.END
            d["ishchilar"][ism]["telegram_id"] = uid
            dump(d)
            await update.message.reply_text(f"✅ Xush kelibsiz, *{ism}*!", parse_mode="Markdown")
            await ishchi_menu(update, ism)
            return ConversationHandler.END

    await update.message.reply_text("❌ Parol noto'g'ri! Admin bilan bog'laning.")
    return ConversationHandler.END

# ════════════════════════════════════════
#  ISHCHI QO'SHISH
# ════════════════════════════════════════
ISH_ISM, ISH_SMENA, ISH_PAROL = range(3)

async def ishchi_qosh(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if role(update.effective_user.id) != "nazoratchi":
        await update.message.reply_text("❌ Ruxsat yo'q!")
        return ConversationHandler.END
    await update.message.reply_text("👷 Ishchining to'liq ismini kiriting:")
    return ISH_ISM

async def ish_ism(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ism"] = update.message.text.strip()
    kb = [["☀️ Kunduzi (08:00-17:00)", "🌅 Uzaytirilgan (08:00-20:00)"], ["🌙 Noch (20:00-08:00)"]]
    await update.message.reply_text(
        "⏰ Asosiy smena turini tanlang:",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True)
    )
    return ISH_SMENA

async def ish_smena(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["smena"] = update.message.text.strip()
    await update.message.reply_text(
        "🔑 Ishchi uchun parol o'rnating:",
        reply_markup=ReplyKeyboardRemove()
    )
    return ISH_PAROL

async def ish_parol(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    ism = context.user_data["ism"]
    smena = context.user_data["smena"]
    parol = update.message.text.strip()

    d["ishchilar"][ism] = {
        "smena": smena,
        "parol": parol,
        "telegram_id": None,
        "bloklangan": False,
        "qoshilgan": str(date.today())
    }
    dump(d)

    await update.message.reply_text(
        f"✅ *{ism}* qo'shildi!\n\n"
        f"⏰ Smena: {smena}\n"
        f"🔑 Parol: `{parol}`\n\n"
        f"Ishchi @botga `/kirish` yozib parolini kiritsin.",
        parse_mode="Markdown"
    )
    await nazoratchi_menu(update)
    return ConversationHandler.END

# ════════════════════════════════════════
#  ADMIN QO'SHISH
# ════════════════════════════════════════
ADMIN_ID = 0

async def admin_qosh(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if role(update.effective_user.id) != "nazoratchi":
        await update.message.reply_text("❌ Ruxsat yo'q!")
        return ConversationHandler.END
    await update.message.reply_text(
        "🧑‍💻 Admin qo'shish uchun uning Telegram ID sini kiriting.\n\n"
        "💡 ID olish: @userinfobot ga /start yozing"
    )
    return ADMIN_ID

async def admin_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    try:
        new_id = int(update.message.text.strip())
        if new_id not in d["adminlar"]:
            d["adminlar"].append(new_id)
            dump(d)
            await update.message.reply_text(f"✅ Admin qo'shildi! ID: `{new_id}`", parse_mode="Markdown")
        else:
            await update.message.reply_text("ℹ️ Bu foydalanuvchi allaqachon admin!")
    except:
        await update.message.reply_text("❌ Noto'g'ri ID!")
    await nazoratchi_menu(update)
    return ConversationHandler.END

# ════════════════════════════════════════
#  DAVOMAT BELGILASH
# ════════════════════════════════════════
DAV_ISHCHI, DAV_SANA, DAV_HOLAT, DAV_SMENA, DAV_SOAT = range(5)

async def davomat_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    r = role(update.effective_user.id)
    if r not in ["nazoratchi", "admin"]:
        await update.message.reply_text("❌ Ruxsat yo'q!")
        return ConversationHandler.END

    ishchilar = [ism for ism, info in d["ishchilar"].items() if not info.get("bloklangan")]
    if not ishchilar:
        await update.message.reply_text("❌ Hali ishchi qo'shilmagan!")
        return ConversationHandler.END

    kb = [[ism] for ism in ishchilar] + [["❌ Bekor"]]
    await update.message.reply_text(
        "👷 Qaysi ishchi?",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True)
    )
    return DAV_ISHCHI

async def dav_ishchi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "❌ Bekor":
        await start(update, context)
        return ConversationHandler.END
    context.user_data["dav_ism"] = update.message.text.strip()

    # Sana tanlash
    bugun = date.today()
    sanalar = [(bugun - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
    kb = [[s] for s in sanalar] + [["❌ Bekor"]]
    await update.message.reply_text(
        "📅 Qaysi sana? (so'nggi 7 kun)",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True)
    )
    return DAV_SANA

async def dav_sana(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "❌ Bekor":
        await start(update, context)
        return ConversationHandler.END
    context.user_data["dav_sana"] = update.message.text.strip()

    kb = [["✅ Keldi", "❌ Kelmadi"], ["🤒 Kasal", "🏖️ Ta'til"]]
    await update.message.reply_text(
        "📋 Holat tanlang:",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True)
    )
    return DAV_HOLAT

async def dav_holat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    holat = update.message.text.strip()
    context.user_data["dav_holat"] = holat

    if holat == "✅ Keldi":
        kb = [
            ["☀️ Kunduzi (08:00-17:00)"],
            ["🌅 Uzaytirilgan (08:00-20:00)"],
            ["🌙 Noch (20:00-08:00)"]
        ]
        await update.message.reply_text(
            "⏰ Smena turini tanlang:",
            reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True)
        )
        return DAV_SMENA
    else:
        await saqlash(update, context, smena=None, soat=0)
        return ConversationHandler.END

async def dav_smena(update: Update, context: ContextTypes.DEFAULT_TYPE):
    smena = update.message.text.strip()
    context.user_data["dav_smena"] = smena

    # Avtomatik soat hisoblash
    if "08:00-17:00" in smena:
        context.user_data["dav_soat"] = "08:00-17:00"
        await saqlash(update, context, smena=smena, soat=soat_hisob("08:00", "17:00"))
        return ConversationHandler.END
    elif "08:00-20:00" in smena:
        context.user_data["dav_soat"] = "08:00-20:00"
        await saqlash(update, context, smena=smena, soat=soat_hisob("08:00", "20:00"))
        return ConversationHandler.END
    elif "20:00-08:00" in smena:
        context.user_data["dav_soat"] = "20:00-08:00"
        await saqlash(update, context, smena=smena, soat=soat_hisob("20:00", "08:00"))
        return ConversationHandler.END
    else:
        await update.message.reply_text("⏰ Ish vaqtini kiriting (masalan: 08:00-17:00):")
        return DAV_SOAT

async def dav_soat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    soat_str = update.message.text.strip()
    context.user_data["dav_soat"] = soat_str
    if "-" in soat_str:
        bosh, oxir = soat_str.split("-")
        soat = soat_hisob(bosh, oxir)
    else:
        soat = 0
    await saqlash(update, context, smena=context.user_data.get("dav_smena", ""), soat=soat)
    return ConversationHandler.END

async def saqlash(update, context, smena, soat):
    d = load()
    ism = context.user_data["dav_ism"]
    sana = context.user_data["dav_sana"]
    holat = context.user_data["dav_holat"]

    if sana not in d["davomat"]:
        d["davomat"][sana] = {}

    d["davomat"][sana][ism] = {
        "holat": holat,
        "smena": smena,
        "soat": soat,
        "yozilgan": datetime.now().strftime("%H:%M")
    }
    dump(d)

    soat_text = f"\n⏰ Soat: {soat} soat ({smena})" if smena else ""
    await update.message.reply_text(
        f"✅ *Davomat saqlandi!*\n\n"
        f"👷 {ism}\n"
        f"📅 {sana}\n"
        f"📋 {holat}{soat_text}",
        parse_mode="Markdown"
    )
    r = role(update.effective_user.id)
    if r == "nazoratchi":
        await nazoratchi_menu(update)
    else:
        await admin_menu(update)

# ════════════════════════════════════════
#  HISOBOTLAR
# ════════════════════════════════════════
def hisob(ism, bosh_sana, oxir_sana, d):
    kelgan = kelmagan = kasal = tatil = 0
    jami_soat = 0.0
    kunlar = {}

    for kun, dav in d["davomat"].items():
        try:
            kun_d = date.fromisoformat(kun)
        except:
            continue
        if not (bosh_sana <= kun_d <= oxir_sana):
            continue
        if ism not in dav:
            continue
        info = dav[ism]
        kunlar[kun] = info
        h = info["holat"]
        if h == "✅ Keldi":
            kelgan += 1
            jami_soat += info.get("soat", 0)
        elif h == "❌ Kelmadi":
            kelmagan += 1
        elif h == "🤒 Kasal":
            kasal += 1
        elif h == "🏖️ Ta'til":
            tatil += 1

    return kelgan, kelmagan, kasal, tatil, round(jami_soat, 1), kunlar

async def mening_davomatim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    ism = ishchi_ismi(update.effective_user.id)
    if not ism:
        await update.message.reply_text("❌ Tizimga kirmagansiz. /kirish")
        return

    bugun = date.today()
    bosh = bugun - timedelta(days=30)
    kelgan, kelmagan, kasal, tatil, jami, kunlar = hisob(ism, bosh, bugun, d)

    text = f"📊 *{ism} — So'nggi 30 kun:*\n\n"
    for kun, info in sorted(kunlar.items(), reverse=True)[:15]:
        smena = f" ({info['smena']})" if info.get("smena") else ""
        soat = f" | {info['soat']}s" if info.get("soat") else ""
        text += f"📅 {kun}: {info['holat']}{smena}{soat}\n"

    text += f"\n━━━━━━━━━━━━━━\n"
    text += f"✅ Kelgan: {kelgan} kun\n"
    text += f"❌ Kelmagan: {kelmagan} kun\n"
    text += f"🤒 Kasal: {kasal} kun\n"
    text += f"🏖️ Ta'til: {tatil} kun\n"
    text += f"⏰ Jami: {jami} soat"

    await update.message.reply_text(text, parse_mode="Markdown")

async def haftalik(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    uid = update.effective_user.id
    r = role(uid)
    bugun = date.today()
    bosh = bugun - timedelta(days=bugun.weekday())

    if r == "ishchi":
        ism = ishchi_ismi(uid)
        await ishchi_hisobot(update, d, ism, bosh, bugun, "Haftalik")
    else:
        await umumiy_hisobot(update, d, bosh, bugun, "Haftalik")

async def oylik(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    uid = update.effective_user.id
    r = role(uid)
    bugun = date.today()
    bosh = bugun.replace(day=1)

    if r == "ishchi":
        ism = ishchi_ismi(uid)
        await ishchi_hisobot(update, d, ism, bosh, bugun, "Oylik")
    else:
        await umumiy_hisobot(update, d, bosh, bugun, "Oylik")

async def yillik(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    uid = update.effective_user.id
    r = role(uid)
    bugun = date.today()
    bosh = bugun.replace(month=1, day=1)

    if r == "ishchi":
        ism = ishchi_ismi(uid)
        await ishchi_hisobot(update, d, ism, bosh, bugun, "Yillik")
    else:
        await umumiy_hisobot(update, d, bosh, bugun, "Yillik")

async def ishchi_hisobot(update, d, ism, bosh, oxir, tur):
    kelgan, kelmagan, kasal, tatil, jami, _ = hisob(ism, bosh, oxir, d)
    text = (
        f"📊 *{ism} — {tur} hisobot*\n"
        f"📅 {bosh} → {oxir}\n\n"
        f"✅ Kelgan: {kelgan} kun\n"
        f"❌ Kelmagan: {kelmagan} kun\n"
        f"🤒 Kasal: {kasal} kun\n"
        f"🏖️ Ta'til: {tatil} kun\n"
        f"⏰ Jami soat: {jami} soat"
    )
    await update.message.reply_text(text, parse_mode="Markdown")

async def umumiy_hisobot(update, d, bosh, oxir, tur):
    text = f"📊 *{tur} umumiy hisobot*\n📅 {bosh} → {oxir}\n\n"
    for ism in d["ishchilar"]:
        if d["ishchilar"][ism].get("bloklangan"):
            continue
        kelgan, _, _, _, jami, _ = hisob(ism, bosh, oxir, d)
        text += f"👷 *{ism}*: {kelgan} kun | {jami} soat\n"
    await update.message.reply_text(text, parse_mode="Markdown")

async def bugungi_davomat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    r = role(update.effective_user.id)
    if r not in ["nazoratchi", "admin"]:
        return

    bugun = str(date.today())
    bugungi = d["davomat"].get(bugun, {})
    text = f"📅 *{bugun} davomati:*\n\n"

    if not bugungi:
        text += "Hali kiritilmagan."
    else:
        for ism, info in bugungi.items():
            soat = f" | {info['soat']}s" if info.get("soat") else ""
            text += f"• *{ism}*: {info['holat']}{soat}\n"

    belgilanmagan = set(d["ishchilar"].keys()) - set(bugungi.keys())
    if belgilanmagan:
        text += f"\n❓ Belgilanmagan: {', '.join(belgilanmagan)}"

    await update.message.reply_text(text, parse_mode="Markdown")

async def ishchilar_royxati(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    r = role(update.effective_user.id)
    if r not in ["nazoratchi", "admin"]:
        return

    if not d["ishchilar"]:
        await update.message.reply_text("📋 Hali ishchi yo'q.")
        return

    text = "👥 *Ishchilar ro'yxati:*\n\n"
    for ism, info in d["ishchilar"].items():
        ulangan = "✅" if info.get("telegram_id") else "⏳"
        bloklangan = " 🚫" if info.get("bloklangan") else ""
        text += f"{ulangan} *{ism}*{bloklangan}\n"
        text += f"   ⏰ {info['smena']}\n"
        if r == "nazoratchi":
            text += f"   🔑 `{info['parol']}`\n"
        text += "\n"

    await update.message.reply_text(text, parse_mode="Markdown")

async def adminlar_royxati(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    if role(update.effective_user.id) != "nazoratchi":
        return
    text = "🧑‍💻 *Adminlar:*\n\n"
    if not d["adminlar"]:
        text += "Hali admin qo'shilmagan."
    else:
        for aid in d["adminlar"]:
            text += f"• ID: `{aid}`\n"
    await update.message.reply_text(text, parse_mode="Markdown")

# ════════════════════════════════════════
#  BLOKLASH
# ════════════════════════════════════════
BLOK_ISM = 0

async def blok_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if role(update.effective_user.id) != "nazoratchi":
        return ConversationHandler.END
    d = load()
    ishchilar = list(d["ishchilar"].keys())
    kb = [[ism] for ism in ishchilar] + [["❌ Bekor"]]
    await update.message.reply_text(
        "🚫 Qaysi ishchini bloklash/ochish?",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True)
    )
    return BLOK_ISM

async def blok_ism(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "❌ Bekor":
        await start(update, context)
        return ConversationHandler.END
    d = load()
    ism = update.message.text.strip()
    if ism in d["ishchilar"]:
        hozir = d["ishchilar"][ism].get("bloklangan", False)
        d["ishchilar"][ism]["bloklangan"] = not hozir
        dump(d)
        status = "🚫 Bloklandi" if not hozir else "✅ Blok ochildi"
        await update.message.reply_text(f"{status}: *{ism}*", parse_mode="Markdown")
    await nazoratchi_menu(update)
    return ConversationHandler.END

# ════════════════════════════════════════
#  PAROL O'ZGARTIRISH
# ════════════════════════════════════════
PAROL_ISM, PAROL_YANGI = range(2)

async def parol_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if role(update.effective_user.id) != "nazoratchi":
        return ConversationHandler.END
    d = load()
    kb = [[ism] for ism in d["ishchilar"]] + [["❌ Bekor"]]
    await update.message.reply_text(
        "🔑 Qaysi ishchining paroli?",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True)
    )
    return PAROL_ISM

async def parol_ism(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "❌ Bekor":
        await start(update, context)
        return ConversationHandler.END
    context.user_data["parol_ism"] = update.message.text.strip()
    await update.message.reply_text("🔑 Yangi parolni kiriting:", reply_markup=ReplyKeyboardRemove())
    return PAROL_YANGI

async def parol_yangi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = load()
    ism = context.user_data["parol_ism"]
    yangi = update.message.text.strip()
    d["ishchilar"][ism]["parol"] = yangi
    d["ishchilar"][ism]["telegram_id"] = None  # qayta kirish kerak
    dump(d)
    await update.message.reply_text(
        f"✅ *{ism}* ning paroli yangilandi!\n🔑 Yangi parol: `{yangi}`",
        parse_mode="Markdown"
    )
    await nazoratchi_menu(update)
    return ConversationHandler.END

# ════════════════════════════════════════
#  XABARLAR
# ════════════════════════════════════════
async def xabar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    uid = update.effective_user.id
    r = role(uid)

    if text == "📋 Ishchilar ro'yxati":
        await ishchilar_royxati(update, context)
    elif text == "👥 Adminlar ro'yxati":
        await adminlar_royxati(update, context)
    elif text == "📅 Bugungi davomat":
        await bugungi_davomat(update, context)
    elif text == "📊 Barcha hisobot" or text == "📊 Haftalik hisobot":
        await haftalik(update, context)
    elif text == "📆 Oylik hisobot":
        await oylik(update, context)
    elif text == "📈 Yillik hisobot":
        await yillik(update, context)
    elif text == "📊 Mening davomatim":
        await mening_davomatim(update, context)
    elif text == "⏰ Ishlagan soatlar":
        await oylik(update, context)
    elif text == "📅 Haftalik hisobot":
        await haftalik(update, context)
    else:
        await start(update, context)

# ════════════════════════════════════════
#  MAIN
# ════════════════════════════════════════
def main():
    app = Application.builder().token(TOKEN).build()

    # Kirish
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("kirish", kirish)],
        states={PAROL: [MessageHandler(filters.TEXT & ~filters.COMMAND, parol_check)]},
        fallbacks=[CommandHandler("start", start)]
    ))

    # Ishchi qo'shish
    app.add_handler(ConversationHandler(
        entry_points=[
            CommandHandler("ishchi_qosh", ishchi_qosh),
            MessageHandler(filters.Regex("^👷 Ishchi qo'shish$"), ishchi_qosh)
        ],
        states={
            ISH_ISM: [MessageHandler(filters.TEXT & ~filters.COMMAND, ish_ism)],
            ISH_SMENA: [MessageHandler(filters.TEXT & ~filters.COMMAND, ish_smena)],
            ISH_PAROL: [MessageHandler(filters.TEXT & ~filters.COMMAND, ish_parol)],
        },
        fallbacks=[CommandHandler("start", start)]
    ))

    # Admin qo'shish
    app.add_handler(ConversationHandler(
        entry_points=[
            CommandHandler("admin_qosh", admin_qosh),
            MessageHandler(filters.Regex("^🧑‍💻 Admin qo'shish$"), admin_qosh)
        ],
        states={ADMIN_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_id)]},
        fallbacks=[CommandHandler("start", start)]
    ))

    # Davomat
    app.add_handler(ConversationHandler(
        entry_points=[
            CommandHandler("davomat", davomat_start),
            MessageHandler(filters.Regex("^✅ Davomat belgilash$"), davomat_start)
        ],
        states={
            DAV_ISHCHI: [MessageHandler(filters.TEXT & ~filters.COMMAND, dav_ishchi)],
            DAV_SANA: [MessageHandler(filters.TEXT & ~filters.COMMAND, dav_sana)],
            DAV_HOLAT: [MessageHandler(filters.TEXT & ~filters.COMMAND, dav_holat)],
            DAV_SMENA: [MessageHandler(filters.TEXT & ~filters.COMMAND, dav_smena)],
            DAV_SOAT: [MessageHandler(filters.TEXT & ~filters.COMMAND, dav_soat)],
        },
        fallbacks=[CommandHandler("start", start)]
    ))

    # Bloklash
    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^⚙️ Ishchini bloklash$"), blok_start)],
        states={BLOK_ISM: [MessageHandler(filters.TEXT & ~filters.COMMAND, blok_ism)]},
        fallbacks=[CommandHandler("start", start)]
    ))

    # Parol
    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^🔑 Parol o'zgartirish$"), parol_start)],
        states={
            PAROL_ISM: [MessageHandler(filters.TEXT & ~filters.COMMAND, parol_ism)],
            PAROL_YANGI: [MessageHandler(filters.TEXT & ~filters.COMMAND, parol_yangi)],
        },
        fallbacks=[CommandHandler("start", start)]
    ))

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, xabar))

    print("✅ Bot ishga tushdi!")
    app.run_polling()

if __name__ == "__main__":
    main()
