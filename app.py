import base64
import json
import os
from datetime import datetime, timedelta

import folium
import numpy as np
import pandas as pd
import requests
import streamlit as st
from sklearn.ensemble import IsolationForest
from streamlit_folium import st_folium

st.set_page_config(
    page_title="SatHAudit — Global Satellite Hydro Audit",
    page_icon="🛰️",
    layout="wide",
)

# Token xavfsizligi: avval Environment variable, keyin Streamlit Secrets
SECRET_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
if not SECRET_BOT_TOKEN:
    try:
        SECRET_BOT_TOKEN = st.secrets.get("TELEGRAM_BOT_TOKEN", "")
    except Exception:
        SECRET_BOT_TOKEN = ""


def load_personal_farms_from_url():
    """Telegram Web App havolasidagi ?farms=... parametridan faqat shu foydalanuvchining fermalarini o'qiydi."""
    raw = st.query_params.get("farms", "")
    user_id = st.query_params.get("uid", "")
    user_lang_param = st.query_params.get("lang", "")
    if not raw:
        return [], user_id, user_lang_param
    try:
        # base64 urlsafe decode (padding bilan)
        padded = raw + "=" * (-len(raw) % 4)
        decoded = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
        items = json.loads(decoded)
        crop_map = {
            "Paxta": "Cotton", "Cotton": "Cotton", "Хлопок": "Cotton",
            "G'alla": "Wheat", "Wheat": "Wheat", "Пшеница": "Wheat",
            "Bog'dorchilik": "Orchard", "Orchard": "Orchard", "Сад": "Orchard",
            "Uzum": "Vineyard", "Vineyard": "Vineyard", "Виноградник": "Vineyard",
            "Makkajo'xori": "Corn", "Corn": "Corn", "Кукуруза": "Corn",
        }
        farms = []
        for idx, item in enumerate(items, 1):
            raw_crop = str(item.get("c", "Cotton"))
            farms.append(
                {
                    "id": f"MY-{idx}",
                    "name": str(item.get("n", f"Farm #{idx}")),
                    "crop": crop_map.get(raw_crop, raw_crop),
                    "area_ha": float(item.get("a", 1.0)),
                    "lat": float(item.get("la", 38.90)),
                    "lon": float(item.get("lo", 65.55)),
                    "green": float(item.get("g", 0.14)),
                    "nir": float(item.get("ni", 0.24)),
                }
            )
        return farms, str(user_id), str(user_lang_param)
    except Exception:
        return [], str(user_id), str(user_lang_param)


personal_farms, url_user_id, url_lang = load_personal_farms_from_url()
default_lang_idx = 1 if url_lang == "uz" else 0

with st.sidebar:
    st.header("Settings / Sozlamalar")
    lang_choice = st.radio(
        "Language / Til:",
        ["English", "O'zbekcha"],
        index=default_lang_idx,
    )

lang = "en" if lang_choice == "English" else "uz"

TEXT = {
    "en": {
        "title": "SatHAudit — Global AI Satellite Irrigation Audit & Advisor",
        "personal_title": "SatHAudit — My Personal Farm Audit",
        "subtitle": (
            "Monitoring global water-stressed agricultural basins across 6 continents "
            "using Sentinel-2 moisture indices (NDWI) and FAO evapotranspiration (ET0) "
            "to prevent water waste and optimize irrigation."
        ),
        "personal_subtitle": (
            "Personal view: only the farms registered under your Telegram account are displayed here."
        ),
        "view_mode_label": "View Mode:",
        "mode_personal": "My Farms Only",
        "mode_global": "Global Demo Basins",
        "region_label": "Select Global Agricultural Basin:",
        "kpi_total": "Monitored Farms",
        "kpi_low": "Irrigation Needed",
        "kpi_opt": "Optimal Moisture",
        "kpi_high": "Over-Irrigation (Waste)",
        "map_header": "Live Geospatial Audit Map",
        "personal_basin_name": "My Registered Farms",
        "weather_info": "Max Temp: {temp:.1f}°C | Reference Evapotranspiration (ET0): {et0:.1f} mm/day",
        "advice_header": "Automated 3-Stage AI Farmer Advisories",
        "status_low": "Low Moisture (Irrigate)",
        "status_opt": "Optimal Moisture (Sufficient)",
        "status_high": "Excess Moisture (Over-Irrigation)",
        "time_hot": "late evening (after 19:00) or early morning (05:00–08:00)",
        "time_mild": "morning or evening hours",
        "advice_low": (
            "IRRIGATION NEEDED: Moisture is below threshold (NDWI: {ndwi}). "
            "Apply {needed:,} m³ ({per_ha} m³/ha) during {time} to minimize evaporation."
        ),
        "advice_opt": (
            "MOISTURE SUFFICIENT: Soil and crop hydration are optimal (NDWI: {ndwi}). "
            "No irrigation needed right now — next satellite check in {days} days."
        ),
        "advice_high": (
            "OVER-IRRIGATION ALERT: Abnormal waterlogging detected (NDWI: {ndwi}). "
            "Stop irrigation immediately to save ~{excess:,} m³ of water and prevent soil salinization."
        ),
        "popup_area": "Area",
        "popup_status": "Status",
        "tg_header": "Telegram Farmer Alert Integration",
        "tg_expander": "Send Live Alert to Farmer's Telegram",
        "tg_chat_id": "Farmer Chat ID (@userinfobot):",
        "tg_select_farm": "Select Farm:",
        "tg_token_label": "Bot Token (@BotFather):",
        "tg_token_ok": "Bot Token is securely connected via Streamlit Secrets.",
        "tg_send_btn": "Send Telegram Notification",
        "tg_missing": "Please enter the Chat ID (and add your Bot Token in Secrets or above).",
        "tg_sent": "Notification sent to Telegram successfully! ({farm})",
        "tg_err": "Telegram API error: {err}",
        "tg_conn_err": "Connection error: {err}",
        "crops": {
            "Cotton": "Cotton",
            "Wheat": "Wheat",
            "Orchard": "Orchard",
            "Vineyard": "Vineyard",
            "Corn": "Corn",
            "Almonds": "Almonds",
            "Citrus": "Citrus",
            "Alfalfa": "Alfalfa",
            "Rice": "Rice",
        },
    },
    "uz": {
        "title": "SatHAudit — Global Aqlli Sug‘orish Nazorati va Maslahatchi SI",
        "personal_title": "SatHAudit — Mening shaxsiy fermalarim auditi",
        "subtitle": (
            "Sun'iy yo'ldosh tasvirlari (NDWI) va ob-havo bug'lanish (ET0) ma'lumotlari asosida "
            "dunyoning 6 qit'asidagi suv tanqis hududlarda suv isrofini aniqlovchi va "
            "sug'orish bo'yicha aniq tavsiya beruvchi tizim."
        ),
        "personal_subtitle": (
            "Shaxsiy rejim: bu yerda faqat Telegram orqali o'zingiz qo'shgan fermalaringiz ko'rsatiladi."
        ),
        "view_mode_label": "Ko'rish rejimi:",
        "mode_personal": "Faqat mening fermalarim",
        "mode_global": "Global demo havzalar",
        "region_label": "Global dehqonchilik hududini tanlang:",
        "kpi_total": "Jami fermalar",
        "kpi_low": "Sug'orish kerak",
        "kpi_opt": "Namlik yetarli",
        "kpi_high": "Ortiqcha suv (Isrof)",
        "map_header": "Jonli Geofazoviy Audit Xaritasi",
        "personal_basin_name": "Mening fermalarim",
        "weather_info": "Maks. harorat: {temp:.1f}°C | Bug'lanish (ET0): {et0:.1f} mm/kun",
        "advice_header": "Fermerlarga yuboriladigan 3 bosqichli SI maslahatlari",
        "status_low": "Namlik kam (Sug'orish kerak)",
        "status_opt": "Namlik yetarli (Optimal)",
        "status_high": "Ortiqcha sug'orish (Isrof)",
        "time_hot": "kechqurun (19:00 dan keyin) yoki erta tongda (05:00–08:00)",
        "time_mild": "ertalab yoki kechqurun",
        "advice_low": (
            "SUG'ORISH ZARUR: Namlik me'yordan past (NDWI: {ndwi}). "
            "Bug'lanishni kamaytirish uchun {time} jami {needed:,} m³ (gektariga {per_ha} m³) "
            "suv berish tavsiya etiladi."
        ),
        "advice_opt": (
            "NAMLIK YETARLI: Tuproq va o'simlik namligi optimal darajada (NDWI: {ndwi}). "
            "Hozir sug'orishga hojat yo'q — keyingi tekshiruv {days} kundan so'ng o'tkaziladi."
        ),
        "advice_high": (
            "ORTIQCHA SUV SARFI: Dalada suv to'planishi aniqlandi (NDWI: {ndwi}). "
            "Sug'orishni darhol to'xtatib, ~{excess:,} m³ suvni tejashingiz va sho'rlanishning oldini olishingiz mumkin."
        ),
        "popup_area": "Maydon",
        "popup_status": "Holat",
        "tg_header": "Telegram orqali fermerga eslatma yuborish",
        "tg_expander": "Fermer Telegramiga jonli ogohlantirish yuborish",
        "tg_chat_id": "Fermer Chat ID (@userinfobot):",
        "tg_select_farm": "Fermani tanlang:",
        "tg_token_label": "Bot Token (@BotFather):",
        "tg_token_ok": "Bot Token Streamlit Secrets orqali xavfsiz ulangan.",
        "tg_send_btn": "Telegramga yuborish",
        "tg_missing": "Iltimos, Chat ID kiriting (va Bot Token'ni Secrets bo'limiga yoki yuqoriga qo'shing).",
        "tg_sent": "Xabar Telegramga muvaffaqiyatli yuborildi! ({farm})",
        "tg_err": "Telegram API xatosi: {err}",
        "tg_conn_err": "Ulanish xatosi: {err}",
        "crops": {
            "Cotton": "Paxta",
            "Wheat": "G'alla",
            "Orchard": "Bog'dorchilik",
            "Vineyard": "Uzum",
            "Corn": "Makkajo'xori",
            "Almonds": "Bodomzor",
            "Citrus": "Sitrus bog'lar",
            "Alfalfa": "Beda",
            "Rice": "Sholi",
        },
    },
}

t = TEXT[lang]

REGIONS = {
    "Central Asia — Kashkadarya Plains (Uzbekistan)": {
        "center": [38.90, 65.55],
        "zoom": 10,
        "tz": "Asia/Tashkent",
        "farms": [
            {"id": "UZ-101", "name": "Koson Cotton Cluster #1", "crop": "Cotton", "area_ha": 160, "lat": 39.035, "lon": 65.575, "green": 0.10, "nir": 0.32},
            {"id": "UZ-102", "name": "Nishon Steppe Wheat Farm", "crop": "Wheat", "area_ha": 210, "lat": 38.695, "lon": 65.675, "green": 0.09, "nir": 0.30},
            {"id": "UZ-103", "name": "Kasbi Agro-Orchard", "crop": "Orchard", "area_ha": 95, "lat": 38.950, "lon": 65.420, "green": 0.15, "nir": 0.21},
            {"id": "UZ-104", "name": "Karshi Steppe Vineyards", "crop": "Vineyard", "area_ha": 110, "lat": 38.860, "lon": 65.720, "green": 0.16, "nir": 0.22},
            {"id": "UZ-105", "name": "Mirishkor Mega Farm", "crop": "Cotton", "area_ha": 240, "lat": 38.855, "lon": 65.280, "green": 0.27, "nir": 0.14},
            {"id": "UZ-106", "name": "South Koson Canal Massif", "crop": "Cotton", "area_ha": 195, "lat": 39.015, "lon": 65.610, "green": 0.29, "nir": 0.13},
        ],
    },
    "Central Asia — Turkistan & Kyzylorda (Kazakhstan)": {
        "center": [43.30, 68.25],
        "zoom": 9,
        "tz": "Asia/Almaty",
        "farms": [
            {"id": "KZ-111", "name": "Turkistan Syr Darya Cotton", "crop": "Cotton", "area_ha": 230, "lat": 43.250, "lon": 68.180, "green": 0.28, "nir": 0.14},
            {"id": "KZ-112", "name": "Shardara Steppe Wheat", "crop": "Wheat", "area_ha": 190, "lat": 41.280, "lon": 67.980, "green": 0.10, "nir": 0.31},
            {"id": "KZ-113", "name": "Sauran Drip Orchard", "crop": "Orchard", "area_ha": 85, "lat": 43.450, "lon": 67.900, "green": 0.15, "nir": 0.21},
            {"id": "KZ-114", "name": "Arys Canal Alfalfa Massif", "crop": "Alfalfa", "area_ha": 175, "lat": 42.430, "lon": 68.800, "green": 0.26, "nir": 0.15},
        ],
    },
    "Central Asia — Mary & Lebap Oases (Turkmenistan)": {
        "center": [37.60, 61.83],
        "zoom": 9,
        "tz": "Asia/Ashgabat",
        "farms": [
            {"id": "TM-121", "name": "Karakum Canal Cotton Belt", "crop": "Cotton", "area_ha": 250, "lat": 37.550, "lon": 61.750, "green": 0.29, "nir": 0.13},
            {"id": "TM-122", "name": "Murgab Oasis Wheat Sector", "crop": "Wheat", "area_ha": 180, "lat": 37.680, "lon": 61.950, "green": 0.09, "nir": 0.30},
            {"id": "TM-123", "name": "Bayramali Vineyards", "crop": "Vineyard", "area_ha": 95, "lat": 37.610, "lon": 62.160, "green": 0.16, "nir": 0.22},
        ],
    },
    "Middle East & Africa — Nile Delta & Valley (Egypt)": {
        "center": [30.80, 31.00],
        "zoom": 9,
        "tz": "Africa/Cairo",
        "farms": [
            {"id": "AF-201", "name": "Kafr El Sheikh Cotton Zone", "crop": "Cotton", "area_ha": 170, "lat": 31.110, "lon": 30.940, "green": 0.27, "nir": 0.14},
            {"id": "AF-202", "name": "Beheira Desert Citrus Farm", "crop": "Citrus", "area_ha": 130, "lat": 30.650, "lon": 30.450, "green": 0.10, "nir": 0.31},
            {"id": "AF-203", "name": "Gharbia Precision Wheat", "crop": "Wheat", "area_ha": 140, "lat": 30.870, "lon": 31.030, "green": 0.15, "nir": 0.21},
            {"id": "AF-204", "name": "Sharqia Maize Floodplain", "crop": "Corn", "area_ha": 185, "lat": 30.730, "lon": 31.630, "green": 0.28, "nir": 0.13},
        ],
    },
    "South Asia — Punjab Basin (India / Pakistan)": {
        "center": [30.90, 75.85],
        "zoom": 9,
        "tz": "Asia/Kolkata",
        "farms": [
            {"id": "SA-301", "name": "Ludhiana Wheat Sector A", "crop": "Wheat", "area_ha": 150, "lat": 30.950, "lon": 75.750, "green": 0.11, "nir": 0.33},
            {"id": "SA-302", "name": "Sutlej Canal Cotton Belt", "crop": "Cotton", "area_ha": 220, "lat": 30.820, "lon": 75.620, "green": 0.27, "nir": 0.14},
            {"id": "SA-303", "name": "Malwa Drip Orchard", "crop": "Orchard", "area_ha": 90, "lat": 30.880, "lon": 76.020, "green": 0.15, "nir": 0.21},
            {"id": "SA-304", "name": "Doaba Maize Fields", "crop": "Corn", "area_ha": 175, "lat": 31.050, "lon": 75.920, "green": 0.26, "nir": 0.15},
        ],
    },
    "North America — Central Valley, California (USA)": {
        "center": [36.75, -119.78],
        "zoom": 9,
        "tz": "America/Los_Angeles",
        "farms": [
            {"id": "NA-401", "name": "Fresno West Almond Grove", "crop": "Almonds", "area_ha": 180, "lat": 36.720, "lon": -120.050, "green": 0.10, "nir": 0.31},
            {"id": "NA-402", "name": "Madera Precision Vineyard", "crop": "Vineyard", "area_ha": 130, "lat": 36.960, "lon": -120.060, "green": 0.15, "nir": 0.21},
            {"id": "NA-403", "name": "San Joaquin South Cotton", "crop": "Cotton", "area_ha": 260, "lat": 36.520, "lon": -119.850, "green": 0.28, "nir": 0.14},
            {"id": "NA-404", "name": "Kings River Orchard", "crop": "Orchard", "area_ha": 140, "lat": 36.600, "lon": -119.550, "green": 0.16, "nir": 0.22},
        ],
    },
    "South America — Maipo & Limari Valleys (Chile)": {
        "center": [-33.60, -70.85],
        "zoom": 9,
        "tz": "America/Santiago",
        "farms": [
            {"id": "LA-501", "name": "Maipo Export Vineyard", "crop": "Vineyard", "area_ha": 125, "lat": -33.680, "lon": -70.920, "green": 0.15, "nir": 0.21},
            {"id": "LA-502", "name": "Melipilla Citrus Plantation", "crop": "Citrus", "area_ha": 145, "lat": -33.690, "lon": -71.210, "green": 0.10, "nir": 0.31},
            {"id": "LA-503", "name": "Talagante Flood-Irrigated Corn", "crop": "Corn", "area_ha": 190, "lat": -33.660, "lon": -70.930, "green": 0.27, "nir": 0.14},
        ],
    },
    "Europe — Andalusia Basin (Spain)": {
        "center": [37.38, -5.98],
        "zoom": 9,
        "tz": "Europe/Madrid",
        "farms": [
            {"id": "EU-601", "name": "Seville Guadalquivir Orchard", "crop": "Orchard", "area_ha": 145, "lat": 37.320, "lon": -6.080, "green": 0.10, "nir": 0.30},
            {"id": "EU-602", "name": "Carmona Solar Vineyard", "crop": "Vineyard", "area_ha": 115, "lat": 37.470, "lon": -5.640, "green": 0.16, "nir": 0.22},
            {"id": "EU-603", "name": "Lebrija Flood-Irrigated Cotton", "crop": "Cotton", "area_ha": 230, "lat": 36.920, "lon": -6.070, "green": 0.28, "nir": 0.13},
            {"id": "EU-604", "name": "Utrera Cereal Plains", "crop": "Wheat", "area_ha": 165, "lat": 37.180, "lon": -5.780, "green": 0.15, "nir": 0.21},
        ],
    },
    "Oceania — Murray-Darling Basin (Australia)": {
        "center": [-34.28, 146.05],
        "zoom": 9,
        "tz": "Australia/Sydney",
        "farms": [
            {"id": "AU-701", "name": "Griffith Murrumbidgee Cotton", "crop": "Cotton", "area_ha": 245, "lat": -34.290, "lon": 146.040, "green": 0.28, "nir": 0.13},
            {"id": "AU-702", "name": "Leeton Citrus & Orchard", "crop": "Citrus", "area_ha": 135, "lat": -34.550, "lon": 146.400, "green": 0.10, "nir": 0.31},
            {"id": "AU-703", "name": "Riverina Precision Wheat", "crop": "Wheat", "area_ha": 200, "lat": -34.150, "lon": 145.850, "green": 0.15, "nir": 0.21},
        ],
    },
}

is_personal_mode = False
with st.sidebar:
    if personal_farms:
        mode = st.radio(
            t["view_mode_label"],
            [t["mode_personal"], t["mode_global"]],
            index=0,
        )
        is_personal_mode = mode == t["mode_personal"]

    if not is_personal_mode:
        selected_region = st.selectbox(t["region_label"], list(REGIONS.keys()))

if is_personal_mode:
    avg_lat = sum(f["lat"] for f in personal_farms) / len(personal_farms)
    avg_lon = sum(f["lon"] for f in personal_farms) / len(personal_farms)
    selected_region = t["personal_basin_name"]
    region_data = {
        "center": [avg_lat, avg_lon],
        "zoom": 13 if len(personal_farms) == 1 else 10,
        "tz": "auto",
        "farms": personal_farms,
    }
    st.title(t["personal_title"])
    st.markdown(t["personal_subtitle"])
else:
    region_data = REGIONS[selected_region]
    st.title(t["title"])
    st.markdown(t["subtitle"])


@st.cache_data(ttl=3600)
def get_weather_data(lat: float, lon: float, tz: str) -> pd.DataFrame:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        "&daily=temperature_2m_max,precipitation_sum,et0_fao_evapotranspiration"
        f"&timezone={tz}&past_days=7&forecast_days=1"
    )
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()["daily"]
        return pd.DataFrame(
            {
                "date": data["time"],
                "temp_max": data["temperature_2m_max"],
                "precipitation": data["precipitation_sum"],
                "evapotranspiration": data["et0_fao_evapotranspiration"],
            }
        )
    except Exception:
        dates = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7, -1, -1)]
        rng = np.random.default_rng(42)
        return pd.DataFrame(
            {
                "date": dates,
                "temp_max": rng.uniform(30, 38, len(dates)),
                "precipitation": np.zeros(len(dates)),
                "evapotranspiration": rng.uniform(5.2, 7.4, len(dates)),
            }
        )


def calculate_ndwi(green_band: pd.Series, nir_band: pd.Series) -> pd.Series:
    return (green_band - nir_band) / (green_band + nir_band + 1e-6)


CROP_KC = {
    "Cotton": 1.15,
    "Wheat": 1.05,
    "Orchard": 0.90,
    "Vineyard": 0.80,
    "Corn": 1.15,
    "Almonds": 1.00,
    "Citrus": 0.85,
    "Alfalfa": 1.10,
    "Rice": 1.20,
}


def evaluate_irrigation(row: pd.Series, et0: float, temp_max: float, t_dict: dict):
    ndwi = row["ndwi"]
    area = row["area_ha"]
    kc = CROP_KC.get(row["crop"], 1.0)
    daily_need_m3_per_ha = et0 * kc * 10

    if ndwi < -0.25:
        needed_m3 = int(daily_need_m3_per_ha * 4 * area)
        best_time = t_dict["time_hot"] if temp_max > 30 else t_dict["time_mild"]
        advice = t_dict["advice_low"].format(
            ndwi=ndwi,
            needed=needed_m3,
            per_ha=int(needed_m3 / area) if area > 0 else 0,
            time=best_time,
        )
        return t_dict["status_low"], "orange", 0, needed_m3, advice

    if -0.25 <= ndwi <= 0.10:
        next_days = 3 if temp_max > 32 else 5
        advice = t_dict["advice_opt"].format(ndwi=ndwi, days=next_days)
        return t_dict["status_opt"], "green", 0, 0, advice

    excess_m3 = int(area * 450)
    advice = t_dict["advice_high"].format(ndwi=ndwi, excess=excess_m3)
    return t_dict["status_high"], "red", excess_m3, 0, advice


weather_df = get_weather_data(
    region_data["center"][0],
    region_data["center"][1],
    region_data["tz"],
)
latest_temp = float(weather_df["temp_max"].iloc[-1])
latest_et0 = float(weather_df["evapotranspiration"].iloc[-1])

farms_df = pd.DataFrame(region_data["farms"])
farms_df["ndwi"] = calculate_ndwi(farms_df["green"], farms_df["nir"]).round(3)

if len(farms_df) >= 2:
    model = IsolationForest(contamination=0.3, random_state=42)
    farms_df["anomaly_score"] = model.fit_predict(farms_df[["ndwi"]])
else:
    farms_df["anomaly_score"] = 1

results = farms_df.apply(
    lambda r: evaluate_irrigation(r, latest_et0, latest_temp, t),
    axis=1,
)
farms_df["status"] = [res[0] for res in results]
farms_df["color"] = [res[1] for res in results]
farms_df["excess_water_m3"] = [res[2] for res in results]
farms_df["needed_water_m3"] = [res[3] for res in results]
farms_df["ai_advice"] = [res[4] for res in results]

col1, col2, col3, col4 = st.columns(4)
col1.metric(t["kpi_total"], f"{len(farms_df)}")
col2.metric(t["kpi_low"], f"{(farms_df['color'] == 'orange').sum()}")
col3.metric(t["kpi_opt"], f"{(farms_df['color'] == 'green').sum()}")
col4.metric(t["kpi_high"], f"{(farms_df['color'] == 'red').sum()}")

st.subheader(f"{t['map_header']} — {selected_region}")
st.caption(t["weather_info"].format(temp=latest_temp, et0=latest_et0))

m = folium.Map(location=region_data["center"], zoom_start=region_data["zoom"])

for _, row in farms_df.iterrows():
    crop_display = t["crops"].get(row["crop"], row["crop"])
    popup_html = (
        f"<b>{row['name']}</b> ({crop_display})<br>"
        f"{t['popup_area']}: {row['area_ha']} ha | NDWI: {row['ndwi']}<br>"
        f"<b>{t['popup_status']}:</b> {row['status']}<br><br>"
        f"{row['ai_advice']}"
    )
    folium.CircleMarker(
        location=[row["lat"], row["lon"]],
        radius=12,
        color=row["color"],
        fill=True,
        fill_color=row["color"],
        fill_opacity=0.8,
        popup=folium.Popup(popup_html, max_width=320),
    ).add_to(m)

st_folium(m, width=1100, height=420)

st.subheader(t["advice_header"])
for _, row in farms_df.iterrows():
    crop_display = t["crops"].get(row["crop"], row["crop"])
    header_txt = f"**{row['name']}** ({crop_display}, {row['area_ha']} ha): {row['ai_advice']}"
    if row["color"] == "orange":
        st.info(header_txt)
    elif row["color"] == "green":
        st.success(header_txt)
    else:
        st.error(header_txt)

st.divider()
st.subheader(t["tg_header"])

with st.expander(t["tg_expander"], expanded=True):
    col_tg1, col_tg2 = st.columns(2)
    with col_tg1:
        tg_chat_id = st.text_input(
            t["tg_chat_id"],
            value=url_user_id if is_personal_mode else "",
            placeholder="123456789",
        )
    with col_tg2:
        selected_farm_name = st.selectbox(t["tg_select_farm"], farms_df["name"].tolist())

    manual_token = ""
    if not SECRET_BOT_TOKEN:
        manual_token = st.text_input(
            t["tg_token_label"],
            type="password",
            placeholder="123456:ABC-DEF...",
        )
    else:
        st.caption(f"✅ {t['tg_token_ok']}")

    active_token = SECRET_BOT_TOKEN if SECRET_BOT_TOKEN else manual_token

    if st.button(t["tg_send_btn"]):
        if not active_token or not tg_chat_id:
            st.warning(t["tg_missing"])
        else:
            farm_row = farms_df[farms_df["name"] == selected_farm_name].iloc[0]
            crop_name = t["crops"].get(farm_row["crop"], farm_row["crop"])
            icon = (
                "🟠"
                if farm_row["color"] == "orange"
                else ("🟢" if farm_row["color"] == "green" else "🔴")
            )

            msg_text = (
                f"{icon} *SatHAudit — AI Irrigation Alert*\n\n"
                f"📍 *Region:* {selected_region}\n"
                f"🚜 *Farm:* {farm_row['name']} ({crop_name}, {farm_row['area_ha']} ha)\n"
                f"🛰 *NDWI Index:* `{farm_row['ndwi']}`\n"
                f"📊 *Status:* {farm_row['status']}\n\n"
                f"💡 *Recommendation:*\n{farm_row['ai_advice']}"
            )

            tg_url = f"https://api.telegram.org/bot{active_token}/sendMessage"
            try:
                r = requests.post(
                    tg_url,
                    json={
                        "chat_id": tg_chat_id,
                        "text": msg_text,
                        "parse_mode": "Markdown",
                    },
                    timeout=10,
                )
                if r.status_code == 200:
                    st.success(t["tg_sent"].format(farm=farm_row["name"]))
                else:
                    st.error(t["tg_err"].format(err=r.text))
            except Exception as e:
                st.error(t["tg_conn_err"].format(err=e))