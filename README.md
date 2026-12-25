# SatHAudit — Satellite Hydro Audit

**AI-Powered Satellite Irrigation Monitoring & Advisory System for Water Conservation in Agriculture**

> Built for the **Teens in AI Global Challenge 2027** | Track: *AI for Sustainability & Equitable Futures*

---

## 1. Overview & Problem Statement

Central Asia—and Uzbekistan in particular—faces severe water scarcity, where agriculture accounts for over 80% of total freshwater consumption. Across the agricultural plains of **Kashkadarya Province (Koson, Nishon, Kasbi, and Mirishkor Districts)**, two critical inefficiencies threaten water security:
1. **Over-Irrigation (Water Waste):** Large-scale farms frequently flood fields beyond crop water requirements, causing massive evaporation, soil salinization, and water shortages for downstream smallholder farmers.
2. **Under-Irrigation (Crop Stress):** Farmers without access to soil moisture sensors struggle to know *when* and *how much* water to apply, leading to either premature watering or yield loss.

**SatHAudit (Satellite Hydro Audit)** solves both problems without requiring expensive physical IoT ground sensors. By combining free **Sentinel-2 satellite imagery**, real-time **evapotranspiration weather data**, and **Machine Learning**, SatHAudit audits farm moisture levels from space and delivers actionable, three-stage irrigation guidance.

---

## 2. How It Works (System Architecture)

SatHAudit operates through three core modules:

1. **Geospatial Moisture Extraction (Satellite Layer):**
   - Uses Sentinel-2 multispectral bands (Green & Near-Infrared) to compute the **Normalized Difference Water Index (NDWI)** across farm boundaries.
2. **Weather-Aware AI Advisory & Anomaly Engine (AI Core):**
   - Fetches daily temperature and FAO reference evapotranspiration (ET₀) via the **Open-Meteo API**.
   - Combines **Isolation Forest** anomaly detection with crop-specific coefficients (\(K_c\) for cotton, wheat, orchards, and vineyards) to classify every farm into three actionable states:
     - **Low Moisture (Irrigation Needed):** Calculates exact water volume (m³/ha) required and recommends optimal watering hours (early morning or evening during high heat) to minimize evaporation.
     - **Optimal Moisture (Sufficient — Do Not Irrigate):** Notifies farmers that soil moisture is sufficient and specifies when the next check will occur, preventing unnecessary watering.
     - **Excess Moisture (Over-Irrigation Alert):** Flags waterlogging anomalies, estimates wasted water volume (m³), and advises immediate shut-off.
3. **Interactive Audit Dashboard & Alert System (UI Layer):**
   - Built with **Streamlit** and **Folium**, displaying color-coded farm status on an interactive map alongside real-time farmer advisories.

---

## 3. Tech Stack

- **Language:** Python 3.10+
- **Machine Learning & Data:** `scikit-learn` (Isolation Forest), `pandas`, `numpy`
- **Weather & Evapotranspiration API:** Open-Meteo API (No API key required)
- **Web Dashboard & Mapping:** `streamlit`, `folium`, `streamlit-folium`
- **Remote Sensing Concepts:** Sentinel-2 NDWI, FAO-56 Crop Evapotranspiration (\(ET_c = ET_0 \times K_c\))

---

## 4. Project Structure

```text
SatHAudit/
├── app.py                # Main Streamlit dashboard, weather API, and 3-stage AI engine
├── requirements.txt      # Python dependencies
└── README.md             # Project documentation, ethics, and setup guide
