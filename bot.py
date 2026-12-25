import os
import requests
import telebot
from telebot import types

# Token va Web App havolasini o'zingiznikiga almashtiring
BOT_TOKEN = os.getenv(8686840315:AAEX16eINpzbZJlJm3hxtIWOQznC89iAn4A)
WEB_APP_URL = "https://sathaudit.streamlit.app"  # O'zingizning Streamlit sayt havolangiz

bot = telebot.TeleBot(BOT_TOKEN)

user_lang = {}         # Foydalanuvchi tanlagan til ('uz', 'en', 'ru')
user_temp_data = {}    # Ferma qo'shish jarayonidagi vaqtinchalik ma'lumotlar
registered_farms = {}  # Foydalanuvchining saqlangan fermalari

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
        "err_area": "Iltimos, faqat raqam kiriting (masalan: `120`):",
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
        "crops": ["Paxta", "G'alla", "Bog'dorchilik", "Uzum", "Makkajo'xori"]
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
        "err_area": "Please enter numbers only (e.g., `120`):",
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
        "crops": ["Cotton", "Wheat", "Orchard", "Vineyard", "Corn"]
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
        "err_area": "Пожалуйста, введите только число (например: `120`):",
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
        "crops": ["Хлопок", "Пшеница", "Сад", "Виноградник", "Кукуруза"]
    }
}

CROP_KC_MAP = {
    "Paxta": 1.15, "Cotton": 1.15, "Хлопок": 1.15,
    "G'alla": 1.05, "Wheat": 1.05, "Пшеница": 1.05,
    "Bog'dorchilik": 0.90, "Orchard": 0.90, "Сад": 0.90,
    "Uzum": 0.80, "Vineyard": 0.80, "Виноградник": 0.80,
    "Makkajo'xori": 1.15, "Corn": 1.15, "Кукуруза": 1.15
}

def get_lang(chat_id):
    return user_lang.get(chat_id, "uz")

def language_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=3)
    kb.add(
        types.InlineKeyboardButton("🇺🇿 O'zbekcha", callback_data="lang_uz"),
        types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
        types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")
    )
    return kb

def main_menu_keyboard(lang):
    t = TEXTS[lang]
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_add = types.KeyboardButton(t["btn_add"])
    btn_my = types.KeyboardButton(t["btn_my"])
    btn_webapp = types.KeyboardButton(t["btn_webapp"], web_app=types.WebAppInfo(WEB_APP_URL))
    btn_lang = types.KeyboardButton(t["btn_lang"])
    markup.add(btn_add, btn_my, btn_webapp, btn_lang)
    return markup

# /start yoki Tilni o'zgartirish bosilganda
@bot.message_handler(commands=["start"])
@bot.message_handler(func=lambda m: m.text in [TEXTS["uz"]["btn_lang"], TEXTS["en"]["btn_lang"], TEXTS["ru"]["btn_lang"]])
def ask_language(message):
    bot.send_message(
        message.chat.id,
        "Tilni tanlang / Choose your language / Выберите язык:",
        reply_markup=language_keyboard()
    )

# Til tanlangandan keyin ro'yxatdan o'tkazish va menyuni chiqarish
@bot.callback_query_handler(func=lambda call: call.data.startswith("lang_"))
def set_language(call):
    chat_id = call.message.chat.id
    lang = call.data.split("_")[1]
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
        reply_markup=main_menu_keyboard(lang)
    )
    bot.send_message(chat_id, t["webapp_prompt"], reply_markup=inline_app)

# Ferma qo'shish bosqichlari
@bot.message_handler(func=lambda m: m.text in [TEXTS["uz"]["btn_add"], TEXTS["en"]["btn_add"], TEXTS["ru"]["btn_add"]])
def start_add_farm(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    user_temp_data[chat_id] = {}
    msg = bot.send_message(chat_id, TEXTS[lang]["ask_name"], parse_mode="Markdown")
    bot.register_next_step_handler(msg, step_farm_name)

def step_farm_name(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    user_temp_data[chat_id]["name"] = message.text.strip()

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True, row_width=2)
    for crop in TEXTS[lang]["crops"]:
        markup.add(types.KeyboardButton(crop))

    msg = bot.send_message(chat_id, TEXTS[lang]["ask_crop"], reply_markup=markup)
    bot.register_next_step_handler(msg, step_farm_crop)

def step_farm_crop(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    user_temp_data[chat_id]["crop"] = message.text.strip()

    msg = bot.send_message(
        chat_id,
        TEXTS[lang]["ask_area"],
        parse_mode="Markdown",
        reply_markup=types.ReplyKeyboardRemove()
    )
    bot.register_next_step_handler(msg, step_farm_area)

def step_farm_area(message):
    chat_id = message.chat.id
    lang = get_lang(chat_id)
    try:
        area = float(message.text.replace(",", "."))
    except ValueError:
        msg = bot.send_message(chat_id, TEXTS[lang]["err_area"], parse_mode="Markdown")
