import html
import os
import requests
import telebot
from telebot import types

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError(
        "TELEGRAM_BOT_TOKEN topilmadi! Uni tizimning Secrets / Environment bo'limiga kiriting."
    )

# Fermerlar ma'lumotini yuborish uchun admin kanal ID yoki @username
# Masalan: -1001234567890 (yopiq kanal) yoki @sathaudit_admin (ochiq kanal)
ADMIN_CHANNEL_ID = os.getenv("ADMIN_CHANNEL_ID", "5821021741").strip()

# Streamlit Cloud ilovangiz havolasini o'zingiznikiga almashtiring
WEB_APP_URL = os.getenv("WEB_APP_URL", "https://sathaudit.streamlit.app")

bot = telebot.TeleBot(BOT_TOKEN)

user_lang = {}
user_temp_data = {}
registered_farms = {}

TEXTS = {
    "uz": {
        "welcome": (
            "Assalomu alaykum, *{name}*! 👋\n\n"
            "Siz *SatHAudit — Aqlli Sug‘orish Nazorati va Maslahatchi SI* tizimidan ro‘yxatdan o‘tdingiz.\n\n"
            "Quyidagi menyu orqali fermangizni qo‘shing yoki tezkor ilovani oching:"
        ),
        "webapp_prompt": "Interaktiv sun'iy yo'ldosh xaritasini Telegram ichida ochish:",
        "btn_add": "➕ Ferma qo'shish",
        "btn_my": "🚜 Mening fermalarim",
        "btn_webapp": "🌐 Tezkor ilovani ochish",
        "btn_lang": "🌐 Tilni o'zgartirish",
        "ask_name": "1️⃣ Fermangiz nomini yozing (masalan: *Koson Paxta Dalasi*):",
        "ask_crop": "2️⃣ Ekin turini tanlang:",
        "ask_area": "3️⃣ Dala maydonini gektarda (ha) raqam bilan yozing (masalan: `120`):",
        "err_area": "Iltimos, musbat raqam kiriting (masalan: `120`):",
        "ask_loc": "4️⃣ Dalangiz lokatsiyasini (📍) yuboring yoki koordinatani `38.90, 65.55` ko'rinishida yozing:",
        "btn_loc": "📍 Dalaning lokatsiyasini yuborish",
        "no_farms": "Sizda hali qo'shilgan fermalar yo'q. *➕ Ferma qo'shish* tugmasini bosing.",
        "my_farms_title": "📋 *Ro'yxatdan o'tgan fermalaringiz:*\n",
        "norm_label": "Me'yor",
        "farm_saved": (
            "✅ *Ferma qo'shildi va SatHAudit SI tahlilidan o'tdi!*\n\n"
            "🚜 *Ferma:* {farm_name}\n"
            "🌱 *Ekin:* {crop} | *Maydon:* {area} ha\n"
            "📍 *Koordinata:* `{lat}, {lon}`\n"
            "🌡 *Harorat:* {temp:.1f}°C | *Bug'lanish (ET0):* {et0:.1f} mm\n\n"
            "💡 *SatHAudit SI Tavsiyasi:*\n"
            "Optimal sug'orish me'yori: *{needed:,} m³* (gektariga {per_ha} m³). "
            "Bug'lanishni kamaytirish uchun kechqurun (19:00 dan keyin) yoki erta tongda (05:00–08:00) sug'orish tavsiya etiladi."
        ),
        "crops": ["Paxta", "G'alla", "Bog'dorchilik", "Uzum", "Makkajo'xori"],
    },
    "en": {
        "welcome": (
            "Hello, *{name}*! 👋\n\n"
            "You are now registered in *SatHAudit — AI Satellite Irrigation Audit & Advisor*.\n\n"
            "Use the menu below to add your farm or launch the interactive web app:"
        ),
        "webapp_prompt": "Open the interactive satellite audit map inside Telegram:",
        "btn_add": "➕ Add Farm",
        "btn_my": "🚜 My Farms",
        "btn_webapp": "🌐 Open Quick App",
        "btn_lang": "🌐 Change Language",
        "ask_name": "1️⃣ Enter your farm name (e.g., *Koson Cotton Field*):",
        "ask_crop": "2️⃣ Select your crop type:",
        "ask_area": "3️⃣ Enter field area in hectares (ha) as a number (e.g., `120`):",
        "err_area": "Please enter a positive number (e.g., `120`):",
        "ask_loc": "4️⃣ Send your farm location (📍) or type coordinates as `38.90, 65.55`:",
        "btn_loc": "📍 Send Farm Location",
        "no_farms": "You have no registered farms yet. Tap *➕ Add Farm* to get started.",
        "my_farms_title": "📋 *Your Registered Farms:*\n",
        "norm_label": "Water Norm",
        "farm_saved": (
            "✅ *Farm Added & Analyzed by SatHAudit AI!*\n\n"
            "🚜 *Farm:* {farm_name}\n"
            "🌱 *Crop:* {crop} | *Area:* {area} ha\n"
            "📍 *Coordinates:* `{lat}, {lon}`\n"
            "🌡 *Max Temp:* {temp:.1f}°C | *Evapotranspiration (ET0):* {et0:.1f} mm\n\n"
            "💡 *SatHAudit AI Recommendation:*\n"
            "Optimal irrigation volume: *{needed:,} m³* ({per_ha} m³/ha). "
            "Irrigate during late evening (after 19:00) or early morning (05:00–08:00) to minimize evaporation."
        ),
        "crops": ["Cotton", "Wheat", "Orchard", "Vineyard", "Corn"],
    },
    "ru": {
        "welcome": (
            "Здравствуйте, *{name}*! 👋\n\n"
            "Вы зарегистрированы в системе *SatHAudit — ИИ-аудит и советник по орошению*.\n\n"
            "Используйте меню ниже, чтобы добавить ферму или открыть быстрое приложение:"
        ),
        "webapp_prompt": "Открыть интерактивную спутниковую карту прямо в Telegram:",
        "btn_add": "➕ Добавить ферму",
        "btn_my": "🚜 Мои фермы",
        "btn_webapp": "🌐 Открыть приложение",
        "btn_lang": "🌐 Сменить язык",
        "ask_name": "1️⃣ Введите название фермы (например: *Хлопковое поле Косон*):",
        "ask_crop": "2️⃣ Выберите тип культуры:",
        "ask_area": "3️⃣ Введите площадь поля в гектарах (га) числом (например: `120`):",
        "err_area": "Пожалуйста, введите положительное число (например: `120`):",
        "ask_loc": "4️⃣ Отправьте геолокацию поля (📍) или введите координаты `38.90, 65.55`:",
        "btn_loc": "📍 Отправить геолокацию поля",
        "no_farms": "У вас пока нет добавленных ферм. Нажмите *➕ Добавить ферму*.",
        "my_farms_title": "📋 *Ваши зарегистрированные фермы:*\n",
        "norm_label": "Норма воды",
        "farm_saved": (
            "✅ *Ферма добавлена и проанализирована ИИ SatHAudit!*\n\n"
            "🚜 *Ферма:* {farm_name}\n"
            "🌱 *Культура:* {crop} | *Площадь:* {area} га\n"
            "📍 *Координаты:* `{lat}, {lon}`\n"
            "🌡 *Температура:* {temp:.1f}°C | *Испарение (ET0):* {et0:.1f} мм\n\n"
            "💡 *Рекомендация ИИ SatHAudit:*\n"
            "Оптимальная норма полива: *{needed:,} м³* ({per_ha} м³/га). "
            "Для снижения испарения рекомендуется поливать вечером (после 19:00) или ранним утром (05:00–08:00)."
        ),
        "crops": ["Хлопок", "Пшеница", "Сад", "Виноградник", "Кукуруза"],
    },
}

CROP_KC_MAP = {
    "Paxta": 1.15, "Cotton": 1.15, "Хлопок": 1.15,
    "G'alla": 1.05, "Wheat": 1.05, "Пшеница": 1.05,
    "Bog'dorchilik": 0.90, "Orchard": 0.90, "Сад": 0.90,
    "Uzum": 0.80, "Vineyard": 0.80, "Виноградник": 0.80,
    "Makkajo'xori": 1.15, "Corn": 1.15, "Кукуруза": 1.15,
}


def get_lang(chat_id: int) -> str:
    return user_lang.get(chat_id, "uz")


def notify_admin_channel(user, farm: dict, lat: float, lon: float, temp_max: float, et0: float):
    """Yangi qo'shilgan fermer va ferma ma'lumotlarini admin kanalga yuboradi."""
    if not ADMIN_CHANNEL_ID:
        return

    full_name = " ".join(filter(None, [user.first_name, user.last_name])) or "Noma'lum"
    username = f"@{user.username}" if user.username else "yo'q"
    user_id = user.id

    admin_msg = (
        "🆕 <b>Yangi fermer va ferma qo'shildi!</b>\n\n"
        f"👤 <b>Ism:</b> {html.escape(full_name)}\n"
        f"🔗 <b>Login:</b> {html.escape(username)}\n"
        f"🆔 <b>Telegram ID:</b> <code>{user_id}</code>\n\n"
        f"🚜 <b>Ferma:</b> {html.escape(str(farm['name']))}\n"
        f"🌱 <b>Ekin:</b> {html.escape(str(farm['crop']))} | <b>Maydon:</b> {farm['area_ha']} ha\n"
        f"📍 <b>Koordinata:</b> <code>{lat}, {lon}</code>\n"
        f"🌡 <b>Harorat:</b> {temp_max:.1f}°C | <b>ET0:</b> {et0:.1f} mm\n"
        f"💧 <b>Tavsiya etilgan me'yor:</b> {farm['needed_m3']:,} m³"
    )
    try:
        bot.send_message(ADMIN_CHANNEL_ID, admin_msg, parse_mode="HTML")
    except Exception as e:
        print(f"Admin kanalga yuborishda xatolik: {e}")


def language_keyboard() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=3)
    kb.add(
        types.InlineKeyboardButton("🇺🇿 O'zbekcha", callback_data="lang_uz"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru"),
    )
    return kb


def main_menu_keyboard(lang: str) -> types.ReplyKeyboardMarkup:
    t = TEXTS[lang]
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_add = types.KeyboardButton(t["btn_add"])
    btn_my = types.KeyboardButton(t["btn_my"])
    btn_webapp = types.KeyboardButton(t["btn_webapp"], web_app=types.WebAppInfo(WEB_APP_URL))
    btn_lang = types.KeyboardButton(t["btn_lang"])
    markup.add(btn_add, btn_my, btn_webapp, btn_lang)
    return markup


@bot.message_handler(commands=["start"])
@bot.message_handler(
    func=lambda m: m.text in [TEXTS["uz"]["btn_lang"], TEXTS["en"]["btn_lang"], TEXTS["ru"]["btn_lang"]]
)
def ask_language(message):
    bot.send_message(
        message.chat.id,
        "Tilni tanlang / Choose your language / Выберите язык:",
        reply_markup=language_keyboard(),
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("lang_"))
def set_language(call):
    chat_id = call.message.chat.id
    lang = call.data.split("_")[1]
    if lang not in TEXTS:
        lang = "uz"
    user_lang[chat_id] = lang
    registered_farms.setdefault(chat_id, [])

    t = TEXTS[lang]
    user_name = call.from_user.first_name or "User"

    inline_app = types.InlineKeyboardMarkup()
    inline_app.add(types.InlineKeyboardButton(t["btn_webapp"], web_app=types.WebAppInfo(WEB_APP_URL)))

    bot.answer_callback_query(call.id)
    bot.send_message(
        chat_id,
        t["welcome"].format(name=user_name),
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(lang),
    )
    bot.send_message(chat_id, t["webapp_prompt"], reply_markup=inline_app)


@bot.message_handler(
    func=lambda m: m.text in [TEXTS["uz"]["btn_add"], TEXTS["en"]["btn_add"], TEXTS["ru"]["btn_add"]]
)
def start_add_farm(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    user_temp_data[chat_id] = {}
    msg = bot.send_message(chat_id, TEXTS[lang]["ask_name"], parse_mode="Markdown")
    bot.register_next_step_handler(msg, step_farm_name)


def step_farm_name(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    if not message.text:
        msg = bot.send_message(chat_id, TEXTS[lang]["ask_name"], parse_mode="Markdown")
        bot.register_next_step_handler(msg, step_farm_name)
        return
    user_temp_data[chat_id]["name"] = message.text.strip()

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True, row_width=2)
    for crop in TEXTS[lang]["crops"]:
        markup.add(types.KeyboardButton(crop))

    msg = bot.send_message(chat_id, TEXTS[lang]["ask_crop"], reply_markup=markup)
    bot.register_next_step_handler(msg, step_farm_crop)


def step_farm_crop(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    if not message.text:
        msg = bot.send_message(chat_id, TEXTS[lang]["ask_crop"])
        bot.register_next_step_handler(msg, step_farm_crop)
        return
    user_temp_data[chat_id]["crop"] = message.text.strip()

    msg = bot.send_message(
        chat_id,
        TEXTS[lang]["ask_area"],
        parse_mode="Markdown",
        reply_markup=types.ReplyKeyboardRemove(),
    )
    bot.register_next_step_handler(msg, step_farm_area)


def step_farm_area(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    try:
        area = float((message.text or "").replace(",", "."))
        if area <= 0:
            raise ValueError("Area must be positive")
    except ValueError:
        msg = bot.send_message(chat_id, TEXTS[lang]["err_area"], parse_mode="Markdown")
        bot.register_next_step_handler(msg, step_farm_area)
        return

    user_temp_data[chat_id]["area_ha"] = area

    loc_kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    loc_kb.add(types.KeyboardButton(TEXTS[lang]["btn_loc"], request_location=True))

    msg = bot.send_message(
        chat_id,
        TEXTS[lang]["ask_loc"],
        parse_mode="Markdown",
        reply_markup=loc_kb,
    )
    bot.register_next_step_handler(msg, step_farm_location)


def step_farm_location(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    t = TEXTS[lang]

    if message.location:
        lat = round(message.location.latitude, 4)
        lon = round(message.location.longitude, 4)
    else:
        try:
            parts = (message.text or "").split(",")
            lat = round(float(parts[0].strip()), 4)
            lon = round(float(parts[1].strip()), 4)
        except Exception:
            lat, lon = 38.9000, 65.5500

    farm = user_temp_data.get(chat_id, {"name": "Farm", "crop": "Cotton", "area_ha": 100.0})
    farm["lat"], farm["lon"] = lat, lon

    et0, temp_max = 6.2, 35.0
    try:
        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            "&daily=temperature_2m_max,et0_fao_evapotranspiration"
            "&timezone=auto&forecast_days=1"
        )
        r = requests.get(url, timeout=8).json()
        temp_max = float(r["daily"]["temperature_2m_max"][0])
        et0 = float(r["daily"]["et0_fao_evapotranspiration"][0])
    except Exception:
        pass

    kc = CROP_KC_MAP.get(farm["crop"], 1.05)
    needed_m3 = int(et0 * kc * 10 * 4 * farm["area_ha"])
    farm["needed_m3"] = needed_m3

    registered_farms.setdefault(chat_id, []).append(farm)

    # Fermer logini, Telegram ID va ferma ma'lumotlarini admin kanalga yuborish
    notify_admin_channel(message.from_user, farm, lat, lon, temp_max, et0)

    summary = t["farm_saved"].format(
        farm_name=farm["name"],
        crop=farm["crop"],
        area=farm["area_ha"],
        lat=lat,
        lon=lon,
        temp=temp_max,
        et0=et0,
        needed=needed_m3,
        per_ha=int(needed_m3 / farm["area_ha"]),
    )
    bot.send_message(
        chat_id,
        summary,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(lang),
    )


@bot.message_handler(
    func=lambda m: m.text in [TEXTS["uz"]["btn_my"], TEXTS["en"]["btn_my"], TEXTS["ru"]["btn_my"]]
)
def show_my_farms(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    t = TEXTS[lang]
    farms = registered_farms.get(chat_id, [])

    if not farms:
        bot.send_message(
            chat_id,
            t["no_farms"],
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(lang),
        )
        return

    lines = [t["my_farms_title"]]
    for i, f in enumerate(farms, 1):
        lines.append(
            f"{i}. *{f['name']}* ({f['crop']}, {f['area_ha']} ha)\n"
            f"   📍 `{f['lat']}, {f['lon']}` | 💧 {t['norm_label']}: *{f['needed_m3']:,} m³*"
        )
    bot.send_message(
        chat_id,
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(lang),
    )


if __name__ == "__main__":
    print("SatHAudit Multilingual Bot ishga tushdi...")
    bot.infinity_polling()