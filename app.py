import os
import streamlit as st
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium
from sklearn.ensemble import IsolationForest
import requests
from datetime import datetime, timedelta

st.set_page_config(page_title="SatHAudit — Global Satellite Hydro Audit", layout="wide")

# Streamlit Secrets yoki Environment'dan tokenni xavfsiz o'qish
SECRET_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
if not SECRET_BOT_TOKEN:
    try:
        SECRET_BOT_TOKEN = st.secrets.get("TELEGRAM_BOT_TOKEN", "")
    except Exception:
        SECRET_BOT_TOKEN = ""

with st.sidebar:
    st.header("Settings / Sozlamalar")
    lang_choice = st.radio("Language / Til:", ["English", "O'zbekcha"], index=0)
    lang = "en" if lang_choice == "English" else "uz"

TEXT = {
    "en": {
        "title": "SatHAudit — Global AI Satellite Irrigation Audit & Advisor",
        "subtitle": "Monitoring global water-stressed agricultural basins across 6 continents using Sentinel-2 moisture indices (NDWI) and FAO evapotranspiration (ET0) to prevent water waste and optimize irrigation.",
        "region_label": "Select Global Agricultural Basin:",
        "kpi_total": "Monitored Farms",
        "kpi_low": "Irrigation Needed",
        "kpi_opt": "Optimal Moisture",
        "kpi_high": "Over-Irrigation (Waste)",
        "map_header": "Live Geospatial Audit Map",
        "weather_info": "Max Temp: {temp:.1f}°C | Reference Evapotranspiration (ET0): {et0:.1f} mm/day",
        "advice_header": "Automated 3-Stage AI Farmer Advisories",
        "status_low": "Low Moisture (Irrigate)",
        "status_opt": "Optimal Moisture (Sufficient)",
        "status_high": "Excess Moisture (Over-Irrigation)",
        "time_hot": "late evening (after 19:00) or early morning (05:00–08:00)",
        "time_mild": "morning or evening hours",
        "advice_low": "IRRIGATION NEEDED: Moisture is below threshold (NDWI: {ndwi}). Apply {needed:,} m³ ({per_ha} m³/ha) during {time} to minimize evaporation.",
        "advice_opt": "MOISTURE SUFFICIENT: Soil and crop hydration are optimal (NDWI: {ndwi}). No irrigation needed right now — next satellite check in {days} days.",
        "advice_high": "OVER-IRRIGATION ALERT: Abnormal waterlogging detected (NDWI: {ndwi}). Stop irrigation immediately to save ~{excess:,} m³ of water and prevent soil salinization.",
        "popup_area": "Area",
        "popup_status": "Status",
        "crops": {
            "Cotton": "Cotton", "Wheat": "Wheat", "Orchard": "Orchard",
            "Vineyard": "Vineyard", "Corn": "Corn", "Almonds": "Almonds",
            "Citrus": "Citrus", "Alfalfa": "Alfalfa", "Rice": "Rice"
        }
    },
    "uz": {
        "title": "SatHAudit — Global Aqlli Sug‘orish Nazorati va Maslahatchi SI",
        "subtitle": "Sun'iy yo'ldosh tasvirlari (NDWI) va ob-havo bug'lanish (ET0) ma'lumotlari asosida dunyoning 6 qit'asidagi suv tanqis hududlarda suv isrofini aniqlovchi va sug'orish bo'yicha aniq tavsiya beruvchi tizim.",
        "region_label": "Global dehqonchilik hududini tanlang:",
        "kpi_total": "Jami fermalar",
        "kpi_low": "Sug'orish kerak",
        "kpi_opt": "Namlik yetarli",
        "kpi_high": "Ortiqcha suv (Isrof)",
        "map_header": "Jonli Geofazoviy Audit Xaritasi",
        "weather_info": "Maks. harorat: {temp:.1f}°C | Bug'lanish (ET0): {et0:.1f} mm/kun",
        "advice_header": "Fermerlarga yuboriladigan 3 bosqichli SI maslahatlari",
        "status_low": "Namlik kam (Sug'orish kerak)",
        "status_opt": "Namlik yetarli (Optimal)",
        "status_high": "Ortiqcha sug'orish (Isrof)",
        "time_hot": "kechqurun (19:00 dan keyin) yoki erta tongda (05:00–08:00)",
        "time_mild": "ertalab yoki kechqurun",
        "advice_low": "SUG'ORISH ZARUR: Namlik me'yordan past (NDWI: {ndwi}). Bug'lanishni kamaytirish uchun {time} jami {needed:,} m³ (gektariga {per_ha} m³) suv berish tavsiya etiladi.",
        "advice_opt": "NAMLIK YETARLI: Tuproq va o'simlik namligi optimal darajada (NDWI: {ndwi}). Hozir sug'orishga hojat yo'q — keyingi tekshiruv {days} kundan so'ng o'tkaziladi.",
        "advice_high": "ORTIQCHA SUV SARFI: Dalada suv to'planishi aniqlandi (NDWI: {ndwi}). Sug'orishni darhol to'xtatib, ~{excess:,} m³ suvni tejashingiz va sho'rlanishning oldini olishingiz mumkin.",
        "popup_area": "Maydon",
        "popup_status": "Holat",
        "crops": {
            "Cotton": "Paxta", "Wheat": "G'alla", "Orchard": "Bog'dorchilik",
            "Vineyard": "Uzum", "Corn": "Makkajo'xori", "Almonds": "Bodomzor",
            "Citrus": "Sitrus bog'lar", "Alfalfa": "Beda", "Rice": "Sholi"
        }
    }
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
        ]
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
        ]
    },
    "Central Asia — Mary & Lebap Oases (Turkmenistan)": {
        "center": [37.60, 61.83],
        "zoom": 9,
        "tz": "Asia/Ashgabat",
        "farms": [
            {"id": "TM-121", "name": "Karakum Canal Cotton Belt", "crop": "Cotton", "area_ha": 250, "lat": 37.550, "lon": 61.750, "green": 0.29, "nir": 0.13},
            {"id": "TM-122", "name": "Murgab Oasis Wheat Sector", "crop": "Wheat", "area_ha": 180, "lat": 37.680, "lon": 61.950, "green": 0.09, "nir": 0.30},
            {"id": "TM-123", "name": "Bayramali Vineyards", "crop": "Vineyard", "area_ha": 95, "lat": 37.610, "lon": 62.160, "green": 0.16, "nir": 0.22},
        ]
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
        ]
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
        ]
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
        ]
    },
    "South America — Maipo & Limari Valleys (Chile)": {
        "center": [-33.60, -70.85],
        "zoom": 9,
        "tz": "America/Santiago",
        "farms": [
