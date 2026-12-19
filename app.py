"""
AgriSense / AgroSat — AI-Assisted Satellite-Based Crop Health and Water-Management Advisory System
SEVA First Innovation Challenge | Theme: Agriculture & Rural Livelihoods
Stage: IDEA (Concept Document Only | Dashboard is Concept Visual)
"""

import hashlib
import secrets
import threading
import time
from datetime import datetime, timedelta
import json
import os
import re
import sqlite3
import uuid
from html import escape as escape_html
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

# Utility imports
from utils.gee_utils import GEESentinelService
from utils.maps import create_field_map, generate_simulated_field_grid
from utils.advisory import get_crop_irrigation_guidance
from utils.database import (
    get_active_alerts,
    get_all_farmers,
    get_all_fields,
    get_field_history,
    get_profile_settings,
    get_user_by_email,
    get_user_by_phone,
    register_user,
    save_analysis_record,
    save_farmer_profile,
    verify_password,
)
from utils.export import (
    format_display_date,
    generate_printable_report_html,
    generate_saved_analysis_report_html,
)
from utils.weather import fetch_live_weather

# ─── Page Configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AgroSat — Smart Agriculture Dashboard",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

_AUTH_SESSION_BRIDGE = components.declare_component(
    "agrisense_auth_session_bridge",
    path=os.path.join(os.path.dirname(__file__), "auth_session_component"),
)
_AUTH_SESSION_TTL_SECONDS = 12 * 60 * 60


TEXT_TRANSLATIONS = {
    "Dashboard": "డాష్‌బోర్డ్",
    "My Farms": "నా పొలాలు",
    "Satellite Maps": "ఉపగ్రహ పటాలు",
    "Weather": "వాతావరణం",
    "Irrigation Guide": "నీటిపారుదల మార్గదర్శి",
    "Reports": "నివేదికలు",
    "Settings": "సెట్టింగులు",
    "Navigation": "నావిగేషన్",
    "Search": "వెతకండి",
    "Search Fields, Mandals, Crops...": "పొలాలు, మండలాలు, పంటలను వెతకండి...",
    "Farm": "పొలం",
    "Field": "పొలం",
    "Alert": "హెచ్చరిక",
    "Open Reports": "నివేదికలు తెరవండి",
    "Logout": "లాగ్ అవుట్",
    "Logged out. The dashboard has been reset.": "లాగ్ అవుట్ అయ్యారు. డాష్‌బోర్డ్ ప్రారంభ స్థితికి మార్చబడింది.",
    "← Back to Dashboard": "← డాష్‌బోర్డ్‌కు తిరిగి",
    "View Satellite Map": "ఉపగ్రహ పటాన్ని చూడండి",
    "Check Weather": "వాతావరణాన్ని చూడండి",
    "Get Irrigation Plan": "నీటిపారుదల ప్రణాళిక",
    "View All →": "అన్నీ చూడండి →",
    "View Details →": "వివరాలు చూడండి →",
    "View More →": "మరిన్ని చూడండి →",
    "View Farm": "పొలాన్ని చూడండి",
    "Total Farm Area": "మొత్తం పొల విస్తీర్ణం",
    "Current Crop": "ప్రస్తుత పంట",
    "Current Growth Stage": "ప్రస్తుత ఎదుగుదల దశ",
    "Select current growth stage": "ప్రస్తుత ఎదుగుదల దశను ఎంచుకోండి",
    "Not selected": "ఎంచుకోలేదు",
    "Soil Moisture (Avg.)": "నేల తేమ (సగటు)",
    "Moisture Index (NDMI)": "తేమ సూచిక (NDMI)",
    "Live Sentinel-2 index": "లైవ్ Sentinel-2 సూచిక",
    "Demonstration field value": "ప్రదర్శన పొల విలువ",
    "Demonstration farm values": "ప్రదర్శన వ్యవసాయ విలువలు",
    "Live Sentinel-2 analysis": "లైవ్ Sentinel-2 విశ్లేషణ",
    "Simulated satellite analysis": "అనుకరణ ఉపగ్రహ విశ్లేషణ",
    "Crop Health (Avg.)": "పంట ఆరోగ్యం (సగటు)",
    "Field Health — NDVI Map": "పొల ఆరోగ్యం — NDVI పటం",
    "Crop Health Index": "పంట ఆరోగ్య సూచిక",
    "Field Summary": "పొల సారాంశం",
    "Alerts": "హెచ్చరికలు",
    "Irrigation Recommendation": "నీటిపారుదల సిఫార్సు",
    "Weather Forecast": "వాతావరణ సూచన",
    "Field Boundary": "పొల సరిహద్దు",
    "Telangana Preset": "తెలంగాణ నమూనా",
    "Upload GeoJSON": "GeoJSON అప్‌లోడ్ చేయండి",
    "Draw on Map": "పటంపై గీయండి",
    "Crop Type": "పంట రకం",
    "Date Range": "తేదీ పరిధి",
    "Start": "ప్రారంభం",
    "End": "ముగింపు",
    "Crop": "పంట",
    "Boundary": "సరిహద్దు",
    "Max Cloud Cover (%)": "గరిష్ఠ మేఘావరణం (%)",
    "Index Layer": "సూచిక పొర",
    "Analyze with Sentinel-2": "Sentinel-2 తో విశ్లేషించండి",
    "Summer Forecast": "వేసవి సూచన",
    "Monsoon Forecast": "వర్షాకాల సూచన",
    "Windy Forecast": "గాలుల సూచన",
    "☀️ Summer": "☀️ వేసవి",
    "🌧️ Monsoon": "🌧️ వర్షాకాలం",
    "💨 Windy": "💨 గాలులు",
    "☀️ Summer Forecast": "☀️ వేసవి సూచన",
    "🌧️ Monsoon Forecast": "🌧️ వర్షాకాల సూచన",
    "💨 Windy Forecast": "💨 గాలుల సూచన",
    "Current Recommendation": "ప్రస్తుత సిఫార్సు",
    "How It Works — 6 Steps": "ఇది ఎలా పనిచేస్తుంది — 6 దశలు",
    "Full Name": "పూర్తి పేరు",
    "Village / Town": "గ్రామం / పట్టణం",
    "Mobile Number": "మొబైల్ నంబర్",
    "Preferred Language": "ఇష్టమైన భాష",
    "English": "ఆంగ్లం",
    "Telugu": "తెలుగు",
    "Save Profile": "ప్రొఫైల్ భద్రపరచండి",
    "Google Earth Engine Project ID": "Google Earth Engine ప్రాజెక్ట్ ID",
    "Profile saved successfully.": "ప్రొఫైల్ విజయవంతంగా భద్రపరచబడింది.",
    "Registered fields and alerts": "నమోదైన పొలాలు మరియు హెచ్చరికలు",
    "No matches found.": "సరిపోలినవి ఏవీ లేవు.",
}
PAGE_ICONS = {
    "Dashboard": "📊",
    "My Farms": "🌾",
    "Satellite Maps": "🛰️",
    "Weather": "🌤️",
    "Irrigation Guide": "💧",
    "Reports": "📑",
    "Settings": "⚙️",
}


def tr(text: str) -> str:
    if st.session_state.get("lang", "en") == "te":
        return TEXT_TRANSLATIONS.get(text, text)
    return text


def mask_mobile_number(mobile_number):
    if not isinstance(mobile_number, str) or not mobile_number.strip():
        return "—"

    digits = re.sub(r"[^0-9]", "", mobile_number)
    if not digits:
        return "—"
    return "*" * max(len(digits) - 3, 0) + digits[-3:]


def page_nav_label(page_name: str, language: str = None) -> str:
    lang = language or st.session_state.get("lang", "en")
    title = TEXT_TRANSLATIONS.get(page_name, page_name) if lang == "te" else page_name
    return f"{PAGE_ICONS[page_name]} {title}"


def set_language(language: str):
    st.session_state["lang"] = language
    page_name = st.session_state.get("page", "Dashboard")
    st.session_state["sidebar_nav_radio"] = page_nav_label(page_name, language)


# ─── HTML Renderer Helper ───────────────────────────────────────────────────────
def html(block: str):
    """Strips leading whitespace from every line and renders as HTML via Markdown."""
    cleaned = "\n".join(line.strip() for line in block.splitlines() if line.strip())
    if st.session_state.get("lang", "en") == "te":
        for english, telugu in sorted(TEXT_TRANSLATIONS.items(), key=lambda item: len(item[0]), reverse=True):
            cleaned = cleaned.replace(english, telugu)
    st.markdown(cleaned, unsafe_allow_html=True)


@st.cache_data(ttl=900, show_spinner=False)
def cached_live_weather(latitude: float, longitude: float):
    return fetch_live_weather(latitude, longitude)


def irrigation_advisory(ndvi, ndmi, weather):
    if ndvi >= 0.70 and ndmi >= 0.25:
        recommendation = ("Healthy — No Irrigation", "Crop condition appears healthy. No irrigation is currently recommended.", "0 mm", "—", "#10b981")
    elif ndvi >= 0.55 and ndmi >= 0.10:
        recommendation = ("Moderate Irrigation", "Add ~20–30 mm of water (≈ 25,000 L/acre).", "20–30 mm", "Next 2 days", "#34d399")
    elif ndvi >= 0.35:
        recommendation = ("Irrigation Needed", "Mild water stress detected. Irrigate within 1–2 days.", "30–40 mm", "Next 1 day", "#fbbf24")
    else:
        recommendation = ("Urgent Irrigation!", "Severe water stress. Field verification is recommended.", "40–50 mm", "Today", "#ef4444")

    rainfall = sum(day["precipitation"] for day in weather.get("daily_forecast", [])[:3])
    if weather.get("is_live") and rainfall >= 5 and recommendation[2] != "0 mm":
        return (
            "Rain expected — reassess irrigation",
            f"Live forecast shows {rainfall:.1f} mm of rain in the next 3 days. Recheck soil moisture before watering.",
            "Reassess after rain",
            "After rainfall",
            "#38bdf8",
        )
    return recommendation


def irrigation_volume_per_acre(depth):
    values = [float(value) for value in re.findall(r"\d+(?:\.\d+)?", depth)]
    if not values:
        return "Reassess after rain" if "rain" in depth.casefold() else "Not specified"
    volumes = [round(value * 4046.86) for value in values]
    return f"{volumes[0]:,} L" if len(volumes) == 1 else f"{volumes[0]:,}–{volumes[-1]:,} L"


def normalize_polygon_coords(geojson):
    if geojson.get("type") == "FeatureCollection":
        features = geojson.get("features", [])
        if not features:
            raise ValueError("GeoJSON contains no features.")
        geometry = features[0].get("geometry")
    elif geojson.get("type") == "Feature":
        geometry = geojson.get("geometry")
    else:
        geometry = geojson

    if not geometry:
        raise ValueError("GeoJSON feature has no geometry.")
    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if geometry_type == "Polygon":
        ring = coordinates[0]
    elif geometry_type == "MultiPolygon":
        ring = coordinates[0][0]
    else:
        raise ValueError("Upload a GeoJSON Polygon or MultiPolygon.")

    polygon = []
    for point in ring:
        if len(point) < 2:
            raise ValueError("A polygon coordinate must contain longitude and latitude.")
        longitude, latitude = float(point[0]), float(point[1])
        if not np.isfinite(longitude) or not np.isfinite(latitude):
            raise ValueError("Polygon coordinates must be finite numbers.")
        if not -180 <= longitude <= 180 or not -90 <= latitude <= 90:
            raise ValueError("Polygon coordinates are outside valid longitude/latitude ranges.")
        polygon.append([longitude, latitude])
    if len(polygon) < 3:
        raise ValueError("A polygon must have at least three vertices.")
    if polygon[0] != polygon[-1]:
        polygon.append(polygon[0])
    return polygon


def drawn_polygon_boundaries(map_state):
    if not isinstance(map_state, dict):
        return []
    drawings = map_state.get("all_drawings")
    if drawings is None:
        drawing = map_state.get("last_active_drawing")
        drawings = [drawing] if drawing else []

    boundaries = []
    for drawing in drawings:
        try:
            boundaries.append(normalize_polygon_coords(drawing))
        except (AttributeError, IndexError, TypeError, ValueError):
            continue
    return boundaries


def drawn_polygon_coords(map_state):
    boundaries = drawn_polygon_boundaries(map_state)
    return boundaries[-1] if boundaries else None


MODERN_THEME = "Modern AgriSense"
CLASSIC_THEME = "Classic AgriSense"
if "app_theme" not in st.session_state:
    st.session_state["app_theme"] = MODERN_THEME


# ─── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ─── Global Reset ─── */
.stApp {
    background-color: #0b1f1a;
    color: #FFFFFF;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header { background: transparent !important; }

[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    visibility: visible !important;
    display: flex !important;
    z-index: 999999 !important;
}

/* Remove top padding */
.block-container {
    padding-top: 0.5rem !important;
    padding-bottom: 1rem !important;
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
    max-width: 100% !important;
}

/* Dashboard only: keep its top-row controls below the native toolbar. */
.block-container:has(.st-key-top_search_v2) {
    padding-top: 1.25rem !important;
}

/* ─── Sidebar ─── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0a1f1a 0%, #0d2b23 60%, #071915 100%) !important;
    border-right: 1px solid rgba(16,185,129,0.12) !important;
    width: 220px !important;
}
section[data-testid="stSidebar"] > div:first-child {
    padding: 0 !important;
}

/* ─── Buttons ─── */
div[data-testid="stButton"] > button {
    background: #10b981 !important;
    color: #041f17 !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 8px !important;
    transition: all 0.2s !important;
}
div[data-testid="stButton"] > button:hover {
    background: #059669 !important;
    color: #fff !important;
    box-shadow: 0 4px 14px rgba(16,185,129,0.4) !important;
}
.st-key-reports_history_export {
    position: relative;
    z-index: 1;
}
.st-key-reports_history_export [data-testid="stDownloadButton"] > button {
    position: relative;
    z-index: 1;
    color: #000000 !important;
}
.st-key-reports_history_export [data-testid="stDownloadButton"] > button p,
.st-key-reports_history_export [data-testid="stDownloadButton"] > button span {
    color: #000000 !important;
}
.st-key-reports_history_csv {
    position: relative;
    z-index: 1;
}
.st-key-reports_history_csv [data-testid="stDownloadButton"] > button {
    position: relative;
    z-index: 1;
    color: #000000 !important;
}
.st-key-reports_history_csv [data-testid="stDownloadButton"] > button p,
.st-key-reports_history_csv [data-testid="stDownloadButton"] > button span {
    color: #000000 !important;
}
.st-key-back_to_dashboard_farms,
.st-key-back_to_dashboard_satellite,
.st-key-back_to_dashboard_weather,
.st-key-back_to_dashboard_irrigation,
.st-key-back_to_dashboard_reports,
.st-key-back_to_dashboard_settings {
    position: relative;
    z-index: 999991;
}

/* ─── Nav Radio Buttons ─── */
div[data-testid="stRadio"] label {
    display: flex !important;
    align-items: center !important;
    gap: 10px !important;
    padding: 10px 16px !important;
    border-radius: 10px !important;
    cursor: pointer !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    color: #FFFFFF !important;
    transition: all 0.15s !important;
}
div[data-testid="stRadio"] label:hover {
    background: rgba(16,185,129,0.08) !important;
    color: #FFFFFF !important;
}
div[data-testid="stRadio"] input:checked + label,
div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
    background: rgba(16,185,129,0.15) !important;
    color: #10b981 !important;
    font-weight: 700 !important;
}
section[data-testid="stSidebar"] div[data-testid="stRadio"] [role="radiogroup"] {
    width: 100% !important;
}
section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-baseweb="radio"] {
    box-sizing: border-box !important;
    width: 100% !important;
    min-height: 44px !important;
    position: relative !important;
    z-index: 1 !important;
    pointer-events: auto !important;
}
section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-baseweb="radio"] > *:not(input) {
    pointer-events: none !important;
}
/* ─── KPI Cards ─── */
.kpi-card {
    background: #0e2b24;
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 14px;
    padding: 16px 18px;
    display: flex;
    align-items: center;
    gap: 14px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.25);
    height: 88px;
}
.kpi-icon {
    width: 46px;
    height: 46px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    flex-shrink: 0;
}
.kpi-body {}
.kpi-label {
    font-size: 12px;
    color: #FFFFFF;
    font-weight: 500;
    margin-bottom: 2px;
}
.kpi-value {
    font-size: 24px;
    font-weight: 800;
    color: #fff;
    line-height: 1.1;
}
.kpi-sub {
    font-size: 11px;
    font-weight: 600;
    margin-top: 2px;
}

/* ─── Panel Box ─── */
.panel {
    background: #0e2b24;
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 14px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.2);
}
.st-key-irrigation_crop_guidance_panel {
    background: #0e2b24;
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 14px;
    padding: 16px;
    margin-top: 16px;
    margin-bottom: 14px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.2);
}
.st-key-nav_panel_field_summary,
.st-key-nav_panel_alerts,
.st-key-nav_panel_irrigation,
.st-key-nav_panel_weather {
    background: #0e2b24;
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 14px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.2);
}
.st-key-nav_panel_field_summary {
    position: relative;
    padding-bottom: 8px;
}
.st-key-nav_link_field_summary {
    position: absolute;
    top: 16px;
    right: 16px;
    width: auto;
}
.st-key-nav_link_alerts div[data-testid="stButton"],
.st-key-nav_link_field_summary div[data-testid="stButton"],
.st-key-nav_link_irrigation div[data-testid="stButton"],
.st-key-nav_link_weather div[data-testid="stButton"] {
    display: flex;
    justify-content: flex-end;
}
.st-key-nav_link_alerts div[data-testid="stButton"] > button,
.st-key-nav_link_field_summary div[data-testid="stButton"] > button,
.st-key-nav_link_irrigation div[data-testid="stButton"] > button,
.st-key-nav_link_weather div[data-testid="stButton"] > button {
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    height: auto !important;
    min-height: 0 !important;
    padding: 0 !important;
    white-space: nowrap;
}
.st-key-nav_link_alerts div[data-testid="stButton"] > button {
    color: #ef4444 !important;
    font-weight: 700 !important;
}
.st-key-nav_link_field_summary div[data-testid="stButton"] > button,
.st-key-nav_link_weather div[data-testid="stButton"] > button {
    color: #10b981 !important;
    font-weight: 600 !important;
}
.st-key-nav_link_irrigation div[data-testid="stButton"] > button {
    color: #38bdf8 !important;
    font-weight: 600 !important;
}
.st-key-nav_link_alerts div[data-testid="stButton"] > button:hover,
.st-key-nav_link_field_summary div[data-testid="stButton"] > button:hover,
.st-key-nav_link_irrigation div[data-testid="stButton"] > button:hover,
.st-key-nav_link_weather div[data-testid="stButton"] > button:hover {
    background: transparent !important;
    box-shadow: none !important;
    text-decoration: underline;
}
.panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
}
.panel-title {
    font-size: 15px;
    font-weight: 700;
    color: #FFFFFF;
    display: flex;
    align-items: center;
    gap: 8px;
}

/* ─── Badge Pills ─── */
.badge-red { background: rgba(239,68,68,0.18); color: #fca5a5; font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 20px; }
.badge-green { background: rgba(16,185,129,0.18); color: #6ee7b7; font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 20px; }
.badge-yellow { background: rgba(234,179,8,0.18); color: #fde047; font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 20px; }
.badge-blue { background: rgba(56,189,248,0.18); color: #7dd3fc; font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 20px; }

/* ─── Alert Items ─── */
.alert-item {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 10px;
    margin-bottom: 8px;
}
.alert-icon { font-size: 18px; flex-shrink: 0; margin-top: 1px; }
.alert-body {}
.alert-title { font-size: 13px; font-weight: 700; color: #FFFFFF; }
.alert-desc { font-size: 11.5px; color: #FFFFFF; margin-top: 2px; line-height: 1.4; }
.alert-time { font-size: 10.5px; color: #FFFFFF; margin-top: 3px; }

/* ─── Weather Forecast ─── */
.wx-day {
    background: rgba(0,0,0,0.25);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 10px;
    padding: 8px 4px;
    text-align: center;
    flex: 1;
}

/* ─── Quick Action Buttons ─── */
.qa-btn {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 10px;
    padding: 10px 12px;
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    color: #e2e8f0;
    cursor: pointer;
    transition: all 0.15s;
}
.qa-btn:hover {
    background: rgba(16,185,129,0.1);
    border-color: rgba(16,185,129,0.3);
}

/* ─── Irrigation Panel ─── */
.irrig-title {
    font-size: 26px;
    font-weight: 800;
    color: #34d399;
    margin: 8px 0 4px 0;
    line-height: 1.2;
}

/* ─── Input overrides ─── */
div[data-testid="stTextInput"] input {
    background: #0a1f1a !important;
    border: 1px solid rgba(255,255,255,0.12) !important;
    color: #FFFFFF !important;
    border-radius: 22px !important;
    padding-left: 14px !important;
}
div[data-testid="stTextInput"] input::placeholder,
div[data-testid="stTextArea"] textarea::placeholder {
    color: #FFFFFF !important;
    opacity: 1;
}
div[data-testid="stWidgetLabel"] p,
div[data-testid="stCaptionContainer"] {
    color: #FFFFFF !important;
}
.stApp:has(.st-key-sat_boundary_mode) [data-testid="stWidgetLabel"],
.stApp:has(.st-key-sat_boundary_mode) [data-testid="stWidgetLabel"] p,
.stApp:has(.st-key-sat_boundary_mode) .st-key-sat_field_boundary_confirmation label {
    color: #FFFFFF !important;
}
div[data-testid="stSelectbox"] > div {
    background: #0e2b24 !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    border-radius: 8px !important;
    color: #FFFFFF !important;
}
div[data-testid="stPopover"] button {
    background: #0e2b24 !important;
    border: 1px solid rgba(255,255,255,0.12) !important;
    color: #f8fafc !important;
    border-radius: 22px !important;
    font-weight: 600 !important;
}
div[data-testid="stDateInput"] input {
    background: #0a1f1a !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    color: #FFFFFF !important;
    border-radius: 8px !important;
}

/* ─── Tabs ─── */
button[data-baseweb="tab"] {
    background: transparent !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    border-bottom: 2px solid transparent !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #10b981 !important;
    border-bottom: 2px solid #10b981 !important;
}

/* ─── Dataframe ─── */
div[data-testid="stDataFrame"] { border-radius: 10px; overflow: hidden; }
div[data-testid="stDataFrame"] table { background: #0e2b24 !important; }
div[data-testid="stDataFrame"] th { background: #0a1f1a !important; color: #FFFFFF !important; font-size: 12px !important; }
div[data-testid="stDataFrame"] td { color: #FFFFFF !important; font-size: 13px !important; border-color: rgba(255,255,255,0.06) !important; }

/* ─── Scrollbar ─── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: #071915; }
::-webkit-scrollbar-thumb { background: #1e4a3a; border-radius: 10px; }

/* ─── Legend ─── */
.legend-strip {
    display: flex;
    gap: 10px;
    align-items: center;
    flex-wrap: wrap;
    padding: 8px 12px;
    background: rgba(0,0,0,0.25);
    border-radius: 8px;
    margin-top: 8px;
}
.legend-item { display: flex; align-items: center; gap: 5px; font-size: 11.5px; color: #FFFFFF; }
.legend-dot { width: 12px; height: 12px; border-radius: 3px; flex-shrink: 0; }

/* ─── Hero section ─── */
.hero-box {
    background: linear-gradient(135deg, #0e2b24 0%, #071915 100%);
    border: 1px solid rgba(16,185,129,0.25);
    border-radius: 18px;
    padding: 44px 40px;
    margin-bottom: 24px;
    text-align: center;
    box-shadow: 0 8px 30px rgba(0,0,0,0.35);
}

/* Status pill in table */
.status-good { background: rgba(16,185,129,0.18); color: #6ee7b7; padding: 2px 10px; border-radius: 20px; font-size: 12px; font-weight: 700; }
.status-watch { background: rgba(234,179,8,0.18); color: #fde047; padding: 2px 10px; border-radius: 20px; font-size: 12px; font-weight: 700; }
.status-alert { background: rgba(239,68,68,0.18); color: #fca5a5; padding: 2px 10px; border-radius: 20px; font-size: 12px; font-weight: 700; }
</style>
""", unsafe_allow_html=True)

if st.session_state["app_theme"] == MODERN_THEME:
    st.markdown("""
    <style>
    section[data-testid="stSidebar"] {
        background: #3b4b3d !important;
        border-right: 1px solid rgba(255,255,255,0.08) !important;
        width: min(260px, 82vw) !important;
    }
    section[data-testid="stSidebar"] .st-key-sidebar_nav_radio label[data-baseweb="radio"] {
        box-sizing: border-box !important;
        width: calc(100% - 20px) !important;
        min-height: 48px !important;
        margin: 4px 10px !important;
        padding: 12px 14px !important;
        border-radius: 10px !important;
        color: #F8FAFC !important;
    }
    section[data-testid="stSidebar"] .st-key-sidebar_nav_radio label[data-baseweb="radio"]:hover {
        background: rgba(255,255,255,0.08) !important;
        color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] .st-key-sidebar_nav_radio label[data-baseweb="radio"]:has(input:checked) {
        background: #52684F !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }
    </style>
    """, unsafe_allow_html=True)


# ─── Session State ──────────────────────────────────────────────────────────────
DEFAULTS = {
    "page": "Dashboard",
    "crop": "Maize",
    "farm": "Green Valley Farm",
    "lang": "en",
    "wx_mode": "sunny",
    "gee_service": None,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

if "is_authenticated" not in st.session_state:
    st.session_state["is_authenticated"] = False


@st.cache_resource
def _auth_session_registry():
    return {"sessions": {}, "lock": threading.RLock()}


def _auth_session_digest(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _create_auth_session(user):
    token = secrets.token_urlsafe(32)
    now = time.monotonic()
    registry = _auth_session_registry()
    user_data = {
        key: user.get(key)
        for key in ("id", "email", "phone_number", "role")
    }
    with registry["lock"]:
        expired_tokens = [
            digest
            for digest, session in registry["sessions"].items()
            if session["expires_at"] <= now
        ]
        for digest in expired_tokens:
            registry["sessions"].pop(digest, None)
        registry["sessions"][_auth_session_digest(token)] = {
            "user": user_data,
            "expires_at": now + _AUTH_SESSION_TTL_SECONDS,
        }
    return token


def _get_auth_session_user(token):
    if not isinstance(token, str) or not token or len(token) > 256:
        return None

    now = time.monotonic()
    digest = _auth_session_digest(token)
    registry = _auth_session_registry()
    with registry["lock"]:
        session = registry["sessions"].get(digest)
        if session is None:
            return None
        if session["expires_at"] <= now:
            registry["sessions"].pop(digest, None)
            return None
        session["expires_at"] = now + _AUTH_SESSION_TTL_SECONDS
        return dict(session["user"])


def _revoke_auth_session(token):
    if not isinstance(token, str) or not token:
        return
    registry = _auth_session_registry()
    with registry["lock"]:
        registry["sessions"].pop(_auth_session_digest(token), None)


def _set_authenticated_user(user):
    st.session_state["is_authenticated"] = True
    st.session_state["auth_user_id"] = user["id"]
    st.session_state["auth_user_email"] = user["email"]
    st.session_state["auth_user_phone"] = user["phone_number"]
    st.session_state["auth_user_role"] = user["role"]


def clear_auth_feedback():
    st.session_state.pop("_auth_error", None)
    st.session_state.pop("_auth_notice", None)


def login_with_email():
    identifier = st.session_state.get("login_identifier", "")
    password = st.session_state.get("login_password", "")
    try:
        if "@" in identifier:
            user = get_user_by_email(identifier)
        else:
            user = get_user_by_phone(identifier)
    except ValueError:
        user = None

    if user is None or not verify_password(password, user):
        st.session_state["_auth_error"] = "Invalid email or password."
    else:
        st.session_state["_auth_session_token"] = _create_auth_session(user)
        _set_authenticated_user(user)
        st.session_state["page"] = "Dashboard"
        st.session_state["sidebar_nav_radio"] = page_nav_label("Dashboard")
        clear_auth_feedback()
        st.session_state.pop("_logout_notice", None)

    st.session_state["login_password"] = ""


def register_farmer():
    st.session_state.pop("_auth_error", None)
    registration_method = st.session_state.get(
        "registration_method", "Register with Email"
    )
    email = None
    phone_number = None
    if registration_method == "Register with Email":
        email = st.session_state.get("register_email", "")
        if not email.strip():
            st.session_state["_auth_error"] = "Email address is required."
    elif registration_method == "Register with Phone Number":
        phone_number = st.session_state.get("register_phone_number", "")
        if not phone_number:
            st.session_state["_auth_error"] = "Phone number is required."
    else:
        st.session_state["_auth_error"] = "Select a registration method."

    password = st.session_state.get("register_password", "")
    password_confirmation = st.session_state.get("register_password_confirm", "")

    if not st.session_state.get("_auth_error") and password != password_confirmation:
        st.session_state["_auth_error"] = "Passwords do not match."
    elif not st.session_state.get("_auth_error"):
        try:
            register_user(email, password, phone_number=phone_number)
        except ValueError as exc:
            st.session_state["_auth_error"] = str(exc)
        else:
            st.session_state["auth_mode"] = "Login"
            st.session_state["_auth_notice"] = (
                "Farmer account created. Log in using your email address or phone number."
            )
            st.session_state["login_identifier"] = (
                email.strip().lower() if email is not None else phone_number
            )
            st.session_state.pop("_auth_error", None)

    st.session_state["register_phone_number"] = ""
    st.session_state["register_password"] = ""
    st.session_state["register_password_confirm"] = ""


clear_browser_auth_token = st.session_state.pop(
    "_clear_auth_session_storage", False
)
browser_auth_state = _AUTH_SESSION_BRIDGE(
    token_to_store=st.session_state.get("_auth_session_token"),
    clear=clear_browser_auth_token,
    key="auth_session_storage_bridge",
    default=None,
)
if browser_auth_state is None:
    st.info("Checking your login session...")
    st.stop()

if isinstance(browser_auth_state, dict):
    browser_auth_token = browser_auth_state.get("token")
    browser_storage_available = (
        browser_auth_state.get("storage_available") is True
    )
else:
    browser_auth_token = None
    browser_storage_available = False

if not browser_storage_available:
    st.warning(
        "This browser does not allow tab session storage. Your login will not "
        "be restored after a page refresh."
    )

if st.session_state["is_authenticated"]:
    active_user = _get_auth_session_user(
        st.session_state.get("_auth_session_token")
    )
    if active_user is None:
        st.session_state["is_authenticated"] = False
        for key in (
            "auth_user_id",
            "auth_user_email",
            "auth_user_phone",
            "auth_user_role",
            "_auth_session_token",
        ):
            st.session_state.pop(key, None)
        st.session_state["_clear_auth_session_storage"] = True
        st.rerun()
else:
    restored_user = _get_auth_session_user(browser_auth_token)
    if restored_user is not None:
        _set_authenticated_user(restored_user)
        st.session_state["_auth_session_token"] = browser_auth_token


if not st.session_state["is_authenticated"]:
    with st.container(key="agrisense_auth_screen"):
        st.markdown(
            """
            <style>
            .stApp:has(.st-key-agrisense_auth_screen) {
                background-color: #F7F9F7 !important;
            }
            .stApp:has(.st-key-agrisense_auth_screen) [data-testid="stAppViewContainer"],
            .stApp:has(.st-key-agrisense_auth_screen) [data-testid="stMain"],
            .stApp:has(.st-key-agrisense_auth_screen) [data-testid="stHeader"],
            .stApp:has(.st-key-agrisense_auth_screen) [data-testid="stSidebar"] {
                background-color: #F7F9F7 !important;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_screen {
                min-height: 90vh;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card {
                background-color: #FFFFFF;
                border: 1px solid #E0E5E0;
                border-radius: 18px;
                box-shadow: 0 12px 32px rgba(27, 94, 32, 0.08);
                padding: 1.5rem 2rem;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card h1 {
                color: #1B5E20 !important;
                text-align: center;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card p,
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card label,
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card [role="radio"] {
                color: #263238 !important;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card [data-testid="stTextInput"] input {
                background-color: #FFFFFF !important;
                color: #263238 !important;
                border: 1px solid #CFD8DC !important;
                border-radius: 10px !important;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card [data-testid="stTextInput"] input::placeholder {
                color: #000000 !important;
                opacity: 1;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card [data-testid="stTextInput"] input:focus {
                border-color: #2E7D32 !important;
                box-shadow: 0 0 0 1px #2E7D32 !important;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card [data-testid="stTextInput"] button {
                background-color: transparent !important;
                border: 0 !important;
                color: #546E7A !important;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card [data-testid="stFormSubmitButton"] button {
                background-color: #2E7D32 !important;
                border: 1px solid #2E7D32 !important;
                border-radius: 10px !important;
                color: #FFFFFF !important;
            }
            .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card [data-testid="stFormSubmitButton"] button:hover {
                background-color: #1B5E20 !important;
                border-color: #1B5E20 !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
        if st.session_state["app_theme"] == MODERN_THEME:
            st.markdown(
                """
                <style>
                .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card h1,
                .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card p,
                .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card label,
                .stApp:has(.st-key-agrisense_auth_screen) .st-key-agrisense_auth_card [role="radio"] {
                    color: #000000 !important;
                }
                </style>
                """,
                unsafe_allow_html=True,
            )
        _, auth_col, _ = st.columns([1, 1.2, 1])
        with auth_col:
            with st.container(key="agrisense_auth_card"):
                st.markdown(
                    "<div style='text-align:center; font-size:42px; margin-top:2vh;'>🌿</div>",
                    unsafe_allow_html=True,
                )
                st.title("AgriSense")
                st.caption("Sign in or create a Farmer account to continue.")
                st.radio(
                    "Authentication",
                    ("Login", "Register"),
                    horizontal=True,
                    label_visibility="collapsed",
                    key="auth_mode",
                    on_change=clear_auth_feedback,
                )

                if st.session_state.get("_auth_error"):
                    st.error(st.session_state["_auth_error"])
                if st.session_state.get("_auth_notice"):
                    st.success(st.session_state["_auth_notice"])

                if st.session_state["auth_mode"] == "Login":
                    with st.form("login_form"):
                        st.text_input(
                            "Email address or Phone number",
                            placeholder="Enter your email address or phone number",
                            key="login_identifier",
                        )
                        st.text_input(
                            "Password",
                            placeholder="Enter your password",
                            type="password",
                            key="login_password",
                        )
                        st.form_submit_button(
                            "Log in",
                            type="primary",
                            use_container_width=True,
                            on_click=login_with_email,
                        )
                else:
                    registration_method = st.radio(
                        "Registration option",
                        ("Register with Email", "Register with Phone Number"),
                        horizontal=True,
                        key="registration_method",
                        on_change=clear_auth_feedback,
                    )
                    with st.form("farmer_registration_form"):
                        if registration_method == "Register with Email":
                            st.text_input(
                                "Email address",
                                placeholder="Enter your email address",
                                key="register_email",
                            )
                        else:
                            st.text_input(
                                "Mobile number",
                                placeholder="Enter your 10-digit mobile number",
                                key="register_phone_number",
                            )
                        st.text_input(
                            "Password",
                            placeholder="Enter your password",
                            type="password",
                            key="register_password",
                        )
                        st.text_input(
                            "Confirm Password",
                            placeholder="Re-enter your password",
                            type="password",
                            key="register_password_confirm",
                        )
                        st.form_submit_button(
                            "Create Farmer account",
                            type="primary",
                            use_container_width=True,
                            on_click=register_farmer,
                        )
    st.stop()

profile_settings = get_profile_settings()
farmer_records = get_all_farmers()
if "_profile_language_initialized" not in st.session_state:
    preferred_language = profile_settings["preferred_language"]
    st.session_state["lang"] = "te" if preferred_language == "Telugu" else "en"
    st.session_state["sidebar_nav_radio"] = page_nav_label(st.session_state["page"])
    st.session_state["_profile_language_initialized"] = True

if st.session_state["gee_service"] is None:
    st.session_state["gee_service"] = GEESentinelService(
        project_id=profile_settings["gee_project_id"] or None
    )

if st.session_state["app_theme"] == MODERN_THEME:
    st.markdown("""
    <style>
    [data-testid="stMain"] {
        background-color: #F6F8F6 !important;
        color: #000000 !important;
    }
    [data-testid="stMain"] .block-container {
        background-color: #F6F8F6 !important;
    }
    [data-testid="stMain"] h1,
    [data-testid="stMain"] h2,
    [data-testid="stMain"] h3,
    [data-testid="stMain"] h4,
    [data-testid="stMain"] .panel-title,
    [data-testid="stMain"] .kpi-label,
    [data-testid="stMain"] .kpi-value,
    [data-testid="stMain"] .alert-title,
    [data-testid="stMain"] .alert-desc,
    [data-testid="stMain"] .alert-time,
    [data-testid="stMain"] .irrig-title {
        color: #000000 !important;
    }
    [data-testid="stMain"] .legend-item,
    [data-testid="stMain"] [style*="color: rgb(255, 255, 255)"],
    [data-testid="stMain"] [style*="color: rgb(248, 250, 252)"],
    [data-testid="stMain"] [style*="color: rgb(100, 116, 139)"],
    [data-testid="stMain"] [data-testid="stWidgetLabel"] p,
    [data-testid="stMain"] [data-testid="stCaptionContainer"] {
        color: #000000 !important;
    }
    [data-testid="stMain"] .panel,
    [data-testid="stMain"] .kpi-card,
    [data-testid="stMain"] .hero-box,
    [data-testid="stMain"] .wx-day,
    [data-testid="stMain"] .farm-card,
    [data-testid="stMain"] .st-key-irrigation_crop_guidance_panel,
    [data-testid="stMain"] .st-key-nav_panel_field_summary,
    [data-testid="stMain"] .st-key-nav_panel_alerts,
    [data-testid="stMain"] .st-key-nav_panel_irrigation,
    [data-testid="stMain"] .st-key-nav_panel_weather {
        background: #FFFFFF !important;
        border-color: #E1E7E2 !important;
        box-shadow: 0 2px 10px rgba(38,51,44,0.06) !important;
        color: #000000 !important;
    }
    [data-testid="stMain"] [style*="background: rgb(14, 43, 36)"],
    [data-testid="stMain"] [style*="background-color: rgb(14, 43, 36)"],
    [data-testid="stMain"] [style*="background: rgb(10, 31, 26)"],
    [data-testid="stMain"] [style*="background-color: rgb(10, 31, 26)"] {
        background-color: #FFFFFF !important;
        border-color: #E1E7E2 !important;
    }
    [data-testid="stMain"] [style*="background: rgba(0, 0, 0, 0.2)"],
    [data-testid="stMain"] [style*="background: rgba(0, 0, 0, 0.25)"],
    [data-testid="stMain"] [style*="background: rgba(0, 0, 0, 0.3)"],
    [data-testid="stMain"] [style*="background-color: rgba(0, 0, 0, 0.2)"],
    [data-testid="stMain"] [style*="background-color: rgba(0, 0, 0, 0.25)"],
    [data-testid="stMain"] [style*="background-color: rgba(0, 0, 0, 0.3)"] {
        background-color: #F6F8F6 !important;
        border-color: #E1E7E2 !important;
    }
    [data-testid="stMain"] [style*="height: 1px"][style*="background: rgba(255,255,255"] {
        background: #DCE3DE !important;
    }
    [data-testid="stMain"] [style*="color: rgb(16, 185, 129)"],
    [data-testid="stMain"] [style*="color: rgb(52, 211, 153)"] {
        color: #15803D !important;
    }
    [data-testid="stMain"] [style*="color: rgb(56, 189, 248)"] {
        color: #0369A1 !important;
    }
    [data-testid="stMain"] [style*="color: rgb(234, 179, 8)"],
    [data-testid="stMain"] [style*="color: rgb(245, 158, 11)"],
    [data-testid="stMain"] [style*="color: rgb(251, 191, 36)"] {
        color: #A16207 !important;
    }
    [data-testid="stMain"] [style*="color: rgb(239, 68, 68)"] {
        color: #B91C1C !important;
    }
    [data-testid="stMain"] .badge-red,
    [data-testid="stMain"] .status-alert {
        color: #B91C1C !important;
    }
    [data-testid="stMain"] .badge-green,
    [data-testid="stMain"] .status-good {
        color: #15803D !important;
    }
    [data-testid="stMain"] .badge-yellow,
    [data-testid="stMain"] .status-watch {
        color: #A16207 !important;
    }
    [data-testid="stMain"] .badge-blue {
        color: #0369A1 !important;
    }
    [data-testid="stMain"] .qa-btn {
        background: #FFFFFF !important;
        border-color: #D5DDD7 !important;
        color: #000000 !important;
    }
    [data-testid="stMain"] div[data-testid="stPopover"] button {
        background: #FFFFFF !important;
        border-color: #D5DDD7 !important;
        color: #000000 !important;
    }
    [data-testid="stMain"] div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"],
    [data-testid="stMain"] div[data-testid="stButton"] > button[kind="primary"],
    [data-testid="stMain"] [data-testid="stFormSubmitButton"] button {
        background: #2F7D46 !important;
        border: 1px solid #2F7D46 !important;
        color: #FFFFFF !important;
    }
    [data-testid="stMain"] div[data-testid="stButton"] > button[data-testid="stBaseButton-secondary"],
    [data-testid="stMain"] div[data-testid="stButton"] > button[kind="secondary"] {
        background: #FFFFFF !important;
        border: 1px solid #D5DDD7 !important;
        color: #000000 !important;
    }
    [data-testid="stMain"] div[data-testid="stButton"] > button[data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stMain"] div[data-testid="stButton"] > button[kind="secondary"]:hover {
        background: #F1F5F2 !important;
    }
    [data-testid="stMain"] div[data-testid="stTextInput"] input,
    [data-testid="stMain"] div[data-testid="stTextArea"] textarea,
    [data-testid="stMain"] div[data-testid="stDateInput"] input,
    [data-testid="stMain"] div[data-testid="stNumberInput"] input,
    [data-testid="stMain"] div[data-testid="stSelectbox"] > div,
    [data-testid="stMain"] div[data-testid="stSelectbox"] [data-baseweb="select"] > div {
        background: #FFFFFF !important;
        border-color: #D5DDD7 !important;
        color: #26332C !important;
    }
    [data-testid="stMain"] div[data-testid="stTextInput"] input::placeholder,
    [data-testid="stMain"] div[data-testid="stTextArea"] textarea::placeholder {
        color: #000000 !important;
        opacity: 1 !important;
    }
    [data-testid="stMain"] div[data-testid="stSelectbox"] [role="combobox"],
    [data-testid="stMain"] div[data-testid="stSelectbox"] span {
        color: #000000 !important;
    }
    [data-testid="stMain"] div[data-testid="stRadio"] label {
        color: #000000 !important;
    }
    [data-testid="stMain"] div[data-testid="stRadio"] label:has(input:checked) {
        color: #15803D !important;
    }
    [data-testid="stMain"] button[data-baseweb="tab"] {
        color: #000000 !important;
    }
    [data-testid="stMain"] button[data-baseweb="tab"][aria-selected="true"] {
        color: #15803D !important;
    }
    [data-testid="stMain"] .st-key-nav_link_alerts div[data-testid="stButton"] > button {
        color: #B91C1C !important;
    }
    [data-testid="stMain"] .st-key-nav_link_field_summary div[data-testid="stButton"] > button,
    [data-testid="stMain"] .st-key-nav_link_weather div[data-testid="stButton"] > button {
        color: #15803D !important;
    }
    [data-testid="stMain"] .st-key-nav_link_irrigation div[data-testid="stButton"] > button {
        color: #0369A1 !important;
    }
    [data-testid="stMain"] div[data-testid="stDataFrame"] {
        background: #FFFFFF !important;
        border: 1px solid #E1E7E2 !important;
    }
    [data-testid="stMain"] div[data-testid="stDataFrame"] table {
        background: #FFFFFF !important;
    }
    [data-testid="stMain"] div[data-testid="stDataFrame"] th,
    [data-testid="stMain"] div[data-testid="stDataFrame"] td {
        background: #FFFFFF !important;
        color: #000000 !important;
        border-color: #E1E7E2 !important;
    }
    [data-testid="stMain"] [data-testid="stPlotlyChart"] .xtick text,
    [data-testid="stMain"] [data-testid="stPlotlyChart"] .ytick text,
    [data-testid="stMain"] [data-testid="stPlotlyChart"] .legendtext,
    [data-testid="stMain"] [data-testid="stPlotlyChart"] .gtitle,
    [data-testid="stMain"] [data-testid="stPlotlyChart"] .xtitle,
    [data-testid="stMain"] [data-testid="stPlotlyChart"] .ytitle {
        fill: #000000 !important;
    }
    [data-testid="stMain"] .farm-card {
        height: 100%;
        min-height: 225px;
        padding: 18px !important;
    }
    [data-testid="stMain"] .farm-card-title {
        color: #000000 !important;
        font-size: 16px;
        font-weight: 800;
        line-height: 1.35;
        overflow-wrap: anywhere;
    }
    [data-testid="stMain"] .farm-card-meta,
    [data-testid="stMain"] .farm-card-label {
        color: #46534B !important;
    }
    [data-testid="stMain"] .farm-card-metric {
        color: #000000 !important;
        font-size: 15px;
        font-weight: 700;
        overflow-wrap: anywhere;
    }
    /* Modern theme: override the inline HEX colors used by legacy dashboard markup. */
    [data-testid="stMain"] [style*="color: #FFFFFF"],
    [data-testid="stMain"] [style*="color:#FFFFFF"],
    [data-testid="stMain"] [style*="color: #fff"],
    [data-testid="stMain"] [style*="color:#fff"],
    [data-testid="stMain"] [style*="color: #e2e8f0"],
    [data-testid="stMain"] [style*="color:#e2e8f0"],
    [data-testid="stMain"] [style*="color: #64748b"],
    [data-testid="stMain"] [style*="color:#64748b"],
    [data-testid="stMain"] [style*="color: #94a3b8"],
    [data-testid="stMain"] [style*="color:#94a3b8"] {
        color: #000000 !important;
    }
    [data-testid="stMain"] [style*="background: #0e2b24"],
    [data-testid="stMain"] [style*="background:#0e2b24"],
    [data-testid="stMain"] [style*="background-color: #0e2b24"],
    [data-testid="stMain"] [style*="background-color:#0e2b24"],
    [data-testid="stMain"] [style*="background: #0a1f1a"],
    [data-testid="stMain"] [style*="background:#0a1f1a"],
    [data-testid="stMain"] [style*="background-color: #0a1f1a"],
    [data-testid="stMain"] [style*="background-color:#0a1f1a"] {
        background: #FFFFFF !important;
        border-color: #E1E7E2 !important;
    }
    [data-testid="stMain"] [style*="background: rgba(0,0,0"],
    [data-testid="stMain"] [style*="background:rgba(0,0,0"],
    [data-testid="stMain"] [style*="background-color: rgba(0,0,0"],
    [data-testid="stMain"] [style*="background-color:rgba(0,0,0"] {
        background: #F3F6F3 !important;
        border-color: #E1E7E2 !important;
    }

    /* Satellite Maps: dark text on the light Modern workspace. */
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] [style*="color: #FFFFFF"],
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] [style*="color:#FFFFFF"],
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] [data-testid="stWidgetLabel"],
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] [data-testid="stWidgetLabel"] p,
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] [data-testid="stCaptionContainer"],
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] .st-key-sat_field_boundary_confirmation label {
        color: #26332C !important;
    }
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] div[data-testid="stTextArea"] textarea,
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] div[data-testid="stTextInput"] input,
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] div[data-testid="stDateInput"] input,
    .stApp:has(.st-key-sat_boundary_mode) [data-testid="stMain"] div[data-testid="stSelectbox"] > div {
        background: #FFFFFF !important;
        color: #26332C !important;
        border-color: #C9D4CC !important;
    }

    /* Move Back to Dashboard controls higher on every module page. */
    [data-testid="stMain"] .st-key-back_to_dashboard_farms,
    [data-testid="stMain"] .st-key-back_to_dashboard_satellite,
    [data-testid="stMain"] .st-key-back_to_dashboard_weather,
    [data-testid="stMain"] .st-key-back_to_dashboard_irrigation,
    [data-testid="stMain"] .st-key-back_to_dashboard_reports,
    [data-testid="stMain"] .st-key-back_to_dashboard_settings {
        position: relative !important;
        top: -32px !important;
        margin-top: -32px !important;
        margin-bottom: 2px !important;
    }

    /* Farmer profile popover: Streamlit may render the popover in a portal
       outside .stApp, so target the popover body without an .stApp prefix. */
    [data-testid="stPopoverBody"] {
        background: #FFFFFF !important;
        color: #26332C !important;
    }
    [data-testid="stPopoverBody"] *,
    [data-testid="stPopoverBody"] p,
    [data-testid="stPopoverBody"] b,
    [data-testid="stPopoverBody"] span,
    [data-testid="stPopoverBody"] div {
        color: #26332C !important;
        opacity: 1 !important;
    }
    [data-testid="stPopoverBody"] [data-testid="stButton"] button {
        color: #FFFFFF !important;
    }
    </style>
    """, unsafe_allow_html=True)

# ─── Demo Data ──────────────────────────────────────────────────────────────────
FARMS = {
    "Green Valley Farm": {
        "acres": 12.5,
        "fields": 2,
        "crop": "Maize",
        "growth": "Vegetative",
        "ndvi": 0.78,
        "ndmi": 0.22,
        "health_pct": 78,
        "moisture_pct": 68,
        "coords": [
            [79.6200, 17.9610],
            [79.6280, 17.9610],
            [79.6280, 17.9660],
            [79.6200, 17.9660],
            [79.6200, 17.9610],
        ],
    },
    "Sunrise Paddy Farm": {
        "acres": 8.2,
        "fields": 1,
        "crop": "Paddy",
        "growth": "Flowering",
        "ndvi": 0.72,
        "ndmi": 0.30,
        "health_pct": 87,
        "moisture_pct": 62,
        "coords": [
            [79.6145, 17.9640],
            [79.6215, 17.9640],
            [79.6215, 17.9695],
            [79.6145, 17.9695],
            [79.6145, 17.9640],
        ],
    },
    "Karimnagar Cotton Plot": {
        "acres": 5.5,
        "fields": 1,
        "crop": "Cotton",
        "growth": "Boll Formation",
        "ndvi": 0.61,
        "ndmi": 0.12,
        "health_pct": 62,
        "moisture_pct": 44,
        "coords": [
            [79.1100, 18.4330],
            [79.1175, 18.4330],
            [79.1175, 18.4380],
            [79.1100, 18.4380],
            [79.1100, 18.4330],
        ],
    },
}

def finite_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if np.isfinite(number) else None


registered_fields = (
    get_all_fields()
    if st.session_state["app_theme"] == MODERN_THEME
    else []
)
registered_fields_by_name = {
    field["name"]: field
    for field in registered_fields
}
registered_fields_by_id = {
    field["id"]: field
    for field in registered_fields
}
ALL_FARMS = (
    list(registered_fields_by_id)
    if st.session_state["app_theme"] == MODERN_THEME and registered_fields
    else list(FARMS)
)

# Modern selections use database field IDs so fields with the same name stay distinct.
if st.session_state["app_theme"] == MODERN_THEME and registered_fields:
    selected_field_id = st.session_state.get("dashboard_field_id")
    if selected_field_id not in registered_fields_by_id:
        previous_name = st.session_state.get("farm")
        matching_fields = [
            field for field in registered_fields
            if field.get("name") == previous_name
        ]
        selected_field_id = (
            matching_fields[0]["id"] if matching_fields else ALL_FARMS[0]
        )
    selected_registered_field = registered_fields_by_id[selected_field_id]
    farm_name = selected_registered_field["name"]
    field_id = selected_registered_field["id"]
    st.session_state["farm"] = farm_name
    st.session_state["farm_selector_v2"] = field_id
    st.session_state["dashboard_field_id"] = field_id

    field_history_records = [
        record for record in get_field_history(field_id)
        if record.get("data_source") == "live"
    ]
    latest_saved_record = (
        field_history_records[-1] if field_history_records else {}
    )
    try:
        stored_coordinates = json.loads(
            selected_registered_field.get("coordinates_json") or "[]"
        )
        coords = normalize_polygon_coords({
            "type": "Polygon",
            "coordinates": [stored_coordinates],
        })
    except (TypeError, ValueError, json.JSONDecodeError):
        coords = []

    F = {
        "acres": finite_number(selected_registered_field.get("area_acres")),
        "fields": 1,
        "crop": selected_registered_field.get("crop") or "Not recorded",
        "growth": "Not recorded",
        "ndvi": finite_number(latest_saved_record.get("mean_ndvi")),
        "ndmi": finite_number(latest_saved_record.get("mean_ndmi")),
        "ndwi": finite_number(latest_saved_record.get("mean_ndwi")),
        "health_pct": None,
        "moisture_pct": None,
        "health_status": latest_saved_record.get("health_status"),
        "moisture_status": latest_saved_record.get("moisture_status"),
        "coords": coords,
        "field_id": field_id,
        "history": field_history_records,
    }
else:
    farm_name = st.session_state["farm"]
    if farm_name not in FARMS:
        farm_name = ALL_FARMS[0]
        st.session_state["farm"] = farm_name
    F = FARMS[farm_name]
    coords = F["coords"]
    field_id = None
    latest_saved_record = {}
    field_history_records = []

centroid_lon = (
    float(np.mean([point[0] for point in coords])) if coords else None
)
centroid_lat = (
    float(np.mean([point[1] for point in coords])) if coords else None
)
crop = F["crop"]
mean_ndvi = F["ndvi"]
mean_ndmi = F["ndmi"]
mean_ndwi = F.get("ndwi", -0.22)
health_pct = F.get("health_pct")
moisture_pct = F.get("moisture_pct")
if centroid_lat is not None and centroid_lon is not None:
    weather_observation = cached_live_weather(centroid_lat, centroid_lon)
else:
    weather_observation = {
        "is_live": False,
        "daily_forecast": [],
        "location": "Unavailable",
        "temp": "Unavailable",
        "humidity": "Unavailable",
        "wind_speed": "Unavailable",
        "precipitation": "Unavailable",
        "category": "unavailable",
        "error": "No valid registered field boundary is available.",
    }

latest_satellite_analysis = st.session_state.get("latest_satellite_analysis")
analysis_values = None
if st.session_state["app_theme"] == MODERN_THEME:
    analysis_source_label = (
        "Saved analysis history (source not verified)"
        if latest_saved_record
        else "No saved analysis available"
    )
    analysis_matches_field = bool(
        latest_satellite_analysis
        and latest_satellite_analysis.get("field_id") == field_id
        and latest_satellite_analysis.get("data")
    )
else:
    analysis_source_label = "Demonstration farm values"
    analysis_matches_field = bool(
        latest_satellite_analysis
        and latest_satellite_analysis.get("farm_name") == farm_name
        and latest_satellite_analysis.get("data")
    )

if analysis_matches_field:
    analysis_values = latest_satellite_analysis["data"]
    live_ndvi = finite_number(analysis_values.get("mean_ndvi"))
    live_ndmi = finite_number(analysis_values.get("mean_ndmi"))
    live_ndwi = finite_number(analysis_values.get("mean_ndwi"))
    if live_ndvi is not None:
        mean_ndvi = live_ndvi
    if live_ndmi is not None:
        mean_ndmi = live_ndmi
    if live_ndwi is not None:
        mean_ndwi = live_ndwi
    if not analysis_values.get("is_simulated", True):
        if st.session_state["app_theme"] != MODERN_THEME and mean_ndvi is not None:
            health_pct = max(0, min(100, round(mean_ndvi * 100)))
        analysis_source_label = "Live Sentinel-2 analysis"
    else:
        analysis_source_label = "Simulated satellite analysis (DEMO)"
    if st.session_state["app_theme"] == MODERN_THEME:
        F["health_status"] = F.get("health_status") or (
            "Healthy" if mean_ndvi is not None and mean_ndvi >= 0.55
            else "Moderate" if mean_ndvi is not None and mean_ndvi >= 0.35
            else "Stressed" if mean_ndvi is not None
            else None
        )
        F["moisture_status"] = F.get("moisture_status") or (
            "Good Moisture" if mean_ndmi is not None and mean_ndmi >= 0.30
            else "Moderate Moisture" if mean_ndmi is not None and mean_ndmi >= 0.10
            else "Possible Water Stress" if mean_ndmi is not None
            else None
        )
live_satellite_metrics = bool(
    analysis_values and not analysis_values.get("is_simulated", True)
)

if mean_ndvi is not None and mean_ndmi is not None:
    irrig_title, irrig_desc, irrig_mm, irrig_days, irrig_col = irrigation_advisory(
        mean_ndvi, mean_ndmi, weather_observation
    )
else:
    irrig_title = "Analysis unavailable"
    irrig_desc = "Run a valid satellite analysis to generate a field-specific recommendation."
    irrig_mm = "Unavailable"
    irrig_days = "Unavailable"
    irrig_col = "#64748b"

# NDVI trend data (7 dates). This is explicitly a demonstration series;
# use a safe fallback when no verified NDVI value is available.
today = datetime.now()
trend_dates = [(today - timedelta(days=6-i)).strftime("%b %d") for i in range(7)]
trend_anchor = finite_number(mean_ndvi)
base = (trend_anchor - 0.28) if trend_anchor is not None else 0.28
trend_f1 = [round(float(np.clip(base + i * 0.045, 0, 1)), 2) for i in range(7)]
trend_f2 = [round(float(np.clip(base - 0.06 + i * 0.035, 0, 1)), 2) for i in range(7)]
trend_source_label = "Demonstration trend (not historical observations)"


def current_report_record():
    data = analysis_values or {}
    if st.session_state["app_theme"] == MODERN_THEME:
        report_ndvi = finite_number(data.get("mean_ndvi"))
        report_ndmi = finite_number(data.get("mean_ndmi"))
        report_ndwi = finite_number(data.get("mean_ndwi"))
        report_health_status = data.get("health_status") or F.get("health_status")
        report_moisture_status = data.get("moisture_status") or F.get("moisture_status")
        if not report_health_status and report_ndvi is not None:
            report_health_status = (
                "Healthy" if report_ndvi >= 0.55
                else "Moderate" if report_ndvi >= 0.35
                else "Stressed"
            )
        if not report_moisture_status and report_ndmi is not None:
            report_moisture_status = (
                "Good Moisture" if report_ndmi >= 0.30
                else "Moderate Moisture" if report_ndmi >= 0.10
                else "Possible Water Stress"
            )
        return {
            "field_id": field_id,
            "name": farm_name,
            "crop": crop,
            "analysis_date": (
                latest_saved_record.get("analysis_date")
                or (
                    datetime.now().strftime("%Y-%m-%d")
                    if analysis_values
                    else None
                )
            ),
            "satellite_image_date": (
                data.get("image_date")
                or latest_saved_record.get("satellite_image_date")
            ),
            "satellite_scene_id": (
                data.get("scene_id")
                or latest_saved_record.get("satellite_scene_id")
            ),
            "cloud_cover": (
                data.get("cloud_cover")
                if data.get("cloud_cover") is not None
                else latest_saved_record.get("cloud_cover")
            ),
            "mean_ndvi": report_ndvi,
            "min_ndvi": finite_number(data.get("min_ndvi"))
            if data.get("min_ndvi") is not None
            else finite_number(latest_saved_record.get("min_ndvi")),
            "max_ndvi": finite_number(data.get("max_ndvi"))
            if data.get("max_ndvi") is not None
            else finite_number(latest_saved_record.get("max_ndvi")),
            "mean_ndmi": report_ndmi,
            "mean_ndwi": report_ndwi,
            "health_status": report_health_status,
            "moisture_status": report_moisture_status,
            "irrigation_recommendation": (
                latest_saved_record.get("irrigation_recommendation")
                if not analysis_values
                else irrig_title
            ),
            "advisory_text": (
                latest_saved_record.get("advisory_text")
                if not analysis_values
                else irrig_desc
            ),
            "data_source": analysis_source_label,
            "weather_condition": (
                latest_saved_record.get("weather_condition")
                or (
                    weather_observation.get("category")
                    if weather_observation.get("is_live")
                    else None
                )
            ),
        }
    return {
        "field_id": f"DEMO-{farm_name.upper().replace(' ', '-')}",
        "name": farm_name,
        "crop": crop,
        "analysis_date": datetime.now().strftime("%Y-%m-%d"),
        "satellite_image_date": data.get("image_date", "N/A"),
        "satellite_scene_id": data.get("scene_id", "No live satellite scene"),
        "cloud_cover": data.get("cloud_cover", "N/A"),
        "mean_ndvi": mean_ndvi,
        "min_ndvi": data.get("min_ndvi", mean_ndvi),
        "max_ndvi": data.get("max_ndvi", mean_ndvi),
        "mean_ndmi": mean_ndmi,
        "mean_ndwi": mean_ndwi,
        "health_status": "Healthy" if mean_ndvi >= 0.55 else ("Moderate" if mean_ndvi >= 0.35 else "Stressed"),
        "moisture_status": "Good Moisture" if mean_ndmi >= 0.30 else ("Moderate Moisture" if mean_ndmi >= 0.10 else "Possible Water Stress"),
        "irrigation_recommendation": irrig_title,
        "advisory_text": irrig_desc,
        "data_source": analysis_source_label,
        "weather_condition": weather_observation.get("category", "unavailable") if weather_observation.get("is_live") else "Demo / unavailable",
    }

# ─── SIDEBAR ───────────────────────────────────────────────────────────────────
sidebar_brand_name = (
    "AgriSense"
    if st.session_state["app_theme"] == MODERN_THEME
    else "AgroSat"
)
with st.sidebar:
    # Logo
    html(f"""
    <div style="padding: 20px 16px 8px 16px;">
        <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 4px;">
            <div style="background: linear-gradient(135deg, #10b981, #059669); width: 36px; height: 36px;
                        border-radius: 10px; display: flex; align-items: center; justify-content: center;
                        font-size: 18px; flex-shrink: 0;">🌿</div>
            <div>
                <div style="font-size: 20px; font-weight: 800; color: #10b981; letter-spacing: -0.3px;">{sidebar_brand_name}</div>
                <div style="font-size: 10px; color: #FFFFFF; margin-top: -2px;">Smart Agriculture Dashboard</div>
            </div>
        </div>
        <div style="font-size: 9.5px; color: #FFFFFF; margin-top: 2px; padding: 0 2px;">
            Smarter Farms · Healthier Tomorrow
        </div>
    </div>
    <div style="height: 1px; background: rgba(255,255,255,0.07); margin: 8px 0;"></div>
    """)

    # Navigation
    page_names = list(PAGE_ICONS)
    pages = [page_nav_label(page_name) for page_name in page_names]
    page_idx = page_names.index(st.session_state["page"]) if st.session_state["page"] in page_names else 0

    selected_nav = st.radio(
        tr("Navigation"),
        pages,
        index=page_idx,
        label_visibility="collapsed",
        key="sidebar_nav_radio"
    )
    st.session_state["page"] = page_names[pages.index(selected_nav)]

    html('<div style="height: 1px; background: rgba(255,255,255,0.07); margin: 8px 0;"></div>')

    # Language
    lang_c1, lang_c2 = st.columns(2)
    with lang_c1:
        st.button(
            "🇬🇧 EN",
            use_container_width=True,
            key="btn_lang_en_v2",
            on_click=set_language,
            args=("en",),
        )
    with lang_c2:
        st.button(
            "🇮🇳 తె",
            use_container_width=True,
            key="btn_lang_te_v2",
            on_click=set_language,
            args=("te",),
        )

    # Bottom satellite decoration
    html("""
    <div style="position: absolute; bottom: 60px; left: 16px; right: 16px; pointer-events: none;">
        <div style="text-align: center; opacity: 0.35;">
            <div style="font-size: 40px; margin-bottom: 4px;">🛰️</div>
            <div style="font-size: 9.5px; color: #FFFFFF; line-height: 1.5;">
                Powered by Satellite Data<br/>& Smart Analytics
            </div>
        </div>
    </div>
    <div style="position: absolute; bottom: 12px; left: 0; right: 0; text-align: center; font-size: 9px; color: #FFFFFF; pointer-events: none;">
        AgroSat v1.0 · Concept Visual · SEVA Challenge
    </div>
    """)


def navigate_to_page(page_name, nav_label=None):
    st.session_state["page"] = page_name
    st.session_state["sidebar_nav_radio"] = page_nav_label(page_name)


def settings_back_to_dashboard():
    st.session_state["page"] = "Dashboard"
    st.session_state["sidebar_nav_radio"] = "📊 Dashboard"


def save_farmer_from_settings():
    try:
        save_farmer_profile(
            st.session_state.get("new_farmer_full_name", ""),
            st.session_state.get("new_farmer_village", ""),
            st.session_state.get("new_farmer_mobile", ""),
            st.session_state.get("new_farmer_language", "English"),
        )
    except ValueError as exc:
        st.session_state["_farmer_save_error"] = str(exc)
        st.session_state.pop("_farmer_saved_notice", None)
    else:
        st.session_state.pop("_farmer_save_error", None)
        st.session_state["_farmer_saved_notice"] = "Farmer saved successfully."
        st.session_state["_show_farmer_form"] = False
        for key in (
            "new_farmer_full_name",
            "new_farmer_village",
            "new_farmer_mobile",
        ):
            st.session_state.pop(key, None)
        st.session_state["new_farmer_language"] = "English"


def render_panel_navigation(title, link_label, page_name, nav_label, button_key):
    title_col, link_col = st.columns([4, 1])
    with title_col:
        html(f'<div class="panel-header"><div class="panel-title">{title}</div></div>')
    with link_col:
        st.button(
            tr(link_label),
            key=button_key,
            on_click=navigate_to_page,
            args=(page_name, nav_label),
        )


def select_farm_and_return_to_dashboard(farm_name):
    st.session_state["farm"] = farm_name
    st.session_state["farm_selector_v2"] = farm_name
    st.session_state["page"] = "Dashboard"
    st.session_state["sidebar_nav_radio"] = page_nav_label("Dashboard")
    st.session_state.pop("_sat_drawn_boundary", None)


def select_registered_field_and_return_to_dashboard(field_id):
    selected_field = registered_fields_by_id.get(field_id)
    if selected_field is None:
        return
    st.session_state["dashboard_field_id"] = field_id
    st.session_state["farm"] = selected_field["name"]
    st.session_state["farm_selector_v2"] = field_id
    st.session_state["page"] = "Dashboard"
    st.session_state["sidebar_nav_radio"] = page_nav_label("Dashboard")
    st.session_state.pop("_sat_drawn_boundary", None)


def start_satellite_analysis_run():
    st.session_state["_satellite_analysis_run_id"] = uuid.uuid4().hex


def logout_to_dashboard():
    auth_session_token = st.session_state.pop("_auth_session_token", None)
    _revoke_auth_session(auth_session_token)
    st.session_state["_clear_auth_session_storage"] = True

    for key in (
        "authenticated", "is_authenticated", "is_logged_in", "logged_in",
        "user", "user_id", "username", "auth_token", "access_token",
        "auth_user_id", "auth_user_email", "auth_user_phone", "auth_user_role",
    ):
        st.session_state.pop(key, None)

    for key in (
        "login_identifier",
        "login_password",
        "register_email",
        "register_phone_number",
        "register_password",
        "register_password_confirm",
    ):
        st.session_state.pop(key, None)
    st.session_state["auth_mode"] = "Login"
    st.session_state.pop("_auth_error", None)
    st.session_state.pop("_auth_notice", None)
    st.session_state.pop("_logout_notice", None)

    for key in ("page", "crop", "farm", "lang", "wx_mode"):
        st.session_state[key] = DEFAULTS[key]

    st.session_state["sidebar_nav_radio"] = page_nav_label("Dashboard")
    st.session_state["farm_selector_v2"] = DEFAULTS["farm"]
    st.session_state["top_search_v2"] = ""
    for key in ("latest_satellite_analysis", "_sat_drawn_boundary", "sat_uploaded_boundary"):
        st.session_state.pop(key, None)


def search_records(query):
    query = query.strip().casefold()
    results = []
    if not query:
        return results

    for name, farm in FARMS.items():
        details = f"{farm['crop']} · {farm['acres']} acres"
        if query in f"{name} {details}".casefold():
            results.append({"Type": tr("Farm"), "Name": name, "Details": details})

    for field in get_all_fields():
        searchable = " ".join(
            str(field.get(key) or "")
            for key in ("name", "farmer_name", "village", "mandal", "district", "crop", "variety", "id")
        )
        if query in searchable.casefold():
            details = " · ".join(
                str(field.get(key) or "")
                for key in ("crop", "village", "district")
                if field.get(key)
            )
            results.append({"Type": tr("Field"), "Name": field["name"], "Details": details})

    for alert in get_active_alerts():
        searchable = f"{alert.get('title', '')} {alert.get('description', '')} {alert.get('severity', '')}"
        if query in searchable.casefold():
            results.append({
                "Type": tr("Alert"),
                "Name": alert.get("title", ""),
                "Details": alert.get("description", ""),
            })

    return results


WEATHER_SCENARIOS = {
    "sunny": {
        "label": "☀️ Summer",
        "days": [("Today", "☀️", "32°C", "24°C", "#fbbf24"), ("Tomorrow", "⛅", "31°C", "23°C", "#FFFFFF"), ("Wed", "🌧️", "28°C", "22°C", "#38bdf8"), ("Thu", "⛅", "30°C", "21°C", "#FFFFFF"), ("Fri", "☀️", "32°C", "22°C", "#fbbf24")],
        "advisory": "Irrigate early morning (6–8 AM) to reduce evaporation.",
    },
    "rainy": {
        "label": "🌧️ Monsoon",
        "days": [("Today", "🌧️", "26°C", "20°C", "#38bdf8"), ("Tomorrow", "⛈️", "24°C", "19°C", "#38bdf8"), ("Wed", "🌧️", "25°C", "20°C", "#38bdf8"), ("Thu", "⛅", "28°C", "21°C", "#FFFFFF"), ("Fri", "☀️", "30°C", "22°C", "#fbbf24")],
        "advisory": "This is a monsoon scenario. Check actual rainfall before irrigating.",
    },
    "windy": {
        "label": "💨 Windy",
        "days": [("Today", "💨", "29°C", "21°C", "#2dd4bf"), ("Tomorrow", "🌬️", "27°C", "20°C", "#2dd4bf"), ("Wed", "⛅", "28°C", "20°C", "#FFFFFF"), ("Thu", "☀️", "31°C", "22°C", "#fbbf24"), ("Fri", "☀️", "32°C", "23°C", "#fbbf24")],
        "advisory": "Delay spraying in windy conditions to reduce drift.",
    },
}


def weather_display(weather, mode):
    scenario = WEATHER_SCENARIOS.get(mode, WEATHER_SCENARIOS["sunny"])
    daily_forecast = weather.get("daily_forecast")
    if (
        not weather.get("is_live")
        or not isinstance(daily_forecast, list)
        or not daily_forecast
    ):
        return scenario["days"], scenario["advisory"], False

    forecast_days = []
    for day in daily_forecast[:7]:
        if not isinstance(day, dict):
            continue
        try:
            rainfall = float(day["precipitation"])
            maximum = float(day["temperature_max"])
            minimum = float(day["temperature_min"])
        except (KeyError, TypeError, ValueError):
            continue
        if not np.isfinite([rainfall, maximum, minimum]).all():
            continue
        if rainfall >= 1:
            icon, color = "🌧️", "#38bdf8"
        elif maximum >= 32:
            icon, color = "☀️", "#fbbf24"
        else:
            icon, color = "⛅", "#FFFFFF"
        date_value = day.get("date")
        if date_value is None:
            continue
        try:
            day_label = datetime.strptime(date_value, "%Y-%m-%d").strftime("%a")
        except (TypeError, ValueError):
            day_label = str(date_value)
        forecast_days.append((
            day_label,
            icon,
            f"{maximum:.0f}°C",
            f"{minimum:.0f}°C",
            color,
        ))

    if not forecast_days:
        return scenario["days"], scenario["advisory"], False

    rain_next_three_days = 0.0
    for day in daily_forecast[:3]:
        if not isinstance(day, dict):
            continue
        try:
            rainfall = float(day["precipitation"])
        except (KeyError, TypeError, ValueError):
            continue
        if np.isfinite(rainfall):
            rain_next_three_days += rainfall
    if mode == "rainy":
        advisory = (
            f"Selected monsoon guidance: forecast rainfall is {rain_next_three_days:.1f} mm "
            "over the next 3 days. Check field drainage and soil moisture before irrigation."
        )
    elif mode == "windy":
        if weather["wind_speed"] >= 20:
            advisory = f"Live wind is {weather['wind_speed']:.1f} km/h. Avoid spraying until local wind conditions are safe."
        else:
            advisory = f"Live wind is {weather['wind_speed']:.1f} km/h. Check conditions at the field before spraying."
    elif rain_next_three_days >= 5:
        advisory = f"Forecast rainfall is {rain_next_three_days:.1f} mm in the next 3 days. Recheck soil moisture before irrigating."
    else:
        advisory = "No substantial rain is forecast in the next 3 days. If irrigation is needed, early morning reduces evaporation."
    return forecast_days, advisory, True


# ─── PAGE: DASHBOARD ───────────────────────────────────────────────────────────
if st.session_state["page"] == "Dashboard":
    if st.session_state.pop("_logout_notice", False):
        st.success(tr("Logged out. The dashboard has been reset."))

    # ── Top Header Bar ──────────────────────────────────────────────────────────
    hc1, hc2, hc3 = st.columns([0.8, 2.8, 1.2])

    with hc1:
        html("""
        <div class="dashboard-greeting" style="padding: 6px 0; margin-top: -58px;">
            <div style="font-size: 20px; font-weight: 800; color: #FFFFFF; line-height: 1.2;">Hello, Farmer! 👋</div>
            <div style="font-size: 12px; color: #FFFFFF; margin-top: 1px;">Here's what's happening with your farm today.</div>
        </div>
        """)

    with hc2:
        search_q = st.text_input(
            tr("Search"),
            placeholder=f"🔍  {tr('Search Fields, Mandals, Crops...')}",
            label_visibility="collapsed",
            key="top_search_v2"
        )

    with hc3:
        farm_cols = st.columns([2, 1])
        with farm_cols[0]:
            if st.session_state["app_theme"] == MODERN_THEME and registered_fields:
                chosen_field_id = st.selectbox(
                    tr("Farm"),
                    ALL_FARMS,
                    index=ALL_FARMS.index(field_id),
                    format_func=lambda item_id: (
                        f"{registered_fields_by_id[item_id]['name']} — "
                        f"{registered_fields_by_id[item_id].get('farmer_name') or 'Farmer not specified'}"
                    ),
                    label_visibility="collapsed",
                    key="farm_selector_v2",
                )
                if chosen_field_id != field_id:
                    st.session_state["dashboard_field_id"] = chosen_field_id
                    st.session_state["farm"] = registered_fields_by_id[chosen_field_id]["name"]
                    st.rerun()
            else:
                chosen_farm = st.selectbox(
                    tr("Farm"),
                    ALL_FARMS,
                    index=ALL_FARMS.index(farm_name),
                    label_visibility="collapsed",
                    key="farm_selector_v2"
                )
                if chosen_farm != st.session_state["farm"]:
                    st.session_state["farm"] = chosen_farm
                    st.rerun()
        with farm_cols[1]:
            with st.popover("👤 S", key="user_popover_v2"):
                profile_name = escape_html(str(profile_settings["full_name"]))
                profile_village = escape_html(str(profile_settings["village"]))
                html(f"""
                <div style="font-size: 14px; font-weight: 700; color: #26332C !important; margin-bottom: 6px;">🌾 Farmer Profile</div>
                <div style="font-size: 12.5px; color: #26332C !important; line-height: 1.6;">
                    <b>Name:</b> {profile_name}<br/>
                    <b>Village:</b> {profile_village}<br/>
                    <b>State:</b> Telangana<br/>
                    <b>Holding:</b> 12.5 Acres
                </div>
                """)
                st.button(
                    "Logout",
                    key="logout_btn_v2",
                    use_container_width=True,
                    on_click=logout_to_dashboard,
                )

    if search_q.strip():
        search_results_list = search_records(search_q)
        if search_results_list:
            st.markdown(f"**{tr('Search')}: {search_q.strip()}**")
            st.dataframe(
                pd.DataFrame(search_results_list),
                use_container_width=True,
                hide_index=True,
            )
            matching_farms = [
                row["Name"] for row in search_results_list if row["Name"] in FARMS
            ]
            if matching_farms:
                farm_action_cols = st.columns(min(len(matching_farms), 4))
                for index, matching_farm in enumerate(matching_farms):
                    with farm_action_cols[index % len(farm_action_cols)]:
                        st.button(
                            f"Open {matching_farm}",
                            key=f"search_open_farm_{index}",
                            on_click=select_farm_and_return_to_dashboard,
                            args=(matching_farm,),
                        )
            if any(row["Type"] == tr("Alert") for row in search_results_list):
                st.button(
                    tr("Open Reports"),
                    key="search_open_reports",
                    on_click=navigate_to_page,
                    args=("Reports",),
                )
        else:
            st.info(tr("No matches found."))

    html('<div style="margin: 6px 0 10px 0; height: 1px; background: rgba(255,255,255,0.06);"></div>')

    # ── KPI Row ─────────────────────────────────────────────────────────────────
    kc1, kc2, kc3, kc4 = st.columns(4)

    with kc1:
        html(f"""
        <div class="kpi-card">
            <div class="kpi-icon" style="background: rgba(16,185,129,0.15);">🌿</div>
            <div class="kpi-body">
                <div class="kpi-label">Total Farm Area</div>
                <div class="kpi-value">{F['acres']} acres</div>
                <div class="kpi-sub" style="color: #FFFFFF;">{F['fields']} fields · 1 crop</div>
            </div>
        </div>
        """)
    with kc2:
        html(f"""
        <div class="kpi-card">
            <div class="kpi-icon" style="background: rgba(52,211,153,0.15);">🌾</div>
            <div class="kpi-body">
                <div class="kpi-label">Current Crop</div>
                <div class="kpi-value">{F['crop']}</div>
                <div class="kpi-sub" style="color: #FFFFFF;">Growth Stage: {F['growth']}</div>
            </div>
        </div>
        """)
    with kc3:
        moisture_label = "Moisture Index (NDMI)" if live_satellite_metrics else "Soil Moisture (Avg.)"
        moisture_value = f"{mean_ndmi:.2f}" if live_satellite_metrics else f"{moisture_pct}%"
        moisture_trend = "Live Sentinel-2 index" if live_satellite_metrics else "Demonstration field value"
        moisture_col = (
            "#10b981" if live_satellite_metrics or (moisture_pct is not None and moisture_pct >= 60)
            else "#f59e0b"
        )
        html(f"""
        <div class="kpi-card">
            <div class="kpi-icon" style="background: rgba(56,189,248,0.15);">💧</div>
            <div class="kpi-body">
                <div class="kpi-label">{tr(moisture_label)}</div>
                <div class="kpi-value">{moisture_value}</div>
                <div class="kpi-sub" style="color: {moisture_col};">{moisture_trend}</div>
            </div>
        </div>
        """)
    with kc4:
        health_label = (
            "Not available" if health_pct is None
            else "Good" if health_pct >= 70
            else "Watch" if health_pct >= 50
            else "Critical"
        )
        health_col = (
            "#64748b" if health_pct is None
            else "#10b981" if health_pct >= 70
            else "#fbbf24" if health_pct >= 50
            else "#ef4444"
        )
        health_value = f"{health_pct}%" if health_pct is not None else "—"
        html(f"""
        <div class="kpi-card">
            <div class="kpi-icon" style="background: rgba(16,185,129,0.15);">🍀</div>
            <div class="kpi-body">
                <div class="kpi-label">Crop Health (Avg.)</div>
                <div class="kpi-value">{health_value}</div>
                <div class="kpi-sub" style="color: {health_col};">{health_label}</div>
            </div>
        </div>
        """)

    st.caption(f"Farm metrics source: {analysis_source_label}.")

    st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True)

    # ── Main Content: Left (Map + Chart) | Right (Alerts + Irrigation + Weather + Quick Actions) ──
    main_left, main_right = st.columns([1.55, 1])

    # ─── LEFT COLUMN ───────────────────────────────────────────────────────────
    with main_left:

        # NDVI Map Panel
        html("""
        <div class="panel" style="padding-bottom: 0px;">
            <div class="panel-header">
                <div class="panel-title">🛰️ Field Health — NDVI Map
                    <span style="font-size: 11px; font-weight: 400; color: #64748b; margin-left: 4px;"
                          title="Normalized Difference Vegetation Index">ⓘ</span>
                </div>
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="font-size: 12px; color: #FFFFFF;">📅 Latest (</span>
                    <span style="font-size: 12px; color: #FFFFFF;">""" + datetime.now().strftime("%b %d, %Y") + """)</span>
                </div>
            </div>
        </div>
        """)

        if st.session_state["app_theme"] == MODERN_THEME:
            dashboard_map_coords = coords
            dashboard_grid_cells = None
            dashboard_tile_url = None
            if analysis_values:
                analysis_boundary = latest_satellite_analysis.get("boundary")
                if analysis_boundary:
                    dashboard_map_coords = analysis_boundary
                if not analysis_values.get("is_simulated", True):
                    # For a live analysis, show the real Sentinel-2 tile when available.
                    # Do not create synthetic colored zones over live data.
                    tile_urls = analysis_values.get("tile_urls") or {}
                    dashboard_tile_url = (
                        tile_urls.get("NDVI") or analysis_values.get("tile_url")
                    )

            # Match the Satellite Maps page appearance when no live Sentinel-2
            # layer is available. This grid is explicitly demonstration data.
            if dashboard_map_coords and len(dashboard_map_coords) >= 4 and not live_satellite_metrics:
                grid_mean_ndvi = mean_ndvi
                if grid_mean_ndvi is None or not np.isfinite(grid_mean_ndvi):
                    grid_mean_ndvi = 0.72
                dashboard_grid_cells = generate_simulated_field_grid(
                    dashboard_map_coords,
                    mean_ndvi=float(grid_mean_ndvi),
                    rows=7,
                    cols=9,
                )
        else:
            dashboard_map_coords = coords
            dashboard_grid_cells = generate_simulated_field_grid(
                coords, mean_ndvi=mean_ndvi, rows=8, cols=10
            )
            dashboard_center_lat = centroid_lat
            dashboard_center_lon = centroid_lon
            dashboard_tile_url = None

        if dashboard_map_coords and len(dashboard_map_coords) >= 4:
            dashboard_center_lon = float(
                np.mean([point[0] for point in dashboard_map_coords])
            )
            dashboard_center_lat = float(
                np.mean([point[1] for point in dashboard_map_coords])
            )
            f_map = create_field_map(
                center_lat=dashboard_center_lat,
                center_lon=dashboard_center_lon,
                zoom_start=16,
                polygon_coords=dashboard_map_coords,
                grid_cells=dashboard_grid_cells,
                active_layer="NDVI",
                enable_draw=False,
                gee_tile_url=dashboard_tile_url,
            )
            st_folium(
                f_map,
                height=320,
                use_container_width=True,
                key="ndvi_folium_map",
            )
            if dashboard_grid_cells:
                st.caption(
                    "The colored NDVI grid is demonstration data, not measured Sentinel-2 pixels. "
                    "Run a live Sentinel-2 analysis to display available satellite index layers."
                )
        else:
            st.info(
                "No valid field boundary is saved for this registered field yet. "
                "Add its boundary in the field record before viewing the field map."
            )

        # Legend + field info bar
        html(f"""
        <div style="background: #0a1f1a; border: 1px solid rgba(255,255,255,0.07); border-top: none;
                    border-radius: 0 0 14px 14px; padding: 8px 14px; margin-bottom: 14px;">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
                <div style="font-size: 11.5px; color: #FFFFFF; font-weight: 600;">
                    Field 1 · {F['crop']} · {F['acres']} acres
                </div>
                <div style="display: flex; gap: 10px; flex-wrap: wrap; align-items: center;">
                    <div class="legend-item"><div class="legend-dot" style="background: #10b981;"></div>0.8–1.0 (Healthy)</div>
                    <div class="legend-item"><div class="legend-dot" style="background: #22c55e;"></div>0.6–0.8 (Good)</div>
                    <div class="legend-item"><div class="legend-dot" style="background: #eab308;"></div>0.4–0.6 (Moderate)</div>
                    <div class="legend-item"><div class="legend-dot" style="background: #f97316;"></div>0.2–0.4 (Stressed)</div>
                    <div class="legend-item"><div class="legend-dot" style="background: #ef4444;"></div>0.0–0.2 (Severe)</div>
                </div>
            </div>
        </div>
        """)

        # Bottom row: Chart | Field Summary Table
        chart_col, table_col = st.columns([1.1, 1])

        with chart_col:
            html("""
            <div class="panel" style="padding-bottom: 0px;">
                <div class="panel-header">
                    <div class="panel-title">📈 Crop Health Index</div>
                    <div style="display: flex; gap: 8px;">
                        <span style="font-size: 11px; color: #10b981; font-weight: 700;">● Field 1</span>
                        <span style="font-size: 11px; color: #fbbf24; font-weight: 700;">● Field 2</span>
                    </div>
                </div>
            </div>
            """)

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=trend_dates, y=[int(v * 100) for v in trend_f1],
                mode="lines+markers",
                name="Field 1",
                line=dict(color="#10b981", width=2.5, shape="spline"),
                marker=dict(size=5, color="#10b981")
            ))
            fig.add_trace(go.Scatter(
                x=trend_dates, y=[int(v * 100) for v in trend_f2],
                mode="lines+markers",
                name="Field 2",
                line=dict(color="#fbbf24", width=2.5, shape="spline"),
                marker=dict(size=5, color="#fbbf24")
            ))
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=4, r=4, t=4, b=4),
                height=160,
                xaxis=dict(
                    showgrid=True, gridcolor="rgba(255,255,255,0.05)",
                    tickfont=dict(color="#FFFFFF", size=10), zeroline=False
                ),
                yaxis=dict(
                    range=[0, 110], showgrid=True, gridcolor="rgba(255,255,255,0.05)",
                    tickfont=dict(color="#FFFFFF", size=10), zeroline=False,
                    ticksuffix=""
                ),
                showlegend=False
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key="chart_ndvi_trend")

        with table_col:
            with st.container(key="nav_panel_field_summary"):
                html('<div class="panel-header"><div class="panel-title">📋 Field Summary</div></div>')
                st.button(
                    "View All →",
                    key="nav_link_field_summary",
                    on_click=navigate_to_page,
                    args=("My Farms", "🌾 My Farms"),
                )

            # Build the summary from the selected field's latest verified
            # record. The save handler reruns the app after a successful save,
            # so this database-backed section refreshes automatically.
            field_ndvi = finite_number(F.get("ndvi"))
            field_ndmi = finite_number(F.get("ndmi"))
            field_health = F.get("health_pct")
            if field_health is None and field_ndvi is not None:
                field_health = max(0, min(100, round(field_ndvi * 100)))

            field_moisture = F.get("moisture_pct")
            is_registered_field = bool(
                st.session_state["app_theme"] == MODERN_THEME and field_id
            )
            has_verified_analysis = bool(
                latest_saved_record and latest_saved_record.get("data_source") == "live"
            ) if is_registered_field else (
                field_health is not None and field_moisture is not None
            )
            if is_registered_field:
                moisture_display = f"{field_ndmi:.3f}" if has_verified_analysis and field_ndmi is not None else "Pending"
            else:
                moisture_display = f"{field_moisture}%" if field_moisture is not None else "Pending"

            if has_verified_analysis:
                summary_status = (
                    F.get("health_status")
                    or ("Good" if field_health is not None and field_health >= 70 else "Watch")
                )
                if summary_status == "Healthy":
                    summary_status = "Good"
                elif summary_status == "Moderate":
                    summary_status = "Watch"
            else:
                summary_status = "Analysis pending"

            field_summary_df = pd.DataFrame([{
                "Field": farm_name,
                "Crop": F["crop"],
                "Health": f"{field_health}%" if has_verified_analysis and field_health is not None else "Pending",
                "Moisture": moisture_display,
                "Status": summary_status,
            }])

            # Render as HTML table for styling
            rows_html = ""
            for _, row in field_summary_df.iterrows():
                status = row["Status"]
                status_class = (
                    "status-good" if status in ("Good", "Healthy")
                    else "status-watch" if status in ("Watch", "Moderate")
                    else "status-alert" if status == "Stressed"
                    else "status-watch"
                )
                rows_html += f"""
                <tr style="border-bottom: 1px solid rgba(255,255,255,0.05);">
                    <td style="padding: 9px 8px; font-size: 13px; color: #FFFFFF; font-weight: 600;">{escape_html(str(row['Field']))}</td>
                    <td style="padding: 9px 8px; font-size: 12px; color: #FFFFFF;">{escape_html(str(row['Crop']))}</td>
                    <td style="padding: 9px 8px; font-size: 13px; color: #10b981; font-weight: 700;">{row['Health']}</td>
                    <td style="padding: 9px 8px; font-size: 13px; color: #38bdf8; font-weight: 700;">{row['Moisture']}</td>
                    <td style="padding: 9px 8px;"><span class="{status_class}">{escape_html(str(status))}</span></td>
                </tr>
                """
            moisture_heading = "NDMI" if is_registered_field else "Moisture"
            html(f"""
            <div style="background: #0e2b24; border: 1px solid rgba(255,255,255,0.07); border-radius: 0 0 14px 14px;
                        overflow: hidden; margin-top: -14px;">
                <table style="width: 100%; border-collapse: collapse;">
                    <thead>
                        <tr style="border-bottom: 1px solid rgba(255,255,255,0.08);">
                            <th style="padding: 8px 8px; text-align: left; font-size: 11px; color: #FFFFFF; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">Field</th>
                            <th style="padding: 8px 8px; text-align: left; font-size: 11px; color: #FFFFFF; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">Crop</th>
                            <th style="padding: 8px 8px; text-align: left; font-size: 11px; color: #FFFFFF; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">Health (NDVI)</th>
                            <th style="padding: 8px 8px; text-align: left; font-size: 11px; color: #FFFFFF; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">{moisture_heading}</th>
                            <th style="padding: 8px 8px; text-align: left; font-size: 11px; color: #FFFFFF; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">Status</th>
                        </tr>
                    </thead>
                    <tbody>{rows_html}</tbody>
                </table>
            </div>
            """)

    # ─── RIGHT COLUMN ──────────────────────────────────────────────────────────
    with main_right:

        # Alerts Panel
        with st.container(key="nav_panel_alerts"):
            render_panel_navigation(
                "⚠️ Alerts",
                "View All →",
                "Reports",
                "📑 Reports",
                "nav_link_alerts",
            )
            html("""
            <div class="alert-item" style="background: rgba(239,68,68,0.08); border-left: 3px solid #ef4444;">
                <div class="alert-icon">🔴</div>
                <div class="alert-body">
                    <div class="alert-title">Crop Stress Detected</div>
                    <div class="alert-desc">North-East section of Field 1 shows low NDVI</div>
                    <div class="alert-time">2 hours ago</div>
                </div>
            </div>
            <div class="alert-item" style="background: rgba(234,179,8,0.08); border-left: 3px solid #eab308;">
                <div class="alert-icon">🟡</div>
                <div class="alert-body">
                    <div class="alert-title">Soil Moisture Low</div>
                    <div class="alert-desc">Consider irrigation for Field 2</div>
                    <div class="alert-time">5 hours ago</div>
                </div>
            </div>
            <div class="alert-item" style="background: rgba(56,189,248,0.08); border-left: 3px solid #38bdf8;">
                <div class="alert-icon">🔵</div>
                <div class="alert-body">
                    <div class="alert-title">Weather Update</div>
                    <div class="alert-desc">Rain expected in 3 days (≈ 12 mm)</div>
                    <div class="alert-time">1 day ago</div>
                </div>
            </div>
            """)

        # Irrigation Recommendation Panel
        with st.container(key="nav_panel_irrigation"):
            render_panel_navigation(
                "💧 Irrigation Recommendation",
                "View Details →",
                "Irrigation Guide",
                "💧 Irrigation Guide",
                "nav_link_irrigation",
            )
            html(f"""
            <div style="display: flex; gap: 12px; align-items: flex-start;">
                <div style="flex: 1;">
                    <div style="font-size: 22px; font-weight: 800; color: {irrig_col}; line-height: 1.2; margin-bottom: 4px;">
                        {irrig_title}
                    </div>
                    <div style="font-size: 13.5px; color: #FFFFFF; line-height: 1.5; margin-bottom: 10px;">
                        {irrig_desc}
                    </div>
                    <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                        <div style="background: rgba(0,0,0,0.3); border-radius: 8px; padding: 6px 10px;">
                            <div style="font-size: 10px; color: #FFFFFF; font-weight: 600;">DEPTH</div>
                            <div style="font-size: 13px; font-weight: 700; color: #FFFFFF;">{irrig_mm}</div>
                        </div>
                        <div style="background: rgba(0,0,0,0.3); border-radius: 8px; padding: 6px 10px;">
                            <div style="font-size: 10px; color: #FFFFFF; font-weight: 600;">BEST TIME</div>
                            <div style="font-size: 13px; font-weight: 700; color: #FFFFFF;">{irrig_days}</div>
                        </div>
                        <div style="background: rgba(0,0,0,0.3); border-radius: 8px; padding: 6px 10px;">
                            <div style="font-size: 10px; color: #FFFFFF; font-weight: 600;">WINDOW</div>
                            <div style="font-size: 13px; font-weight: 700; color: #FFFFFF;">6–8 AM</div>
                        </div>
                    </div>
                </div>
                <div style="font-size: 52px; opacity: 0.8; flex-shrink: 0;">🌱</div>
            </div>
            """)

        # Weather Forecast Panel
        wx_mode = st.session_state["wx_mode"]
        wx_days, wx_tip, live_weather_available = weather_display(
            weather_observation, wx_mode
        )

        wx_cols_html = "".join([f"""
        <div class="wx-day">
            <div style="font-size: 10px; color: #FFFFFF; font-weight: 600; margin-bottom: 3px;">{d[0]}</div>
            <div style="font-size: 20px; margin: 2px 0;">{d[1]}</div>
            <div style="font-size: 12px; font-weight: 700; color: {d[4]};">{d[2]}</div>
            <div style="font-size: 10px; color: #FFFFFF;">{d[3]}</div>
        </div>
        """ for d in wx_days])

        with st.container(key="nav_panel_weather"):
            render_panel_navigation(
                "🌤️ Weather Forecast",
                "View More →",
                "Weather",
                "🌤️ Weather",
                "nav_link_weather",
            )
            html(f"""
            <div style="display: flex; gap: 6px; margin-bottom: 10px;">{wx_cols_html}</div>
            <div style="background: rgba(0,0,0,0.25); border-left: 3px solid #10b981; border-radius: 8px; padding: 7px 10px; font-size: 12px; color: #FFFFFF;">
                🌱 <strong>Farmer Tip:</strong> {wx_tip}<br/>
                <span style="font-size: 10px; color: #FFFFFF;">{"Live Open-Meteo forecast" if live_weather_available else "Demo scenario · live weather unavailable"} · Advisory focus: {WEATHER_SCENARIOS.get(wx_mode, WEATHER_SCENARIOS["sunny"])["label"]}</span>
            </div>
            """)

        # Weather mode toggles
        wx1, wx2, wx3 = st.columns(3)
        with wx1:
            if st.button(tr("☀️ Summer"), use_container_width=True, key="btn_wx_sunny_v2"):
                st.session_state["wx_mode"] = "sunny"
                st.rerun()
        with wx2:
            if st.button(tr("🌧️ Monsoon"), use_container_width=True, key="btn_wx_rainy_v2"):
                st.session_state["wx_mode"] = "rainy"
                st.rerun()
        with wx3:
            if st.button(tr("💨 Windy"), use_container_width=True, key="btn_wx_windy_v2"):
                st.session_state["wx_mode"] = "windy"
                st.rerun()

        st.markdown('<div style="height: 6px;"></div>', unsafe_allow_html=True)

        # Quick Actions Panel
        qa1, qa2 = st.columns(2)

        with qa1:
            st.button(
                f"🗺️ {tr('View Satellite Map')}",
                use_container_width=True,
                key="qa_satellite",
                on_click=navigate_to_page,
                args=("Satellite Maps", "🛰️ Satellite Maps")
            )

            st.button(
                f"🌤️ {tr('Check Weather')}",
                use_container_width=True,
                key="qa_weather",
                on_click=navigate_to_page,
                args=("Weather", "🌤️ Weather")
            )

        with qa2:
            st.button(
                f"💧 {tr('Get Irrigation Plan')}",
                use_container_width=True,
                key="qa_irrigation",
                on_click=navigate_to_page,
                args=("Irrigation Guide", "💧 Irrigation Guide")
            )

        # Download report button
        current_field = {
            "id": current_report_record()["field_id"],
            "name": farm_name,
            "crop": crop,
            "area_acres": F["acres"],
            "village": profile_settings["village"],
            "district": "Telangana",
        }
        report_doc = generate_printable_report_html(
            current_report_record(),
            current_field,
            {},
            {},
        )

        st.download_button(
            label="📥 Download Full Report",
            data=report_doc,
            file_name=f"AgroSat_{farm_name.replace(' ','_')}_Report.html",
            mime="text/html",
            use_container_width=True,
            key="dl_report_v2"
        )

    # Disclaimer footer
    dashboard_data_notice = (
        "Live satellite indices shown where available; farm profile and moisture percentage remain demonstration values."
        if live_satellite_metrics
        else "Demonstration values only. No live satellite analysis is currently shown."
    )
    html(f"""
    <div style="margin-top: 16px; padding: 8px 14px; background: rgba(0,0,0,0.2);
                border-radius: 8px; border: 1px solid rgba(255,255,255,0.05);
                display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px;">
        <div style="font-size: 11px; color: #FFFFFF;">
            AgroSat v1.0 · 🟡 {dashboard_data_notice}
        </div>
        <div style="font-size: 11px; color: #10b981; font-weight: 600;">
            🌿 Together for a Greener, Smarter Future
        </div>
    </div>
    """)


# ─── PAGE: MY FARMS ─────────────────────────────────────────────────────────────
elif st.session_state["page"] == "My Farms":
    st.button(
        tr("← Back to Dashboard"),
        key="back_to_dashboard_farms",
        type="primary",
        on_click=navigate_to_page,
        args=("Dashboard",),
    )
    html("""
    <div style="margin-bottom: 18px;">
        <h2 style="color: #FFFFFF; margin: 0; font-size: 22px;">🌾 My Farms</h2>
        <p style="color: #FFFFFF; font-size: 13px; margin-top: 4px;">Select and manage your registered farm parcels.</p>
    </div>
    """)

    if st.session_state["app_theme"] == MODERN_THEME:
        if registered_fields:
            farm_cols_list = st.columns(3)
            for index, registered_field in enumerate(registered_fields):
                with farm_cols_list[index % 3]:
                    field_name = escape_html(str(registered_field.get("name") or "Unnamed field"))
                    farmer_name = escape_html(
                        str(registered_field.get("farmer_name") or "Farmer not specified")
                    )
                    crop_name = escape_html(str(registered_field.get("crop") or "Not recorded"))
                    area_value = finite_number(registered_field.get("area_acres"))
                    area_label = f"{area_value:g} acres" if area_value is not None else "Area not recorded"
                    village = escape_html(str(registered_field.get("village") or "Location not recorded"))
                    mandal = escape_html(str(registered_field.get("mandal") or ""))
                    district = escape_html(str(registered_field.get("district") or ""))
                    location_parts = [part for part in (village, mandal, district) if part]
                    location_label = " · ".join(location_parts)
                    all_field_history = get_field_history(registered_field["id"])
                    verified_history_count = sum(
                        1 for record in all_field_history
                        if record.get("data_source") == "live"
                    )
                    unverified_history_count = len(all_field_history) - verified_history_count
                    html(f"""
                    <div class="panel farm-card" style="min-height: 190px;">
                        <div style="font-size: 22px; margin-bottom: 8px;">🌾</div>
                        <div class="farm-card-title">{field_name}</div>
                        <div class="farm-card-meta" style="font-size: 12px; margin: 5px 0 12px;">
                            {farmer_name}
                        </div>
                        <div class="farm-card-meta" style="font-size: 12px; margin-bottom: 8px;">
                            {area_label} · {crop_name}
                        </div>
                        <div class="farm-card-meta" style="font-size: 11px; margin-bottom: 8px;">
                            {location_label}
                        </div>
                        <div class="farm-card-metric">
                            {verified_history_count} verified analysis record(s)
                        </div>
                        <div class="farm-card-meta" style="font-size: 11px; margin-top: 5px;">
                            {unverified_history_count} unverified/demo record(s) excluded
                        </div>
                    </div>
                    """)
                    st.button(
                        "View on Dashboard",
                        key=f"view_registered_field_{registered_field['id']}",
                        use_container_width=True,
                        on_click=select_registered_field_and_return_to_dashboard,
                        args=(registered_field["id"],),
                    )

                    # Field-specific history: only live, verified analyses are
                    # eligible for the trend and table. Demo records stay excluded.
                    verified_field_history = [
                        record for record in all_field_history
                        if record.get("data_source") == "live"
                    ]
                    with st.expander(
                        f"📈 Crop Health History — {registered_field.get('name', 'Field')}",
                        expanded=False,
                    ):
                        if not verified_field_history:
                            st.info(
                                "No verified crop-health history yet. "
                                "The trend will appear after a live satellite analysis is saved for this field."
                            )
                        else:
                            field_history_df = pd.DataFrame([
                                {
                                    "Analysis Date": format_display_date(record.get("analysis_date")),
                                    "Mean NDVI": finite_number(record.get("mean_ndvi")),
                                    "Mean NDMI": finite_number(record.get("mean_ndmi")),
                                    "Mean NDWI": finite_number(record.get("mean_ndwi")),
                                    "Crop Health": record.get("health_status") or "Not recorded",
                                    "Moisture Status": record.get("moisture_status") or "Not recorded",
                                }
                                for record in verified_field_history
                            ])
                            st.dataframe(
                                field_history_df,
                                use_container_width=True,
                                hide_index=True,
                            )
                            field_trend_df = pd.DataFrame([
                                {
                                    "Analysis Date": pd.to_datetime(
                                        record.get("analysis_date"), errors="coerce"
                                    ),
                                    "Mean NDVI": finite_number(record.get("mean_ndvi")),
                                }
                                for record in verified_field_history
                            ]).dropna(subset=["Analysis Date", "Mean NDVI"])
                            if len(field_trend_df) >= 2:
                                field_trend_df = field_trend_df.sort_values("Analysis Date")
                                st.markdown("**Verified NDVI trend**")
                                st.line_chart(
                                    field_trend_df.set_index("Analysis Date")["Mean NDVI"],
                                    use_container_width=True,
                                )
                            elif len(field_trend_df) == 1:
                                st.caption(
                                    "One verified analysis is available. "
                                    "A trend line will appear after another analysis is saved."
                                )
        else:
            st.info("No registered fields have been added yet.")
    else:
        fc1, fc2, fc3 = st.columns(3)
        farm_cols_list = [fc1, fc2, fc3]

        for i, (fname, fdata) in enumerate(FARMS.items()):
            with farm_cols_list[i % 3]:
                h_col = "#10b981" if fdata["health_pct"] >= 70 else ("#fbbf24" if fdata["health_pct"] >= 50 else "#ef4444")
                html(f"""
                <div class="panel">
                    <div style="font-size: 22px; margin-bottom: 8px;">🌾</div>
                    <div style="font-size: 16px; font-weight: 800; color: #FFFFFF; margin-bottom: 4px;">{fname}</div>
                    <div style="font-size: 12px; color: #FFFFFF; margin-bottom: 12px;">{fdata['acres']} acres · {fdata['crop']}</div>
                    <div style="display: flex; gap: 10px; margin-bottom: 10px;">
                        <div style="flex: 1; background: rgba(0,0,0,0.25); border-radius: 8px; padding: 8px; text-align: center;">
                            <div style="font-size: 10px; color: #FFFFFF; font-weight: 600; margin-bottom: 2px;">HEALTH</div>
                            <div style="font-size: 18px; font-weight: 800; color: {h_col};">{fdata['health_pct']}%</div>
                        </div>
                        <div style="flex: 1; background: rgba(0,0,0,0.25); border-radius: 8px; padding: 8px; text-align: center;">
                            <div style="font-size: 10px; color: #FFFFFF; font-weight: 600; margin-bottom: 2px;">MOISTURE</div>
                            <div style="font-size: 18px; font-weight: 800; color: #38bdf8;">{fdata['moisture_pct']}%</div>
                        </div>
                    </div>
                </div>
                """)
                st.button(
                    f"View {fname}",
                    key=f"view_farm_{i}",
                    use_container_width=True,
                    on_click=select_farm_and_return_to_dashboard,
                    args=(fname,),
                )

    st.markdown("### Registered Farmers")
    if farmer_records:
        farmers_df = pd.DataFrame([
            {
                "Full Name": farmer["full_name"],
                "Village / Town": farmer["village"],
                "Mobile Number": mask_mobile_number(farmer.get("mobile")),
                "Preferred Language": farmer["preferred_language"],
            }
            for farmer in farmer_records
        ])
        st.dataframe(farmers_df, use_container_width=True, hide_index=True)
    else:
        st.info("No farmer profiles have been added yet.")


# ─── PAGE: SATELLITE MAPS ───────────────────────────────────────────────────────
elif st.session_state["page"] == "Satellite Maps":
    st.button(
        tr("← Back to Dashboard"),
        key="back_to_dashboard_satellite",
        type="primary",
        on_click=navigate_to_page,
        args=("Dashboard", "📊 Dashboard")
    )
    html("""
    <div style="margin-bottom: 14px;">
        <h2 style="color: #FFFFFF; margin: 0; font-size: 22px;">🛰️ Satellite Maps</h2>
        <p style="color: #FFFFFF; font-size: 13px; margin-top: 4px;">Copernicus Sentinel-2 vegetation and moisture index layers.</p>
    </div>
    """)

    # Controls
    ctrl_col, map_col = st.columns([1, 2.5])
    with ctrl_col:
        st.markdown(
            '<span style="color: #FFFFFF; font-weight: 700;">'
            "Link Analysis to a Registered Field</span>",
            unsafe_allow_html=True,
        )
        registered_fields = get_all_fields()
        if registered_fields:
            registered_fields_by_id = {
                field["id"]: field
                for field in registered_fields
            }
            st.selectbox(
                "Registered field",
                options=list(registered_fields_by_id),
                index=None,
                format_func=lambda field_id: (
                    f"{registered_fields_by_id[field_id]['name']} — "
                    f"{registered_fields_by_id[field_id].get('farmer_name') or 'Farmer not specified'}"
                ),
                placeholder="Select a registered field",
                key="sat_registered_field_id",
            )
            st.checkbox(
                "I confirm that the selected registered field matches the boundary being analyzed.",
                value=False,
                key="sat_field_boundary_confirmation",
            )
        else:
            st.info("No registered fields are available.")
        st.markdown(
            f'<span style="color: #FFFFFF; font-weight: 700;">📍 {tr("Field Boundary")}</span>',
            unsafe_allow_html=True,
        )
        boundary_options = [
            "🏘️ Telangana Preset",
            "📁 Upload GeoJSON",
            "✏️ Draw on Map",
            "📌 Manual Coordinates",
        ]
        boundary_mode = st.radio(
            tr("Boundary"),
            boundary_options,
            label_visibility="collapsed",
            key="sat_boundary_mode"
        )
        active_coords = coords
        boundary_ready = True
        if boundary_mode == boundary_options[1]:
            active_coords = None
            up = st.file_uploader("Upload .geojson", type=["geojson", "json"], key="sat_uploader")
            if up:
                try:
                    geo = json.load(up)
                    active_coords = normalize_polygon_coords(geo)
                    st.session_state["sat_uploaded_boundary"] = active_coords
                    st.success(f"Loaded boundary with {len(active_coords) - 1} vertices.")
                except (AttributeError, json.JSONDecodeError, KeyError, IndexError, TypeError, ValueError) as exc:
                    st.session_state.pop("sat_uploaded_boundary", None)
                    boundary_ready = False
                    st.error(f"Invalid GeoJSON: {exc}")
            elif st.session_state.get("sat_uploaded_boundary"):
                active_coords = st.session_state["sat_uploaded_boundary"]
            else:
                boundary_ready = False
                st.info("Upload a Polygon or MultiPolygon GeoJSON to analyze its boundary.")
        elif boundary_mode == boundary_options[2]:
            active_coords = st.session_state.get("_sat_drawn_boundary")
            boundary_ready = bool(active_coords)
            st.info("Draw a polygon or rectangle on the map, then analyze the captured boundary.")
        elif boundary_mode == boundary_options[3]:
            active_coords = None
            saved_manual_boundary = st.session_state.get("sat_manual_boundary")
            if "sat_manual_boundary_input" not in st.session_state and saved_manual_boundary:
                st.session_state["sat_manual_boundary_input"] = "\n".join(
                    f"{latitude}, {longitude}"
                    for longitude, latitude in saved_manual_boundary[:-1]
                )
            manual_coordinate_text = st.text_area(
                tr("Latitude, Longitude pairs"),
                placeholder=(
                    "Enter one pair per line, in latitude, longitude order:\n"
                    "17.3850, 78.4867\n"
                    "17.3860, 78.4867\n"
                    "17.3860, 78.4877"
                ),
                help=tr("Enter at least three coordinate pairs. The polygon will be closed automatically."),
                key="sat_manual_boundary_input",
                height=120,
            )
            if manual_coordinate_text.strip():
                try:
                    manual_vertices = []
                    for line_number, line in enumerate(manual_coordinate_text.splitlines(), start=1):
                        if not line.strip():
                            continue
                        values = [value.strip() for value in line.split(",")]
                        if len(values) != 2 or not all(values):
                            raise ValueError(
                                f"Line {line_number}: enter latitude and longitude separated by a comma."
                            )
                        try:
                            latitude, longitude = (float(value) for value in values)
                        except ValueError as exc:
                            raise ValueError(
                                f"Line {line_number}: latitude and longitude must be numbers."
                            ) from exc
                        if not np.isfinite(latitude) or not np.isfinite(longitude):
                            raise ValueError(
                                f"Line {line_number}: latitude and longitude must be finite numbers."
                            )
                        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
                            raise ValueError(
                                f"Line {line_number}: latitude must be between -90 and 90 "
                                "and longitude between -180 and 180."
                            )
                        manual_vertices.append([longitude, latitude])

                    if len(manual_vertices) < 3:
                        raise ValueError("Enter at least three coordinate pairs to create a polygon.")
                    if len({tuple(point) for point in manual_vertices}) < 3:
                        raise ValueError("Enter at least three distinct coordinate pairs.")

                    active_coords = normalize_polygon_coords({
                        "type": "Polygon",
                        "coordinates": [manual_vertices],
                    })
                    st.session_state["sat_manual_boundary"] = active_coords
                    st.success(f"Manual boundary ready with {len(active_coords) - 1} vertices.")
                except ValueError as exc:
                    st.session_state.pop("sat_manual_boundary", None)
                    boundary_ready = False
                    st.error(f"Invalid coordinates: {exc}")
            else:
                st.session_state.pop("sat_manual_boundary", None)
                boundary_ready = False
                st.info("Enter at least three coordinate pairs, one per line, in latitude, longitude order.")

        st.markdown(
            f'<span style="color: #FFFFFF; font-weight: 700;">🌾 {tr("Crop Type")}</span>',
            unsafe_allow_html=True,
        )
        crop_options = ["Maize", "Paddy", "Cotton", "Chilli", "Groundnut"]
        if "sat_crop" not in st.session_state:
            st.session_state["sat_crop"] = crop if crop in crop_options else crop_options[0]
        chosen_crop = st.selectbox(tr("Crop"), crop_options, key="sat_crop")

        st.markdown(
            f'<span style="color: #FFFFFF; font-weight: 700;">📅 {tr("Date Range")}</span>',
            unsafe_allow_html=True,
        )
        dc1, dc2 = st.columns(2)
        with dc1:
            start_dt = st.date_input(tr("Start"), value=datetime.now() - timedelta(days=30), key="sat_start_date")
        with dc2:
            end_dt = st.date_input(tr("End"), value=datetime.now(), key="sat_end_date")

        cloud_cover = st.slider(f"☁️ {tr('Max Cloud Cover (%)')}", 5, 40, 20, 5, key="sat_cloud_slider")

        layer_type = st.selectbox(f"🗺️ {tr('Index Layer')}", ["NDVI", "NDMI", "NDWI"], key="sat_layer_type")

        if st.button(
            f"🚀 {tr('Analyze with Sentinel-2')}",
            use_container_width=True,
            key="sat_analyze_btn",
            on_click=start_satellite_analysis_run,
        ):
            if not boundary_ready:
                st.error("Choose or provide a valid field boundary before analysis.")
            elif end_dt < start_dt:
                st.error("End date must be on or after the start date.")
            else:
                result = st.session_state["gee_service"].process_field_imagery(
                    active_coords,
                    start_dt.isoformat(),
                    end_dt.isoformat(),
                    max_cloud_percent=cloud_cover,
                    crop_name=chosen_crop,
                )
                selected_field_id = st.session_state.get("sat_registered_field_id")
                field_boundary_confirmed = st.session_state.get(
                    "sat_field_boundary_confirmation", False
                )
                st.session_state["latest_satellite_analysis"] = {
                    "farm_name": farm_name,
                    "field_id": (
                        selected_field_id if selected_field_id and field_boundary_confirmed
                        else None
                    ),
                    "boundary": active_coords,
                    "crop": chosen_crop,
                    "start_date": start_dt.isoformat(),
                    "end_date": end_dt.isoformat(),
                    "max_cloud_percent": cloud_cover,
                    "data": result,
                }
                analysis_run_id = st.session_state.get("_satellite_analysis_run_id")
                if analysis_run_id is None:
                    analysis_run_id = uuid.uuid4().hex
                    st.session_state["_satellite_analysis_run_id"] = analysis_run_id

                save_notice = None
                if not selected_field_id:
                    save_notice = (
                        "warning",
                        "Analysis completed but was not saved. Select a registered field "
                        "to link it to history.",
                    )
                elif not st.session_state.get(
                    "sat_field_boundary_confirmation", False
                ):
                    save_notice = (
                        "warning",
                        "Analysis completed but was not saved. Confirm that the selected "
                        "registered field matches the boundary being analyzed.",
                    )
                elif result.get("is_simulated") is not False:
                    save_notice = (
                        "warning",
                        "Simulated analysis results are not saved as live satellite history.",
                    )
                elif analysis_run_id == st.session_state.get(
                    "_saved_satellite_analysis_run_id"
                ):
                    save_notice = (
                        "info",
                        "This analysis was already saved; duplicate history was skipped.",
                    )
                else:
                    mean_ndvi_result = result["mean_ndvi"]
                    mean_ndmi_result = result["mean_ndmi"]
                    irrigation_recommendation, advisory_text, *_ = irrigation_advisory(
                        mean_ndvi_result,
                        mean_ndmi_result,
                        {},
                    )
                    history_record = {
                        "field_id": selected_field_id,
                        "analysis_date": datetime.now().strftime("%Y-%m-%d"),
                        "satellite_image_date": result["image_date"],
                        "satellite_scene_id": result["scene_id"],
                        "cloud_cover": result["cloud_cover"],
                        "mean_ndvi": mean_ndvi_result,
                        "min_ndvi": result["min_ndvi"],
                        "max_ndvi": result["max_ndvi"],
                        "mean_ndmi": mean_ndmi_result,
                        "mean_ndwi": result["mean_ndwi"],
                        "health_status": (
                            "Healthy"
                            if mean_ndvi_result >= 0.55
                            else "Moderate" if mean_ndvi_result >= 0.35 else "Stressed"
                        ),
                        "moisture_status": (
                            "Good Moisture"
                            if mean_ndmi_result >= 0.30
                            else "Moderate Moisture"
                            if mean_ndmi_result >= 0.10
                            else "Possible Water Stress"
                        ),
                        "irrigation_recommendation": irrigation_recommendation,
                        "advisory_text": advisory_text,
                        "weather_condition": None,
                        "data_source": "live",
                    }
                    try:
                        save_analysis_record(history_record)
                    except sqlite3.Error as exc:
                        save_notice = (
                            "error",
                            f"Analysis completed, but history could not be saved: {exc}",
                        )
                    else:
                        st.session_state["_saved_satellite_analysis_run_id"] = (
                            analysis_run_id
                        )
                        save_notice = (
                            "success",
                            "Live satellite analysis saved to history.",
                        )
                if save_notice:
                    st.session_state["_satellite_save_notice"] = save_notice
                st.session_state["_satellite_notice"] = (
                    "simulated" if result.get("is_simulated") else "live"
                )
                st.rerun()

        html('</div>')

        satellite_notice = st.session_state.pop("_satellite_notice", None)
        if satellite_notice == "live":
            st.success("Live Sentinel-2 analysis completed.")
        elif satellite_notice == "simulated":
            st.warning(
                "Analysis completed with simulated data. Live Sentinel-2 results require "
                "authenticated Google Earth Engine access."
            )
        save_notice = st.session_state.pop("_satellite_save_notice", None)
        if save_notice:
            notice_type, notice_message = save_notice
            if notice_type == "success":
                st.success(notice_message)
            elif notice_type == "error":
                st.error(notice_message)
            elif notice_type == "warning":
                st.warning(notice_message)
            else:
                st.info(notice_message)

    with map_col:
        map_coords = active_coords if active_coords else coords
        drawn_boundaries = st.session_state.get("_sat_drawn_boundaries")
        if not drawn_boundaries and active_coords and boundary_mode == boundary_options[2]:
            drawn_boundaries = [active_coords]
        current_satellite_analysis = st.session_state.get("latest_satellite_analysis")
        analysis_matches_controls = bool(
            current_satellite_analysis
            and current_satellite_analysis.get("farm_name") == farm_name
            and current_satellite_analysis.get("boundary") == active_coords
            and current_satellite_analysis.get("crop") == chosen_crop
            and current_satellite_analysis.get("start_date") == start_dt.isoformat()
            and current_satellite_analysis.get("end_date") == end_dt.isoformat()
            and current_satellite_analysis.get("max_cloud_percent") == cloud_cover
        )
        current_analysis_data = (
            current_satellite_analysis["data"] if analysis_matches_controls else None
        )
        selected_tile_url = None
        if current_analysis_data and not current_analysis_data.get("is_simulated"):
            selected_tile_url = current_analysis_data.get("tile_urls", {}).get(layer_type)

        map_ndvi = (
            current_analysis_data.get("mean_ndvi", mean_ndvi)
            if current_analysis_data else mean_ndvi
        )
        map_ndmi = (
            current_analysis_data.get("mean_ndmi", mean_ndmi)
            if current_analysis_data else mean_ndmi
        )
        map_ndwi = (
            current_analysis_data.get("mean_ndwi", -0.22)
            if current_analysis_data else -0.22
        )
        map_grid = None if selected_tile_url else generate_simulated_field_grid(
            map_coords,
            mean_ndvi=map_ndvi,
            mean_ndmi=map_ndmi,
            mean_ndwi=map_ndwi,
            rows=9,
            cols=11,
        )
        map_center_lon = float(np.mean([point[0] for point in map_coords]))
        map_center_lat = float(np.mean([point[1] for point in map_coords]))
        html(f'<div class="panel"><div class="panel-title" style="margin-bottom: 10px;">🗺️ {layer_type} Index Map</div></div>')

        sat_map = create_field_map(
            center_lat=map_center_lat,
            center_lon=map_center_lon,
            zoom_start=16,
            polygon_coords=map_coords,
            grid_cells=map_grid,
            active_layer=layer_type,
            enable_draw=(boundary_mode == boundary_options[2]),
            drawn_boundaries=drawn_boundaries if boundary_mode == boundary_options[2] else None,
            gee_tile_url=selected_tile_url,
        )
        map_state = st_folium(sat_map, height=400, use_container_width=True, key="satellite_map_main")
        if boundary_mode == boundary_options[2]:
            drawing_state = map_state.get("all_drawings")
            if drawing_state is not None:
                updated_boundaries = drawn_polygon_boundaries(map_state)
                previous_boundaries = st.session_state.get("_sat_drawn_boundaries")
                if previous_boundaries is None:
                    previous_boundary = st.session_state.get("_sat_drawn_boundary")
                    previous_boundaries = [previous_boundary] if previous_boundary else []

                if updated_boundaries != previous_boundaries:
                    if updated_boundaries:
                        st.session_state["_sat_drawn_boundaries"] = updated_boundaries
                        st.session_state["_sat_drawn_boundary"] = updated_boundaries[-1]
                    else:
                        st.session_state.pop("_sat_drawn_boundaries", None)
                        st.session_state.pop("_sat_drawn_boundary", None)
                    st.rerun()

        if current_analysis_data:
            analysis_source = current_analysis_data.get("source", "Satellite analysis")
            source_notice = (
                f"{analysis_source} · image date {current_analysis_data.get('image_date', 'not available')} · "
                f"cloud cover {current_analysis_data.get('cloud_cover', 'not available')}%"
            )
            st.caption(source_notice)
            if current_analysis_data.get("is_simulated"):
                st.warning(
                    f"Simulated values only: {current_analysis_data.get('demo_notice', 'Earth Engine is not connected.')}"
                )
            else:
                st.success(
                    f"Live result · NDVI {current_analysis_data['mean_ndvi']:.3f} · "
                    f"NDMI {current_analysis_data['mean_ndmi']:.3f} · "
                    f"NDWI {current_analysis_data['mean_ndwi']:.3f}"
                )
        else:
            st.info("The colored index grid is demonstration data. Run an analysis to refresh it.")

        legend_labels = {
            "NDVI": [("0.8–1.0", "Healthy", "#10b981"), ("0.6–0.8", "Good", "#22c55e"), ("0.4–0.6", "Moderate", "#eab308"), ("0.2–0.4", "Stressed", "#f97316"), ("<0.2", "Severe", "#ef4444")],
            "NDMI": [("≥0.30", "Good moisture", "#06b6d4"), ("0.10–0.30", "Moderate", "#eab308"), ("0.00–0.10", "Possible stress", "#f97316"), ("<0.00", "High stress", "#ef4444")],
            "NDWI": [("≥0.05", "Waterlogging", "#ef4444"), ("−0.10–0.05", "Saturated", "#06b6d4"), ("<−0.10", "Well drained", "#10b981")],
        }
        legend_html = "".join(
            f'<div class="legend-item"><div class="legend-dot" style="background: {color};"></div>{value} {status}</div>'
            for value, status, color in legend_labels[layer_type]
        )
        html(f"""
        <div class="panel" style="margin-top: 0; border-top: none; border-radius: 0 0 14px 14px;">
            <div style="display: flex; gap: 12px; flex-wrap: wrap; justify-content: center;">
                {legend_html}
            </div>
        </div>
        """)


# ─── PAGE: WEATHER ──────────────────────────────────────────────────────────────
elif st.session_state["page"] == "Weather":
    st.button(
        tr("← Back to Dashboard"),
        key="back_to_dashboard_weather",
        type="primary",
        on_click=navigate_to_page,
        args=("Dashboard", "📊 Dashboard")
    )
    html("""
    <div style="margin-bottom: 18px;">
        <h2 style="color: #FFFFFF; margin: 0; font-size: 22px;">🌤️ Weather & Agro-Climate</h2>
        <p style="color: #FFFFFF; font-size: 13px; margin-top: 4px;">5-day forecast and crop-specific micro-climate advisories.</p>
    </div>
    """)
    wx1c, wx2c, wx3c = st.columns(3)
    with wx1c:
        if st.button(tr("☀️ Summer Forecast"), use_container_width=True, key="wx_page_sunny"):
            st.session_state["wx_mode"] = "sunny"; st.rerun()
    with wx2c:
        if st.button(tr("🌧️ Monsoon Forecast"), use_container_width=True, key="wx_page_rainy"):
            st.session_state["wx_mode"] = "rainy"; st.rerun()
    with wx3c:
        if st.button(tr("💨 Windy Forecast"), use_container_width=True, key="wx_page_windy"):
            st.session_state["wx_mode"] = "windy"; st.rerun()

    wx_days, wx_advisory, wx_is_live = weather_display(
        weather_observation, st.session_state["wx_mode"]
    )
    wx_cards = "".join(
        f'<div class="wx-day" style="padding: 14px 8px;"><div style="font-size: 12px; color: #FFFFFF; font-weight: 600;">{day[0]}</div><div style="font-size: 30px; margin: 8px 0;">{day[1]}</div><div style="font-size: 18px; font-weight: 800; color: {day[4]};">{day[2]}</div><div style="font-size: 11px; color: #FFFFFF;">{day[3]} low</div></div>'
        for day in wx_days
    )
    mode_label = WEATHER_SCENARIOS.get(
        st.session_state["wx_mode"], WEATHER_SCENARIOS["sunny"]
    )["label"]
    forecast_heading = (
        "5-Day Live Forecast"
        if wx_is_live
        else f"5-Day Demo Forecast — {mode_label}"
    )
    html(f"""
    <div class="panel" style="margin-top: 12px;">
        <div class="panel-header">
            <div class="panel-title">{forecast_heading}</div>
            <span class="badge-green">{'LIVE' if wx_is_live else 'DEMO'}</span>
        </div>
        <div style="font-size: 11px; color: #FFFFFF; margin: -4px 0 12px;">{"Live Open-Meteo forecast" if wx_is_live else "Demo scenario · live weather unavailable"} · {weather_observation['location']} · Advisory focus: {mode_label}</div>
        <div style="display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; margin-bottom: 14px;">
            {wx_cards}
        </div>
        <div style="background: rgba(16,185,129,0.08); border-left: 3px solid #10b981; border-radius: 8px; padding: 10px 14px; font-size: 13px; color: #FFFFFF;">
            🌱 <strong>Farmer Advisory:</strong> {wx_advisory}
        </div>
        <div style="font-size: 11px; color: #FFFFFF; margin-top: 10px;">
            Current: {weather_observation['temp']}°C · Humidity: {weather_observation['humidity']}% · Wind: {weather_observation['wind_speed']} km/h · Rain: {weather_observation['precipitation']} mm
        </div>
    </div>
    """)
    forecast_chart_rows = []
    if wx_is_live:
        daily_forecast = weather_observation.get("daily_forecast", [])
        if isinstance(daily_forecast, list):
            for day in daily_forecast[:7]:
                if not isinstance(day, dict):
                    continue
                try:
                    forecast_date = datetime.strptime(day["date"], "%Y-%m-%d")
                    maximum = float(day["temperature_max"])
                    minimum = float(day["temperature_min"])
                    precipitation = float(day["precipitation"])
                except (KeyError, TypeError, ValueError):
                    continue
                if not np.isfinite([maximum, minimum, precipitation]).all():
                    continue
                forecast_chart_rows.append(
                    (forecast_date, maximum, minimum, precipitation)
                )

    if wx_is_live and forecast_chart_rows:
        chart_dates, maximums, minimums, _ = zip(*forecast_chart_rows)
        st.markdown(
            f'<div style="color: #FFFFFF; font-size: 0.75rem; margin-bottom: 0.5rem;">'
            f'LIVE forecast data · Open-Meteo · {len(forecast_chart_rows)} '
            f'complete day(s) shown (up to 7).</div>',
            unsafe_allow_html=True,
        )
        temperature_chart = go.Figure()
        temperature_chart.add_trace(go.Scatter(
            x=chart_dates,
            y=maximums,
            mode="lines+markers",
            name="Maximum temperature",
            line={"color": "#fbbf24", "width": 2},
        ))
        temperature_chart.add_trace(go.Scatter(
            x=chart_dates,
            y=minimums,
            mode="lines+markers",
            name="Minimum temperature",
            line={"color": "#38bdf8", "width": 2},
        ))
        temperature_chart.update_layout(
            title="Temperature Forecast (up to 7 days)",
            title_font={"color": "#FFFFFF"},
            xaxis_title="Date",
            yaxis_title="Temperature (°C)",
            legend_title="Temperature",
            legend={"font": {"color": "#FFFFFF"}, "title": {"font": {"color": "#FFFFFF"}}},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font={"color": "#FFFFFF"},
            xaxis={
                "gridcolor": "rgba(255,255,255,0.12)",
                "title_font": {"color": "#FFFFFF"},
                "tickfont": {"color": "#FFFFFF"},
            },
            yaxis={
                "gridcolor": "rgba(255,255,255,0.12)",
                "title_font": {"color": "#FFFFFF"},
                "tickfont": {"color": "#FFFFFF"},
            },
            margin={"l": 20, "r": 20, "t": 55, "b": 20},
            height=360,
        )

        st.plotly_chart(
            temperature_chart,
            use_container_width=True,
            config={"displayModeBar": False},
            key="weather_temperature_forecast_chart",
        )
    elif wx_is_live:
        st.info("LIVE forecast received, but no complete daily entries are available to chart.")
    else:
        st.caption(
            "DEMO/FALLBACK data · Forecast charts are omitted because live daily forecast data is unavailable."
        )

    if not wx_is_live:
        st.caption(
            f"Weather service unavailable: {weather_observation.get('error') or 'no live forecast returned'}."
        )


# ─── PAGE: IRRIGATION GUIDE ─────────────────────────────────────────────────────
elif st.session_state["page"] == "Irrigation Guide":
    st.button(
        tr("← Back to Dashboard"),
        key="back_to_dashboard_irrigation",
        type="primary",
        on_click=navigate_to_page,
        args=("Dashboard", "📊 Dashboard")
    )
    html("""
    <div style="margin-bottom: 18px;">
        <h2 style="color: #FFFFFF; margin: 0; font-size: 22px;">💧 Irrigation Guide</h2>
        <p style="color: #FFFFFF; font-size: 13px; margin-top: 4px;">Satellite-derived irrigation advisories for your crops.</p>
    </div>
    """)

    ig1, ig2 = st.columns([1, 1])
    with ig1:
        html(f"""
        <div class="panel">
            <div class="panel-header">
                <div class="panel-title">💧 Current Recommendation</div>
                <span class="badge-green">Field 1 · {F['crop']}</span>
            </div>
            <div style="font-size: 28px; font-weight: 800; color: {irrig_col}; margin-bottom: 8px;">{irrig_title}</div>
            <div style="font-size: 14px; color: #FFFFFF; line-height: 1.6; margin-bottom: 14px;">{irrig_desc}</div>
            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;">
                <div style="background: rgba(0,0,0,0.3); border-radius: 10px; padding: 10px; text-align: center;">
                    <div style="font-size: 10px; color: #FFFFFF; font-weight: 600; margin-bottom: 4px;">WATER DEPTH</div>
                    <div style="font-size: 16px; font-weight: 800; color: #38bdf8;">{irrig_mm}</div>
                </div>
                <div style="background: rgba(0,0,0,0.3); border-radius: 10px; padding: 10px; text-align: center;">
                    <div style="font-size: 10px; color: #FFFFFF; font-weight: 600; margin-bottom: 4px;">VOLUME/ACRE</div>
                    <div style="font-size: 16px; font-weight: 800; color: #10b981;">{irrigation_volume_per_acre(irrig_mm)}</div>
                </div>
                <div style="background: rgba(0,0,0,0.3); border-radius: 10px; padding: 10px; text-align: center;">
                    <div style="font-size: 10px; color: #FFFFFF; font-weight: 600; margin-bottom: 4px;">BEST WINDOW</div>
                    <div style="font-size: 16px; font-weight: 800; color: #fbbf24;">6–8 AM</div>
                </div>
            </div>
        </div>
        """)
        st.caption(
            f"Recommendation inputs: {analysis_source_label}; "
            f"{'live weather' if weather_observation.get('is_live') else 'weather fallback/demo values'}."
        )
        crop_guidance = get_crop_irrigation_guidance(crop)
        critical_stages = ", ".join(
            escape_html(str(stage)) for stage in crop_guidance["critical_stages"]
        )
        water_sensitivity = escape_html(str(crop_guidance["water_sensitivity"]))
        optimum_ndvi = escape_html(str(crop_guidance["optimum_ndvi"]))
        growth_stage_key = f"irrigation_growth_stage_{farm_name}_{crop}"
        growth_stage_id = (farm_name, crop)
        growth_stage_selections = st.session_state.setdefault(
            "irrigation_growth_stage_selections", {}
        )
        growth_stage_options = [
            tr("Select current growth stage"),
            *crop_guidance["critical_stages"],
        ]
        placeholder = growth_stage_options[0]
        saved_growth_stage = growth_stage_selections.get(growth_stage_id)
        if saved_growth_stage in crop_guidance["critical_stages"]:
            st.session_state[growth_stage_key] = saved_growth_stage
        elif saved_growth_stage is not None:
            growth_stage_selections.pop(growth_stage_id, None)
            st.session_state[growth_stage_key] = placeholder
        elif growth_stage_key in st.session_state:
            current_growth_stage = st.session_state[growth_stage_key]
            if current_growth_stage in crop_guidance["critical_stages"]:
                growth_stage_selections[growth_stage_id] = current_growth_stage
            elif current_growth_stage not in growth_stage_options:
                st.session_state[growth_stage_key] = placeholder

        def save_growth_stage_selection(selection_id, widget_key, available_stages):
            selected_stage = st.session_state[widget_key]
            selections = st.session_state["irrigation_growth_stage_selections"]
            if selected_stage in available_stages:
                selections[selection_id] = selected_stage
            else:
                selections.pop(selection_id, None)

        with st.container(key="irrigation_crop_guidance_panel"):
            html("""
            <div class="panel-header">
                <div class="panel-title">🌱 Crop-Specific Guidance</div>
            </div>
            """)
            selected_growth_stage = st.selectbox(
                tr("Select current growth stage"),
                growth_stage_options,
                index=0,
                key=growth_stage_key,
                on_change=save_growth_stage_selection,
                args=(
                    growth_stage_id,
                    growth_stage_key,
                    tuple(crop_guidance["critical_stages"]),
                ),
            )
            stage_specific_note = crop_guidance.get(
                "stage_specific_notes", {}
            ).get(selected_growth_stage)
            stage_guidance_text = (
                escape_html(str(stage_specific_note))
                if stage_specific_note
                else "Stage-specific guidance is not yet available for this stage."
            )
            displayed_growth_stage = (
                tr("Not selected")
                if selected_growth_stage == placeholder
                else escape_html(str(selected_growth_stage))
            )
            html(f"""
            <div style="color: #FFFFFF; font-size: 13px; line-height: 1.7;">
                <div><strong>Crop:</strong> {escape_html(str(crop))}</div>
                <div><strong>Current Growth Stage:</strong> {displayed_growth_stage}</div>
                <div><strong>Critical growth stages:</strong> {critical_stages}</div>
                <div><strong>Water sensitivity:</strong> {water_sensitivity}</div>
                <div><strong>Optimum NDVI range (indicative guidance, not an irrigation threshold):</strong> {optimum_ndvi}</div>
                <div><strong>Stage-Specific Guidance</strong></div>
                <div>{stage_guidance_text}</div>
            </div>
            """)

    with ig2:
        html("""
        <div class="panel">
            <div class="panel-header">
                <div class="panel-title">📋 How It Works — 6 Steps</div>
            </div>
        </div>
        """)
        steps = [
            ("1", "🛰️", "Satellite Overpass", "Copernicus Sentinel-2 passes every 5 days"),
            ("2", "☁️", "Cloud Masking", "Scene Classification Layer (SCL) removes clouds"),
            ("3", "📐", "Index Calculation", "NDVI = (NIR-Red)/(NIR+Red) · NDMI = (NIR-SWIR)/(NIR+SWIR)"),
            ("4", "🗺️", "Zonal Classification", "5-tier health zones from Healthy to Severe"),
            ("5", "⛅", "Weather Fusion", "Temperature, humidity, and rainfall forecast integrated"),
            ("6", "📢", "Farm Advisory", "Simple farmer-friendly advice in English & Telugu"),
        ]
        for num, icon, title, desc in steps:
            html(f"""
            <div style="display: flex; gap: 10px; align-items: flex-start; margin-bottom: 10px; padding: 10px 12px;
                        background: rgba(0,0,0,0.2); border-radius: 10px; border-left: 3px solid #10b981;">
                <span style="font-size: 18px; flex-shrink: 0;">{icon}</span>
                <div>
                    <div style="font-size: 13px; font-weight: 700; color: #FFFFFF;">{title}</div>
                    <div style="font-size: 12px; color: #FFFFFF; margin-top: 2px;">{desc}</div>
                </div>
            </div>
            """)

    irrigation_outlook_days = []
    if weather_observation.get("is_live"):
        daily_forecast = weather_observation.get("daily_forecast", [])
        if isinstance(daily_forecast, list):
            for day in daily_forecast:
                if not isinstance(day, dict):
                    continue
                try:
                    date_label = datetime.strptime(
                        day["date"], "%Y-%m-%d"
                    ).strftime("%a, %b %d")
                    precipitation = float(day["precipitation"])
                except (KeyError, TypeError, ValueError):
                    continue
                if not np.isfinite(precipitation) or precipitation < 0:
                    continue
                irrigation_outlook_days.append((date_label, precipitation))
                if len(irrigation_outlook_days) == 7:
                    break

    outlook_is_live = bool(weather_observation.get("is_live"))
    if not outlook_is_live:
        outlook_status = "DEMO/FALLBACK · live forecast unavailable"
        outlook_content = (
            '<div style="color: #FFFFFF;">No live rainfall forecast is available. '
            "Simulated rainfall is not shown.</div>"
        )
        outlook_total = "Total expected rainfall: unavailable"
    elif irrigation_outlook_days:
        outlook_status = "LIVE · Open-Meteo"
        outlook_content = (
            '<div style="display: grid; grid-template-columns: repeat(auto-fit, '
            'minmax(130px, 1fr)); gap: 8px;">'
            + "".join(
                f'<div style="background: rgba(0,0,0,0.25); border-radius: 10px; '
                f'padding: 10px; color: #FFFFFF;">'
                f'<div style="font-size: 12px;">{date_label}</div>'
                f'<div style="font-size: 16px; font-weight: 700; margin-top: 4px;">'
                f'{precipitation:.1f} mm</div></div>'
                for date_label, precipitation in irrigation_outlook_days
            )
            + "</div>"
        )
        total_rainfall = sum(
            precipitation for _, precipitation in irrigation_outlook_days
        )
        outlook_total = (
            f"Total expected rainfall across {len(irrigation_outlook_days)} "
            f"valid forecast day(s): {total_rainfall:.1f} mm"
        )
    else:
        outlook_status = "LIVE · Open-Meteo"
        outlook_content = (
            '<div style="color: #FFFFFF;">No complete daily rainfall entries '
            "are available to display.</div>"
        )
        outlook_total = "Total expected rainfall: unavailable"

    html(f"""
    <div class="panel" style="margin-top: 16px;">
        <div class="panel-header">
            <div class="panel-title">🌧️ 7-Day Irrigation Outlook</div>
            <span style="color: #FFFFFF; font-size: 11px;">{outlook_status}</span>
        </div>
        {outlook_content}
        <div style="color: #FFFFFF; font-size: 13px; font-weight: 700; margin-top: 12px;">
            {outlook_total}
        </div>
        <div style="color: #FFFFFF; font-size: 12px; margin-top: 8px;">
            Rainfall forecasts can help farmers reassess irrigation timing, but they are
            not exact crop water-demand predictions.
        </div>
    </div>
    """)


# ─── PAGE: REPORTS ──────────────────────────────────────────────────────────────
elif st.session_state["page"] == "Reports":
    st.button(
        tr("← Back to Dashboard"),
        key="back_to_dashboard_reports",
        type="primary",
        on_click=navigate_to_page,
        args=("Dashboard",),
    )
    html("""
    <div style="margin-bottom: 18px;">
        <h2 style="color: #FFFFFF; margin: 0; font-size: 22px;">📑 Reports</h2>
        <p style="color: #FFFFFF; font-size: 13px; margin-top: 4px;">Download field analysis dossiers and NDVI summaries.</p>
    </div>
    """)

    r1, r2 = st.columns([2, 1])
    with r1:
        # NDVI trend chart (full)
        html('<div class="panel"><div class="panel-title" style="margin-bottom: 12px;">📈 NDVI Time-Series — Demo Series</div></div>')
        st.caption(trend_source_label)
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=trend_dates, y=[int(v * 100) for v in trend_f1],
            name="Demo series 1", mode="lines+markers",
            line=dict(color="#10b981", width=2.5, shape="spline"),
            marker=dict(size=6, color="#10b981")
        ))
        fig2.add_trace(go.Scatter(
            x=trend_dates, y=[int(v * 100) for v in trend_f2],
            name="Demo series 2", mode="lines+markers",
            line=dict(color="#fbbf24", width=2.5, shape="spline"),
            marker=dict(size=6, color="#fbbf24")
        ))
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=8, r=8, t=8, b=8), height=240,
            xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", tickfont=dict(color="#FFFFFF", size=11)),
            yaxis=dict(range=[0, 110], showgrid=True, gridcolor="rgba(255,255,255,0.05)", tickfont=dict(color="#FFFFFF", size=11)),
            legend=dict(font=dict(color="#FFFFFF"), bgcolor="rgba(0,0,0,0)"),
            showlegend=True
        )
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False}, key="reports_ndvi_chart")

    with r2:
        html("""
        <div class="panel">
            <div class="panel-title" style="margin-bottom: 12px;">📊 Demonstration Zone Distribution</div>
        </div>
        """)
        zone_fig = go.Figure(go.Bar(
            x=["Healthy", "Good", "Moderate", "Stressed", "Severe"],
            y=[42, 28, 18, 9, 3],
            marker_color=["#10b981", "#22c55e", "#eab308", "#f97316", "#ef4444"],
            text=["42%", "28%", "18%", "9%", "3%"],
            textposition="outside",
            textfont=dict(color="#FFFFFF", size=10)
        ))
        zone_fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=4, r=4, t=4, b=4), height=180,
            xaxis=dict(tickfont=dict(color="#FFFFFF", size=9)),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", tickfont=dict(color="#FFFFFF", size=9)),
            showlegend=False
        )
        st.plotly_chart(zone_fig, use_container_width=True, config={"displayModeBar": False}, key="reports_zone_bar")

    # Download buttons
    html('<div style="height: 8px;"></div>')
    dl1, dl2, dl3 = st.columns(3)
    with dl1:
        current_field_rep = {
            "id": current_report_record()["field_id"],
            "name": farm_name,
            "crop": crop,
            "area_acres": F["acres"],
            "village": profile_settings["village"],
            "district": "Telangana",
        }
        rpt = generate_printable_report_html(
            current_report_record(),
            current_field_rep,
            {},
            {},
        )
        st.download_button("📥 Full Dossier (HTML)", data=rpt, file_name=f"AgroSat_{farm_name.replace(' ','_')}.html", mime="text/html", use_container_width=True, key="dl_dossier_reports")

    with dl2:
        ndvi_csv_df = pd.DataFrame({
            "Date": trend_dates,
            "Demo_Series_1_NDVI": trend_f1,
            "Demo_Series_2_NDVI": trend_f2,
            "Data_Source": trend_source_label,
        })
        st.download_button("📊 NDVI Data (CSV)", data=ndvi_csv_df.to_csv(index=False), file_name="AgroSat_NDVI_data.csv", mime="text/csv", use_container_width=True, key="dl_ndvi_csv")

    with dl3:
        summary_df = pd.DataFrame([
            {"Metric": "Mean NDVI", farm_name: mean_ndvi, "Data Source": analysis_source_label},
            {"Metric": "Mean NDMI", farm_name: mean_ndmi, "Data Source": analysis_source_label},
            {"Metric": "Mean NDWI", farm_name: mean_ndwi, "Data Source": analysis_source_label},
            {"Metric": "Crop Health", farm_name: f"{health_pct}%", "Data Source": analysis_source_label},
            {"Metric": "Soil Moisture", farm_name: f"{moisture_pct}%", "Data Source": "Demonstration farm values"},
        ])
        st.download_button("📋 Summary (CSV)", data=summary_df.to_csv(index=False), file_name="AgroSat_summary.csv", mime="text/csv", use_container_width=True, key="dl_summary_csv")

    st.markdown("### Analysis History")
    database_fields = get_all_fields()
    if not database_fields:
        st.info("No database fields are available to show analysis history.")
    else:
        fields_by_id = {field["id"]: field for field in database_fields}
        selected_field_id = st.selectbox(
            "Field",
            options=list(fields_by_id),
            format_func=lambda field_id: fields_by_id[field_id]["name"],
            key="reports_history_field_id",
        )
        all_history_records = get_field_history(selected_field_id)
        history_records = [
            record for record in all_history_records
            if record.get("data_source") == "live"
        ]
        unverified_history_count = len(all_history_records) - len(history_records)
        if unverified_history_count:
            st.info(
                f"{unverified_history_count} sample/unverified record(s) are preserved "
                "in the database but excluded from verified crop-health history."
            )
        history_dates_by_id = {}
        unfilterable_history_count = 0
        for record in history_records:
            try:
                history_dates_by_id[record["id"]] = datetime.fromisoformat(
                    record.get("analysis_date") or ""
                ).date()
            except (TypeError, ValueError):
                unfilterable_history_count += 1

        today = datetime.now().date()
        history_start_default = min(history_dates_by_id.values(), default=today)
        history_end_default = max(history_dates_by_id.values(), default=today)
        history_date_cols = st.columns(2)
        with history_date_cols[0]:
            history_start_date = st.date_input(
                "Start Date",
                value=history_start_default,
                format="DD/MM/YYYY",
                key=f"reports_history_start_date_{selected_field_id}",
            )
        with history_date_cols[1]:
            history_end_date = st.date_input(
                "End Date",
                value=history_end_default,
                format="DD/MM/YYYY",
                key=f"reports_history_end_date_{selected_field_id}",
            )

        if unfilterable_history_count:
            st.warning(
                f"{unfilterable_history_count} saved record(s) have a missing or invalid "
                "analysis date and cannot be filtered."
            )
        if history_start_date > history_end_date:
            st.warning("Start Date must be on or before End Date.")
        elif not history_records:
            st.info(
                f"No saved analysis history for "
                f"{fields_by_id[selected_field_id]['name']}."
            )
        else:
            filtered_history_records = [
                record
                for record in history_records
                if record["id"] in history_dates_by_id
                and history_start_date
                <= history_dates_by_id[record["id"]]
                <= history_end_date
            ]
            if not filtered_history_records:
                st.info("No analysis records match the selected date range.")
            else:
                history_records_by_id = {
                    record["id"]: record
                    for record in filtered_history_records
                }
                analysis_selector_key = (
                    f"reports_history_analysis_id_{selected_field_id}"
                )
                if st.session_state.get(analysis_selector_key) not in history_records_by_id:
                    st.session_state.pop(analysis_selector_key, None)
                selected_analysis_id = st.selectbox(
                    "Analysis record",
                    options=list(history_records_by_id),
                    format_func=lambda record_id: (
                        f"{format_display_date(history_records_by_id[record_id].get('analysis_date')) or 'Date unavailable'}"
                        f" — {format_display_date(history_records_by_id[record_id].get('satellite_image_date')) or 'Image date unavailable'}"
                    ),
                    key=analysis_selector_key,
                )
                selected_analysis = history_records_by_id[selected_analysis_id]
                report_html = generate_saved_analysis_report_html(
                    selected_analysis,
                    fields_by_id[selected_field_id],
                )
                st.download_button(
                    "📥 Export Report",
                    data=report_html,
                    file_name=f"AgroSat_Analysis_{selected_analysis_id}.html",
                    mime="text/html",
                    key="reports_history_export",
                )
                history_export_df = pd.DataFrame([
                    {
                        "Record ID": record.get("id"),
                        "Registered Field ID": record.get("field_id"),
                        "Analysis Date": format_display_date(record.get("analysis_date")),
                        "Satellite Image Date": format_display_date(record.get("satellite_image_date")),
                        "Satellite Scene ID": record.get("satellite_scene_id"),
                        "Cloud Cover": record.get("cloud_cover"),
                        "Mean NDVI": record.get("mean_ndvi"),
                        "Minimum NDVI": record.get("min_ndvi"),
                        "Maximum NDVI": record.get("max_ndvi"),
                        "Mean NDMI": record.get("mean_ndmi"),
                        "Mean NDWI": record.get("mean_ndwi"),
                        "Health Status": record.get("health_status"),
                        "Moisture Status": record.get("moisture_status"),
                        "Irrigation Recommendation": record.get("irrigation_recommendation"),
                        "Advisory Text": record.get("advisory_text"),
                        "Weather Condition": record.get("weather_condition"),
                        "Creation Timestamp": format_display_date(record.get("created_at")),
                        "Data Source": record.get("data_source", "unverified"),
                    }
                    for record in filtered_history_records
                ])
                st.download_button(
                    "📥 Download History CSV",
                    data=history_export_df.to_csv(index=False),
                    file_name="AgroSat_analysis_history.csv",
                    mime="text/csv",
                    key="reports_history_csv",
                )

                history_df = pd.DataFrame([
                    {
                        "Analysis Date": format_display_date(record.get("analysis_date")),
                        "Satellite Image Date": format_display_date(record.get("satellite_image_date")),
                        "Mean NDVI": record.get("mean_ndvi"),
                        "Minimum NDVI": record.get("min_ndvi"),
                        "Maximum NDVI": record.get("max_ndvi"),
                        "Mean NDMI": record.get("mean_ndmi"),
                        "Mean NDWI": record.get("mean_ndwi"),
                        "Crop Health": record.get("health_status"),
                        "Moisture Status": record.get("moisture_status"),
                        "Irrigation Recommendation": record.get("irrigation_recommendation"),
                    }
                    for record in filtered_history_records
                ])
                st.dataframe(history_df, use_container_width=True, hide_index=True)
                if len(filtered_history_records) >= 2:
                    trend_df = pd.DataFrame([
                        {
                            "Analysis Date": pd.to_datetime(record.get("analysis_date")),
                            "Mean NDVI": finite_number(record.get("mean_ndvi")),
                        }
                        for record in filtered_history_records
                    ]).dropna(subset=["Analysis Date", "Mean NDVI"])
                    if len(trend_df) >= 2:
                        st.markdown("#### Verified crop-health trend (NDVI)")
                        st.line_chart(
                            trend_df.set_index("Analysis Date")["Mean NDVI"],
                            use_container_width=True,
                        )


# ─── PAGE: SETTINGS ─────────────────────────────────────────────────────────────
elif st.session_state["page"] == "Settings":
    st.button(
        tr("← Back to Dashboard"),
        key="back_to_dashboard_settings",
        type="primary",
        on_click=settings_back_to_dashboard,
    )
    html("""
    <div style="margin-bottom: 18px;">
        <h2 style="color: #FFFFFF; margin: 0; font-size: 22px;">⚙️ Settings</h2>
        <p style="color: #FFFFFF; font-size: 13px; margin-top: 4px;">Manage local farmer profiles.</p>
    </div>
    """)
    st.markdown("### Appearance")
    st.selectbox(
        "Application theme",
        options=[MODERN_THEME, CLASSIC_THEME],
        key="app_theme",
    )

    with st.container():
        with st.container(key="farmer_management_section"):
            st.markdown(
                """
                <style>
                .st-key-farmer_management_section div[data-testid="stTextInput"] input {
                    background-color: #FFFFFF !important;
                    color: #222222 !important;
                    border: 1px solid #CCCCCC !important;
                    border-radius: 10px !important;
                    min-height: 46px;
                    padding-left: 14px !important;
                }
                .st-key-farmer_management_section div[data-testid="stTextInput"] input::placeholder {
                    color: #000000 !important;
                    opacity: 1;
                }
                .st-key-farmer_management_section label,
                .st-key-farmer_management_section [data-testid="stWidgetLabel"] p {
                    color: #FFFFFF !important;
                }
                .st-key-farmer_management_section div[data-testid="stSelectbox"] > div,
                .st-key-farmer_management_section div[data-testid="stSelectbox"] [data-baseweb="select"] > div {
                    background-color: #FFFFFF !important;
                    border: 1px solid #CCCCCC !important;
                    border-radius: 10px !important;
                    min-height: 44px;
                }
                .st-key-farmer_management_section div[data-testid="stSelectbox"] [role="combobox"],
                .st-key-farmer_management_section div[data-testid="stSelectbox"] span {
                    color: #222222 !important;
                }
                .stApp:has(.st-key-farmer_management_section) [data-baseweb="popover"],
                .stApp:has(.st-key-farmer_management_section) [role="listbox"] {
                    background-color: #FFFFFF !important;
                    color: #222222 !important;
                }
                .stApp:has(.st-key-farmer_management_section) [role="option"] {
                    color: #222222 !important;
                }
                .stApp:has(.st-key-farmer_management_section) [role="option"]:hover {
                    background-color: #F1F5F2 !important;
                }
                .st-key-farmer_management_section .st-key-btn_add_farmer button,
                .st-key-farmer_management_section [data-testid="stFormSubmitButton"] button {
                    background-color: #10B981 !important;
                    border: 1px solid #10B981 !important;
                    border-radius: 10px !important;
                    color: #FFFFFF !important;
                    font-weight: 700 !important;
                    min-height: 44px;
                }
                .st-key-farmer_management_section .st-key-btn_add_farmer button:hover,
                .st-key-farmer_management_section [data-testid="stFormSubmitButton"] button:hover {
                    background-color: #059669 !important;
                    border-color: #059669 !important;
                }
                </style>
                """,
                unsafe_allow_html=True,
            )
            html('<div class="panel"><div class="panel-title" style="margin-bottom: 14px;">👥 Farmer Management</div></div>')
            if st.button(
                "Add New Farmer",
                use_container_width=True,
                key="btn_add_farmer",
            ):
                st.session_state["_show_farmer_form"] = True
                st.session_state.pop("_farmer_save_error", None)
                st.session_state.pop("_farmer_saved_notice", None)

            if st.session_state.pop("_farmer_saved_notice", None):
                st.success("Farmer saved successfully.")
            if st.session_state.get("_farmer_save_error"):
                st.error(st.session_state["_farmer_save_error"])

            if st.session_state.get("_show_farmer_form", False):
                with st.form("add_farmer_form"):
                    st.text_input(
                        "Full Name (required)",
                        placeholder="Enter farmer's full name",
                        key="new_farmer_full_name",
                    )
                    st.text_input(
                        "Village / Town (required)",
                        placeholder="Enter village or town",
                        key="new_farmer_village",
                    )
                    st.text_input(
                        "Mobile Number (optional)",
                        placeholder="Enter 10-digit mobile number (optional)",
                        key="new_farmer_mobile",
                    )
                    st.selectbox(
                        "Preferred Language",
                        ["English", "Telugu"],
                        key="new_farmer_language",
                    )
                    st.form_submit_button(
                        "Save Farmer",
                        type="primary",
                        use_container_width=True,
                        on_click=save_farmer_from_settings,
                    )

    html("""
        <div class="panel" style="border-left: 4px solid #f59e0b; margin-top: 12px;">
            <div style="font-size: 13px; font-weight: 700; color: #fbbf24; margin-bottom: 6px;">⚠️ SEVA Innovation Challenge — Stage: IDEA</div>
            <div style="font-size: 12.5px; color: #FFFFFF; line-height: 1.6;">
                This is a concept visual dashboard for the SEVA First Innovation Challenge.
                Farm-card values are demonstration data. Satellite analysis results are labeled by source.<br/><br/>
                <strong>Disclaimer:</strong> Satellite results provide an indication of crop condition.
                Field verification is recommended before major irrigation, fertilizer, or pesticide decisions.
            </div>
        </div>
        """)
