# 🌿 AgriSense (AgroSat)
### AI-Assisted Satellite-Based Crop Health and Water-Management Advisory System
**Developed for the SEVA First Innovation Challenge**  
**Theme:** *Samriddh Annadata, Samriddh Bharath* | **Track:** *Technology Solution / Product* | **Stage:** *Working Prototype*

---

## 📌 Project Overview
**AgriSense** (branded as **AgroSat**) is a low-cost, accessible web platform engineered for smallholder farmers and agricultural officers. It converts free European Space Agency (ESA) **Copernicus Sentinel-2** multispectral satellite data into clear, color-coded farm health maps and actionable irrigation/crop-protection advisories.

By combining Near-Infrared (NIR), Short-Wave Infrared (SWIR), and visible bands via Google Earth Engine, AgriSense detects water stress and nutrient deficiency **before visible canopy wilting occurs**, saving up to 30% of agricultural water while preventing yield loss.

---

## 🎯 Problem Statement
In India's rainfed and semi-arid agricultural belts (such as Telangana, Andhra Pradesh, Maharashtra, and Karnataka):
1. **Blind Irrigation:** Farmers often pump water based on guesswork or scheduled power timings rather than real soil/crop moisture tension, wasting electricity and depleting groundwater.
2. **Delayed Stress Detection:** Ground scouting notices crop stress only after leaves turn yellow or curl, when yield loss has already begun.
3. **Prohibitive Commercial Costs:** Commercial precision agriculture platforms charge steep per-acre fees or require expensive drones.
4. **Agri-Officer Bottlenecks:** Agricultural Extension Officers (AEOs) lack tools to quickly pinpoint which villages or field clusters are facing severe water deficits across large mandals.

**The AgriSense Solution:** Leverage **free 10-meter Sentinel-2 satellite passes** and open-source computing to deliver sub-field zonal insights directly to the farmer's smartphone at **virtually ₹0 satellite imagery cost**.

---

## 🌟 Key Features
- **Field Parcel Ingestion:** Choose from Telangana village presets, enter GPS coordinates, draw parcels interactively on Folium satellite base maps, or upload `.geojson` boundaries.
- **Multispectral Index Engine:**
  - **NDVI (Normalized Difference Vegetation Index):** Measures biomass density, leaf chlorophyll, and vegetative vigor.
  - **NDMI (Normalized Difference Moisture Index):** Directly detects liquid water stored in crop cellular structures.
  - **NDWI (Normalized Difference Water Index):** Flags standing water puddles and root-zone waterlogging.
- **Cute Weather Box (Live & Interactive):** Real-time weather integration (temperature, humidity, wind, rainfall) displaying cute mascots (🌧️ Rainy Monsoon, ☀️ Summer Sunshine, 💨 Breezy Winds) with gentle agronomic tips.
- **Rule-Based Bilingual Farmer Advisory Engine:** Actionable advice in simple English and Telugu, complete with irrigation depth (mm & Liters/acre) and timing suggestions.
- **Mandal/District Officer Dashboard:** Prioritizes vulnerable field parcels across mandals for water-budgeting interventions.
- **Future Ground Validation (MYOSA MiniSat):** IoT ground sensor schema to cross-validate satellite vegetation indices with in-situ soil moisture, temperature, and ambient light.
- **Automated Dossier Export:** One-click download of printable field advisory dossiers (HTML/PDF) and zonal statistics (CSV).

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph SATELLITE["Copernicus Sentinel-2 Spacecraft"]
        S2["Level-2A MSI Surface Reflectance<br/>(B3 Green, B4 Red, B8 NIR, B11 SWIR1)"]
    end

    subgraph ENGINE["Processing & Analysis Layer (GEE)"]
        CLD["Cloud & Cloud Shadow Masking<br/>(SCL Scene Classification Layer)"]
        MED["Median Temporal Composite / Least-Cloudy Selection"]
        IDX["Index Math:<br/>NDVI = (B8-B4)/(B8+B4)<br/>NDMI = (B8-B11)/(B8+B11)<br/>NDWI = (B3-B8)/(B3+B8)"]
        ZONAL["Zonal Statistics Reducer<br/>(Mean, Min, Max, Class Distribution %)"]
    end

    subgraph ADVISORY["Agronomic Intelligence Engine"]
        RULES["Decision Tree Rules<br/>(NDVI + NDMI + NDWI + Phenology)"]
        WX["Agro-Weather API<br/>(Open-Meteo Live & Cute Weather Capsule)"]
        TELUGU["Bilingual Translator<br/>(English & Telugu)"]
    end

    subgraph CLIENT["Farmer & Officer User Interface"]
        DASH["AgroSat Streamlit Web Dashboard"]
        MAPS["Interactive Folium Maps & Tile Overlays"]
        HIST["SQLite Persistence & History Tracking"]
        IOT["MYOSA MiniSat IoT Ground Sensor Validator"]
        EXP["PDF / HTML / CSV Dossier Exporter"]
    end

    S2 --> CLD
    CLD --> MED
    MED --> IDX
    IDX --> ZONAL
    ZONAL --> RULES
    WX --> RULES
    RULES --> TELUGU
    TELUGU --> DASH
    DASH --> MAPS
    DASH --> HIST
    DASH --> IOT
    DASH --> EXP
```

---

## 📁 Project Structure

```text
agrisense/
├── app.py                      # Main Streamlit web application & Dark Emerald UI
├── requirements.txt            # Python dependencies
├── README.md                   # Full documentation & SEVA pitch
├── agrisense.db                # SQLite database (auto-initialized)
├── utils/
│   ├── __init__.py
│   ├── gee_utils.py            # GEE Sentinel-2 pipeline + standalone demo engine
│   ├── indices.py              # NDVI, NDMI, NDWI formulas & band math
│   ├── classification.py       # Threshold binning & area percentage distributions
│   ├── advisory.py             # Actionable farmer advisories (English & Telugu)
│   ├── maps.py                 # Interactive Folium map generator & drawing tools
│   ├── weather.py              # Cute Weather Box & live Open-Meteo integration
│   ├── database.py             # SQLite ORM for fields, history, & alerts
│   └── export.py               # HTML/PDF and CSV dossier generation
└── assets/
    ├── sample_field.geojson    # Real Telangana farm parcel boundary (Warangal)
    └── telangana_villages.json # Presets for 1-click regional demonstrations
```

---

## 🚀 Installation & Local Run

### Prerequisites
- Python 3.10, 3.11, 3.12, 3.13, or 3.14
- Git

### 1. Clone & Setup Environment
```bash
git clone https://github.com/your-username/agrisense.git
cd agrisense

# Create virtual environment (recommended)
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate
```

### 2. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 3. Google Earth Engine Authentication
AgriSense can connect to live GEE with a registered project, or run in the **Built-in Standalone Demo Mode** (with simulated Sentinel-2 multispectral realism) if credentials are not configured yet.

To authenticate with GEE:
```bash
# 1. Sign up for free GEE Earth Engine access: https://code.earthengine.google.com/
# 2. Authenticate locally:
earthengine authenticate

# 3. Set your GEE Cloud Project ID:
set EE_PROJECT_ID=your-google-cloud-project-id   # Windows Command Prompt
$env:EE_PROJECT_ID="your-google-cloud-project-id" # Windows PowerShell
export EE_PROJECT_ID="your-google-cloud-project-id" # Linux/macOS
```

### 4. Run the Streamlit Application
```bash
streamlit run app.py
```
Open your browser at `http://localhost:8501`.

---

## ☁️ Deployment on Streamlit Community Cloud
1. Push your repository to GitHub.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/).
3. Click **"New App"** and select your `agrisense` repository, branch `main`, and main file path `app.py`.
4. In **Advanced Settings -> Secrets**, add your GEE credentials if using a service account:
   ```toml
   EE_PROJECT_ID = "your-gcp-project-id"
   ```
5. Click **Deploy!**

---

## 🌾 Sample Test Workflow: Telangana Agricultural Belt
To test AgriSense with real farm conditions:
1. Open the **"Field Analysis"** page.
2. Under **"Select Village / Mandal Preset"**, choose:
   - **Village:** `Geesugonda Village (Geesugonda, Warangal Rural)`
   - **Coordinates:** `17.9642° N, 79.6245° E`
   - **Crop:** `Paddy`
   - **Sowing Date:** `July 2025`
   - **Satellite Window:** `Last 30 days`
3. Click **"Analyze Field with Sentinel-2"**.
4. Examine:
   - **NDVI Tab:** Mean NDVI ~0.72 (Healthy vegetative canopy).
   - **NDMI Tab:** Mean NDMI ~0.22 (Moderate soil moisture tension).
   - **Zonal Distribution Table:** 78% healthy, 18% moderate, 4% localized stress in south-east plot.
   - **Farmer Advisory:** *"Consider moderate irrigation (~20–30 mm) in next 2–3 days."*
   - **Cute Weather Box:** Toggle to "☀️ Summer Warmth" or "🌧️ Rainy Monsoon" to see dynamic water advice adapt in real time!

---

## 💰 SEVA Innovation Budget Breakdown
*(As submitted in the SEVA First Innovation Challenge Document)*

| Component | Cost (₹) |
|---|---|
| Sentinel-2 Satellite Imagery & Multi-Spectral Analysis | **₹0** (Free Copernicus Open Access) |
| Software Development Tools & Geospatial Libraries | **₹0** (Open Source Python Ecosystem) |
| Dashboard & Basic Backend Hosting | **₹0 – ₹1,000** |
| Custom Domain Registration | **₹0 – ₹1,000** |
| Internet, Ground Testing & Calibration | **₹500 – ₹1,000** |
| Contingency Fund | **₹500 – ₹1,000** |
| **TOTAL ESTIMATED PROTOTYPE BUDGET** | **₹1,000 – ₹4,000** |

---

## ⚖️ Limitations & Agronomic Integrity
- **Cloud Masking:** During the peak South-West monsoon (July-August), dense cloud cover can obscure optical imagery. AgriSense uses temporal composites and cloud-shadow masking to find clear passes.
- **Spatial Resolution:** Sentinel-2's 10m/20m pixels may cause mixed boundary effects on fragmented fields smaller than 0.5 acres.
- **Mandatory Disclaimer:** *Satellite-based results provide an indication of crop condition. Field verification is recommended before major irrigation, fertilizer, pesticide, or insurance decisions.*

---

## 🔮 Future Roadmap (Scale & MYOSA MiniSat)
1. **MYOSA MiniSat Ground Sensor Mesh:** Deploying solar-powered IoT micro-stations (costing <₹2,500) to feed root-zone moisture (10-30 cm) and temperature directly into AgriSense to corroborate satellite observations.
2. **Sentinel-1 SAR Radar Fusion:** Integrating Sentinel-1 C-Band Synthetic Aperture Radar (SAR) to penetrate 100% of monsoon clouds for uninterrupted kharif soil moisture monitoring.
3. **WhatsApp / SMS Push Advisories:** Integration with Kisan Call Centers or Twilio/Gupshup to send morning Telugu advisories directly to feature phones.
