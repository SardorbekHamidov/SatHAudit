import streamlit as st
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium
from sklearn.ensemble import IsolationForest
import requests
from datetime import datetime, timedelta

st.set_page_config(page_title="SatHAudit — Global Satellite Hydro Audit", layout="wide")

# Sidebar: Til va Hudud tanlash
with st.sidebar:
    st.header("Settings / Sozlamalar")
    lang_choice = st.radio("Language / Til:", ["English", "O'zbekcha"], index=0)
    lang = "en" if lang_choice == "English" else "uz"

TEXT = {
    "en": {
        "title": "SatHAudit — Global AI Satellite Irrigation Audit & Advisor",
        "subtitle": "Monitoring global agricultural plains using Sentinel-2 moisture indices (NDWI) and FAO evapotranspiration (ET0) to prevent water waste and optimize irrigation.",
        "region_label": "Select Monitoring Region:",
        "kpi_total": "Total Monitored Farms",
        "kpi_low": "Irrigation Needed",
        "kpi_opt": "Optimal Moisture",
        "kpi_high": "Over-Irrigation (Waste)",
        "map_header": "Live Geospatial Audit Map",
        "weather_info": "Max Temp: {temp:.1f}°C | Evapotranspiration (ET0): {et0:.1f} mm/day",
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
        "crops": {"Cotton": "Cotton", "Wheat": "Wheat", "Orchard": "Orchard", "Vineyard": "Vineyard", "Corn": "Corn", "Almonds": "Almonds"}
    },
    "uz": {
        "title": "SatHAudit — Global Aqlli Sug‘orish Nazorati va Maslahatchi SI",
        "subtitle": "Sun'iy yo'ldosh tasvirlari (NDWI) va ob-havo bug'lanish (ET0) ma'lumotlari asosida dunyo bo'ylab fermalarda suv isrofini aniqlovchi va sug'orish bo'yicha aniq tavsiya beruvchi tizim.",
        "region_label": "Monitoring hududini tanlang:",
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
        "crops": {"Cotton": "Paxta", "Wheat": "G'alla", "Orchard": "Bog'dorchilik", "Vineyard": "Uzum", "Corn": "Makkajo'xori", "Almonds": "Bodomzor"}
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
    "North America — Central Valley, California (USA)": {
        "center": [36.75, -119.78],
        "zoom": 9,
        "tz": "America/Los_Angeles",
        "farms": [
            {"id": "US-201", "name": "Fresno West Almond Grove", "crop": "Almonds", "area_ha": 180, "lat": 36.720, "lon": -120.050, "green": 0.10, "nir": 0.31},
            {"id": "US-202", "name": "Madera Precision Vineyard", "crop": "Vineyard", "area_ha": 130, "lat": 36.960, "lon": -120.060, "green": 0.15, "nir": 0.21},
            {"id": "US-203", "name": "San Joaquin South Cotton", "crop": "Cotton", "area_ha": 260, "lat": 36.520, "lon": -119.850, "green": 0.28, "nir": 0.14},
            {"id": "US-204", "name": "Kings River Orchard", "crop": "Orchard", "area_ha": 140, "lat": 36.600, "lon": -119.550, "green": 0.16, "nir": 0.22},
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
    "Europe — Andalusia Basin (Spain)": {
        "center": [37.38, -5.98],
        "zoom": 9,
        "tz": "Europe/Madrid",
        "farms": [
            {"id": "EU-401", "name": "Seville Guadalquivir Orchard", "crop": "Orchard", "area_ha": 145, "lat": 37.320, "lon": -6.080, "green": 0.10, "nir": 0.30},
            {"id": "EU-402", "name": "Carmona Solar Vineyard", "crop": "Vineyard", "area_ha": 115, "lat": 37.470, "lon": -5.640, "green": 0.16, "nir": 0.22},
            {"id": "EU-403", "name": "Lebrija Flood-Irrigated Cotton", "crop": "Cotton", "area_ha": 230, "lat": 36.920, "lon": -6.070, "green": 0.28, "nir": 0.13},
            {"id": "EU-404", "name": "Utrera Cereal Plains", "crop": "Wheat", "area_ha": 165, "lat": 37.180, "lon": -5.780, "green": 0.15, "nir": 0.21},
        ]
    }
}

with st.sidebar:
    selected_region = st.selectbox(t["region_label"], list(REGIONS.keys()))

region_data = REGIONS[selected_region]

st.title(t["title"])
st.markdown(t["subtitle"])

@st.cache_data(ttl=3600)
def get_weather_data(lat, lon, tz):
    url = (
        f"https://open-meteo.com?"
        f"latitude={lat}&longitude={lon}&daily=temperature_2m_max,precipitation_sum,et0_fao_evapotranspiration"
        f"&timezone={tz}&past_days=7&forecast_days=1"
    )
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()["daily"]
        return pd.DataFrame({
            "date": data["time"],
            "temp_max": data["temperature_2m_max"],
            "precipitation": data["precipitation_sum"],
            "evapotranspiration": data["et0_fao_evapotranspiration"]
        })
    except Exception:
        dates = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7, -1, -1)]
        return pd.DataFrame({
            "date": dates,
            "temp_max": np.random.uniform(30, 38, len(dates)),
            "precipitation": np.zeros(len(dates)),
            "evapotranspiration": np.random.uniform(5.2, 7.4, len(dates))
        })

def calculate_ndwi(green_band, nir_band):
    return (green_band - nir_band) / (green_band + nir_band + 1e-6)

CROP_KC = {
    "Cotton": 1.15,
    "Wheat": 1.05,
    "Orchard": 0.90,
    "Vineyard": 0.80,
    "Corn": 1.15,
    "Almonds": 1.00
}

def evaluate_irrigation(row, et0, temp_max, t_dict):
    ndwi = row["ndwi"]
    area = row["area_ha"]
    kc = CROP_KC.get(row["crop"], 1.0)
    daily_need_m3_per_ha = et0 * kc * 10

    if ndwi < -0.25:
        needed_m3 = int(daily_need_m3_per_ha * 4 * area)
        best_time = t_dict["time_hot"] if temp_max > 30 else t_dict["time_mild"]
        advice = t_dict["advice_low"].format(
            ndwi=ndwi, needed=needed_m3, per_ha=int(needed_m3 / area), time=best_time
        )
        return t_dict["status_low"], "orange", 0, needed_m3, advice

    elif -0.25 <= ndwi <= 0.10:
        next_days = 3 if temp_max > 32 else 5
        advice = t_dict["advice_opt"].format(ndwi=ndwi, days=next_days)
        return t_dict["status_opt"], "green", 0, 0, advice

    else:
        excess_m3 = int(area * 450)
        advice = t_dict["advice_high"].format(ndwi=ndwi, excess=excess_m3)
        return t_dict["status_high"], "red", excess_m3, 0, advice

weather_df = get_weather_data(region_data["center"][0], region_data["center"][1], region_data["tz"])
latest_temp = float(weather_df["temp_max"].iloc[-1])
latest_et0 = float(weather_df["evapotranspiration"].iloc[-1])

farms_df = pd.DataFrame(region_data["farms"])
farms_df["ndwi"] = calculate_ndwi(farms_df["green"], farms_df["nir"]).round(3)

model = IsolationForest(contamination=0.3, random_state=42)
farms_df["anomaly_score"] = model.fit_predict(farms_df[["ndwi"]])

results = farms_df.apply(lambda r: evaluate_irrigation(r, latest_et0, latest_temp, t), axis=1)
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
        f"<b>{t['popup_status']}:</b> {row['status']}<br>"
        f"<i>{row['ai_advice']}</i>"
    )
    folium.CircleMarker(
        location=[row["lat"], row["lon"]],
        radius=12,
        color=row["color"],
        fill=True,
        fill_color=row["color"],
        fill_opacity=0.8,
        popup=folium.Popup(popup_html, max_width=300)
    ).add_to(m)

st_folium(m, width=1100, height=420)

st.subheader(t["advice_header"])
for _, row in farms_df.iterrows():
    crop_display = t["crops"].get(row["crop"], row["crop"])
    header_txt = f"**{row['name']} ({crop_display}, {row['area_ha']} ha):** {row['ai_advice']}"
    if row["color"] == "orange":
        st.info(header_txt)
    elif row["color"] == "green":
        st.success(header_txt)
    else:
        st.error(header_txt)
