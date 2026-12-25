import streamlit as st
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium
from sklearn.ensemble import IsolationForest
import requests
from datetime import datetime, timedelta

st.set_page_config(page_title="SatHAudit — Satellite Hydro Audit", layout="wide")

st.title("SatHAudit — Aqlli Sug‘orish Nazorati va Maslahatchi SI")
st.markdown("Sun'iy yo'ldosh tasvirlari (NDWI) va ob-havo bug'lanish (ET0) ma'lumotlari asosida fermalarga sug'orish bo'yicha aniq tavsiya va ogohlantirish beruvchi tizim.")

@st.cache_data
def get_weather_data(lat=39.04, lon=65.58):
    url = (
        f"https://open-meteo.com?"
        f"latitude={lat}&longitude={lon}&daily=temperature_2m_max,precipitation_sum,et0_fao_evapotranspiration"
        f"&timezone=Asia%2FTashkent&past_days=14&forecast_days=1"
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
        dates = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(14, -1, -1)]
        return pd.DataFrame({
            "date": dates,
            "temp_max": np.random.uniform(33, 41, len(dates)),
            "precipitation": np.zeros(len(dates)),
            "evapotranspiration": np.random.uniform(5.8, 7.9, len(dates))
        })

def calculate_ndwi(green_band, nir_band):
    return (green_band - nir_band) / (green_band + nir_band + 1e-6)

def generate_sample_farms():
    farms = [
        {"farm_id": "F-101", "name": "Koson Paxta Klasteri #1", "crop": "Paxta", "area_ha": 160, "lat": 39.035, "lon": 65.575, "green": 0.10, "nir": 0.32},
        {"farm_id": "F-104", "name": "Nishon Dasht G'alla Massivi", "crop": "G'alla", "area_ha": 210, "lat": 38.695, "lon": 65.675, "green": 0.09, "nir": 0.30},
        {"farm_id": "F-102", "name": "Kasbi Agro-Bog' Xo'jaligi", "crop": "Bog'dorchilik", "area_ha": 95, "lat": 38.950, "lon": 65.420, "green": 0.15, "nir": 0.21},
        {"farm_id": "F-105", "name": "Qarshi Cho'l Uzumzorlari", "crop": "Uzum", "area_ha": 110, "lat": 38.860, "lon": 65.720, "green": 0.16, "nir": 0.22},
        {"farm_id": "F-103", "name": "Mirishkor Yirik Fermer Xo'jaligi", "crop": "Paxta", "area_ha": 240, "lat": 38.855, "lon": 65.280, "green": 0.27, "nir": 0.14},
        {"farm_id": "F-106", "name": "Koson Janubiy Kanal Massivi", "crop": "Paxta", "area_ha": 195, "lat": 39.015, "lon": 65.610, "green": 0.29, "nir": 0.13},
    ]
    df = pd.DataFrame(farms)
    df["ndwi"] = calculate_ndwi(df["green"], df["nir"]).round(3)
    return df

CROP_KC = {
    "Paxta": 1.15,
    "G'alla": 1.05,
    "Bog'dorchilik": 0.90,
    "Uzum": 0.80
}

def evaluate_irrigation(row, et0, temp_max):
    ndwi = row["ndwi"]
    area = row["area_ha"]
    kc = CROP_KC.get(row["crop"], 1.0)
    daily_need_m3_per_ha = et0 * kc * 10
    
    if ndwi < -0.25:
        needed_m3 = int(daily_need_m3_per_ha * 4 * area)
        best_time = "kechqurun soat 19:00 dan keyin yoki erta tongda (05:00–08:00)" if temp_max > 30 else "kunduzi yoki kechqurun"
        advice = (
            f"SUG'ORISH ZARUR: Namlik me'yordan past (NDWI: {ndwi}). "
            f"Bug'lanishni kamaytirish uchun {best_time} jami {needed_m3:,} m³ "
            f"(gektariga {int(needed_m3/area)} m³) suv bilan sug'orish tavsiya etiladi."
        )
        return "Namlik kam (Sug'orish kerak)", "orange", 0, needed_m3, advice

    elif -0.25 <= ndwi <= 0.10:
        next_check_days = 3 if temp_max > 32 else 5
        advice = (
            f"NAMLIK YETARLI: Tuproq va o'simlik namligi optimal darajada (NDWI: {ndwi}). "
            f"Hozir sug'orishga hojat yo'q — keyingi tekshiruv {next_check_days} kundan so'ng o'tkaziladi."
        )
        return "Namlik yetarli (Optimal)", "green", 0, 0, advice

    else:
        excess_m3 = int(area * 450)
        advice = (
            f"ORTIQCHA SUV SARFI: Dalada suv to'planishi aniqlandi (NDWI: {ndwi}). "
            f"Sug'orishni darhol to'xtatib, {excess_m3:,} m³ suvni tejashingiz va ildiz chirishining oldini olishingiz mumkin."
        )
        return "Ortiqcha sug'orish (Isrof)", "red", excess_m3, 0, advice

weather_df = get_weather_data()
latest_temp = weather_df["temp_max"].iloc[-1]
latest_et0 = weather_df["evapotranspiration"].iloc[-1]

farms_df = generate_sample_farms()

model = IsolationForest(contamination=0.3, random_state=42)
farms_df["anomaly_score"] = model.fit_predict(farms_df[["ndwi"]])

results = farms_df.apply(lambda r: evaluate_irrigation(r, latest_et0, latest_temp), axis=1)
farms_df["status"] = [res[0] for res in results]
farms_df["color"] = [res[1] for res in results]
farms_df["excess_water_m3"] = [res[2] for res in results]
farms_df["needed_water_m3"] = [res[3] for res in results]
farms_df["ai_advice"] = [res[4] for res in results]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Jami fermalar", f"{len(farms_df)} ta")
col2.metric("Sug'orish kerak", f"{(farms_df['color'] == 'orange').sum()} ta")
col3.metric("Namlik yetarli", f"{(farms_df['color'] == 'green').sum()} ta")
col4.metric("Ortiqcha suv (Isrof)", f"{(farms_df['color'] == 'red').sum()} ta")

st.subheader(f"Qashqadaryo tekislik hududlari monitoring xaritasi (Harorat: {latest_temp:.1f}°C | Bug'lanish ET0: {latest_et0:.1f} mm)")
m = folium.Map(location=[38.90, 65.55], zoom_start=10)

for _, row in farms_df.iterrows():
    popup_html = (
        f"<b>{row['name']}</b> ({row['crop']})<br>"
        f"Maydon: {row['area_ha']} ga | NDWI: {row['ndwi']}<br>"
        f"<b>Holat:</b> {row['status']}<br>"
        f"<i>{row['ai_advice']}</i>"
    )
    folium.CircleMarker(
        location=[row["lat"], row["lon"]],
        radius=12,
        color=row["color"],
        fill=True,
        fill_color=row["color"],
        fill_opacity=0.8,
        popup=folium.Popup(popup_html, max_width=290)
    ).add_to(m)

st_folium(m, width=1100, height=420)

st.subheader("Fermerlarga yuboriladigan SI maslahat va eslatmalar")
for _, row in farms_df.iterrows():
    if row["color"] == "orange":
        st.info(f"**{row['name']} ({row['crop']}, {row['area_ha']} ga):** {row['ai_advice']}")
    elif row["color"] == "green":
        st.success(f"**{row['name']} ({row['crop']}, {row['area_ha']} ga):** {row['ai_advice']}")
    else:
        st.error(f"**{row['name']} ({row['crop']}, {row['area_ha']} ga):** {row['ai_advice']}")
