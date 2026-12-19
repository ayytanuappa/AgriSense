"""
AgriSense - Crop Health & Water Stress Classification Module
Implements threshold-based classification and zonal percentage breakdowns.
"""

from typing import Dict, Any, Tuple
import numpy as np

# Color mappings
HEALTH_COLORS = {
    "Healthy": "#10b981",          # Emerald Green
    "Moderate": "#f59e0b",         # Amber/Yellow
    "Stressed": "#f97316",         # Orange
    "Severely Stressed": "#ef4444" # Bright Red
}

MOISTURE_COLORS = {
    "Good Moisture": "#06b6d4",        # Cyan / Blue-Green
    "Moderate Moisture": "#eab308",    # Yellow
    "Possible Water Stress": "#f97316",# Orange
    "High Water-Stress Risk": "#ef4444"# Red
}


def classify_ndvi_value(ndvi: float) -> Tuple[str, str, str]:
    """
    Classify a single NDVI value.
    Returns: (classification_label, hex_color, badge_icon)
    """
    if ndvi >= 0.55:
        return "Healthy", HEALTH_COLORS["Healthy"], "🟢"
    elif ndvi >= 0.35:
        return "Moderate", HEALTH_COLORS["Moderate"], "🟡"
    elif ndvi >= 0.20:
        return "Stressed", HEALTH_COLORS["Stressed"], "🟠"
    else:
        return "Severely Stressed", HEALTH_COLORS["Severely Stressed"], "🔴"


def classify_ndmi_value(ndmi: float) -> Tuple[str, str, str]:
    """
    Classify a single NDMI value.
    Returns: (classification_label, hex_color, badge_icon)
    """
    if ndmi >= 0.30:
        return "Good Moisture", MOISTURE_COLORS["Good Moisture"], "💧"
    elif ndmi >= 0.10:
        return "Moderate Moisture", MOISTURE_COLORS["Moderate Moisture"], "🟡"
    elif ndmi >= 0.00:
        return "Possible Water Stress", MOISTURE_COLORS["Possible Water Stress"], "⚠️"
    else:
        return "High Water-Stress Risk", MOISTURE_COLORS["High Water-Stress Risk"], "🚨"


def check_waterlogging(ndwi: float) -> Tuple[bool, str, str]:
    """
    Check if NDWI indicates standing water or severe waterlogging.
    """
    if ndwi >= 0.05:
        return True, "Waterlogging Detected", "#ef4444"
    elif ndwi >= -0.10:
        return False, "Saturated Soil (Moist)", "#06b6d4"
    else:
        return False, "Well Drained", "#10b981"


def compute_health_distribution(ndvi_grid: np.ndarray) -> Dict[str, float]:
    """
    Calculates percentage of area in each NDVI health class.
    """
    total_pixels = ndvi_grid.size
    if total_pixels == 0:
        return {"Healthy": 0.0, "Moderate": 0.0, "Stressed": 0.0, "Severely Stressed": 0.0}

    healthy_pct = float(np.sum(ndvi_grid >= 0.55) / total_pixels * 100)
    moderate_pct = float(np.sum((ndvi_grid >= 0.35) & (ndvi_grid < 0.55)) / total_pixels * 100)
    stressed_pct = float(np.sum((ndvi_grid >= 0.20) & (ndvi_grid < 0.35)) / total_pixels * 100)
    severe_pct = float(np.sum(ndvi_grid < 0.20) / total_pixels * 100)

    return {
        "Healthy": round(healthy_pct, 1),
        "Moderate": round(moderate_pct, 1),
        "Stressed": round(stressed_pct, 1),
        "Severely Stressed": round(severe_pct, 1)
    }


def compute_moisture_distribution(ndmi_grid: np.ndarray) -> Dict[str, float]:
    """
    Calculates percentage of area in each NDMI water-stress class.
    """
    total_pixels = ndmi_grid.size
    if total_pixels == 0:
        return {
            "Good Moisture": 0.0,
            "Moderate Moisture": 0.0,
            "Possible Water Stress": 0.0,
            "High Water-Stress Risk": 0.0
        }

    good_pct = float(np.sum(ndmi_grid >= 0.30) / total_pixels * 100)
    mod_pct = float(np.sum((ndmi_grid >= 0.10) & (ndmi_grid < 0.30)) / total_pixels * 100)
    stress_pct = float(np.sum((ndmi_grid >= 0.00) & (ndmi_grid < 0.10)) / total_pixels * 100)
    high_risk_pct = float(np.sum(ndmi_grid < 0.00) / total_pixels * 100)

    return {
        "Good Moisture": round(good_pct, 1),
        "Moderate Moisture": round(mod_pct, 1),
        "Possible Water Stress": round(stress_pct, 1),
        "High Water-Stress Risk": round(high_risk_pct, 1)
    }
