"""
AgriSense - Farmer Advisory Engine
Generates actionable, bilingual (English & Telugu) irrigation and crop health advisories.
Strictly emphasizes that satellite indices are indicators requiring ground confirmation.
"""

from typing import Dict, Any, List

DISCLAIMER_EN = (
    "Satellite-based results provide an indication of crop condition. Field verification is "
    "recommended before major irrigation, fertilizer, pesticide, or insurance decisions."
)

DISCLAIMER_TE = (
    "ఉపగ్రహ ఆధారిత ఫలితాలు పంట పరిస్థితి యొక్క సూచనను మాత్రమే అందిస్తాయి. ప్రధాన నీటిపారుదల, ఎరువులు, "
    "పురుగుమందులు లేదా బీమా నిర్ణయాలు తీసుకునే ముందు పొలాన్ని స్వయంగా పరిశీలించడం సిఫార్సు చేయబడింది."
)


def generate_crop_advisory(
    mean_ndvi: float,
    mean_ndmi: float,
    mean_ndwi: float,
    crop_name: str = "Paddy",
    ndvi_trend_delta: float = 0.0,
    language: str = "en"
) -> Dict[str, Any]:
    """
    Generates tailored farmer advisories based on NDVI, NDMI, NDWI, and historical trend.
    """
    is_te = language.lower() == "te" or language.lower() == "telugu"

    # Category checks
    is_ndvi_high = mean_ndvi >= 0.55
    is_ndvi_moderate = 0.35 <= mean_ndvi < 0.55
    is_ndvi_low = mean_ndvi < 0.35
    is_ndvi_severe = mean_ndvi < 0.20

    is_ndmi_high = mean_ndmi >= 0.30
    is_ndmi_moderate = 0.10 <= mean_ndmi < 0.30
    is_ndmi_low = 0.00 <= mean_ndmi < 0.10
    is_ndmi_very_low = mean_ndmi < 0.00

    is_waterlogged = mean_ndwi >= 0.05
    is_declining = ndvi_trend_delta <= -0.08  # Drop of >0.08 over observation window

    # Decision Matrix
    if is_waterlogged and is_ndvi_low:
        irrigation_level = "No Irrigation (Drain Field)"
        recommended_mm = 0
        urgency = "High Priority"
        status_color = "#ef4444"
        badge = "🌊 Waterlogging Alert"
        en_text = (
            f"Possible excess moisture or waterlogging detected in your {crop_name} field. "
            "Crop roots may suffocate from stagnant water. Inspect field drainage furrows and "
            "clear blocked outlets immediately."
        )
        te_text = (
            f"మీ {crop_name} పొలంలో అధిక తేమ లేదా నీరు నిలిచిపోయినట్లు గుర్తించబడింది. "
            "వేర్లు కుళ్ళిపోయే ప్రమాదం ఉంది. మురుగునీటి కాలువలను తనిఖీ చేసి నీటిని బయటకు పంపండి."
        )

    elif is_ndmi_very_low or (is_ndvi_low and is_ndmi_low):
        irrigation_level = "Urgent Irrigation Required"
        recommended_mm = 35  # ~35,000 L/acre
        urgency = "Immediate Action (24-48 hrs)"
        status_color = "#ef4444"
        badge = "🚨 High Water Stress"
        en_text = (
            f"Possible water stress detected in your {crop_name} field. Soil moisture is critically "
            "depleted. Irrigation is urgently required (~35–45 mm). Field verification is recommended."
        )
        te_text = (
            f"మీ {crop_name} పొలంలో తీవ్రమైన నీటి ఎద్దడి గుర్తించబడింది. "
            "నేలలో తేమ బాగా తగ్గింది. వెంటనే నీరు పెట్టడం అవసరం. పొలాన్ని నేరుగా పరిశీలించండి."
        )

    elif is_ndvi_moderate and (is_ndmi_low or is_ndmi_moderate):
        irrigation_level = "Moderate Irrigation"
        recommended_mm = 25  # ~25,000 L/acre
        urgency = "Normal (Next 2-3 Days)"
        status_color = "#f59e0b"
        badge = "⚠️ Mild Water Stress"
        en_text = (
            f"Possible mild water stress detected in {crop_name}. Crop canopy shows moderate vigor. "
            "Consider irrigation within 2–3 days (~20–30 mm) to avoid yield reduction."
        )
        te_text = (
            f"{crop_name} పంటలో తేలికపాటి నీటి ఎద్దడి గుర్తించబడింది. "
            "రాబోయే 2-3 రోజుల్లో దాదాపు 20–30 మి.మీ నీరు పెట్టడం మంచిది."
        )

    elif is_ndvi_high and (is_ndmi_high or is_ndmi_moderate):
        irrigation_level = "No Irrigation Needed"
        recommended_mm = 0
        urgency = "Optimal"
        status_color = "#10b981"
        badge = "✅ Healthy Canopy"
        en_text = (
            f"Crop condition appears healthy and vigorous for {crop_name}. Tissue moisture is optimal. "
            "No irrigation is currently recommended. Maintain routine scouting."
        )
        te_text = (
            f"{crop_name} పంట స్థితి చాలా ఆరోగ్యకరంగా మరియు పచ్చగా కనిపిస్తోంది. "
            "తగినంత తేమ ఉంది. ప్రస్తుతానికి నీటిపారుదల అవసరం లేదు."
        )

    else:
        irrigation_level = "Light Maintenance Irrigation"
        recommended_mm = 15
        urgency = "Low"
        status_color = "#3b82f6"
        badge = "ℹ️ Normal Maintenance"
        en_text = (
            f"Moderate vegetation and moisture index observed for {crop_name}. Continue standard "
            "rotational watering as per your local agromet advisory."
        )
        te_text = (
            f"{crop_name} పంటలో సాధారణ ఎదుగుదల కనిపిస్తోంది. సాధారణ పద్ధతిలో తేలికపాటి నీటి తడులు అందించండి."
        )

    # Check trend warning
    trend_warning = None
    if is_declining:
        trend_warning = (
            "⚠️ Crop-health decline detected over recent passes! Check for pest infestation "
            "(e.g. Stem borer, Spodoptera), fungal blight, nutrient deficiency, or dry root rot."
            if not is_te else
            "⚠️ ఇటీవలి కాలంలో పంట ఆరోగ్యంలో క్రమంగా తగ్గుదల కనిపించింది! పురుగులు, తెగుళ్లు, "
            "నత్రజని లోపం లేదా వేరు కుళ్లు తెగులు కోసం పొలాన్ని స్వయంగా తనిఖీ చేయండి."
        )

    return {
        "irrigation_level": irrigation_level,
        "recommended_mm": recommended_mm,
        "liters_per_acre": recommended_mm * 1000,
        "urgency": urgency,
        "status_color": status_color,
        "badge": badge,
        "advisory_text": te_text if is_te else en_text,
        "trend_warning": trend_warning,
        "disclaimer": DISCLAIMER_TE if is_te else DISCLAIMER_EN
    }


def get_crop_irrigation_guidance(crop_name: str) -> Dict[str, Any]:
    """
    Returns agronomic water requirement guidelines for major Indian crops.
    """
    guidelines = {
        "Paddy": {
            "critical_stages": ["Active Tillering", "Panicle Initiation", "Flowering / Milk Stage"],
            "water_sensitivity": "High (Submergence during tillering, avoid drying cracks)",
            "optimum_ndvi": "0.65 - 0.85",
            "stage_specific_notes": {
                "Active Tillering": "Submergence during tillering; avoid drying cracks."
            },
        },
        "Maize": {
            "critical_stages": ["Knee-high (V6)", "Tasseling / Silking", "Grain filling"],
            "water_sensitivity": "Critical during silking (moisture stress reduces cob fill)",
            "optimum_ndvi": "0.60 - 0.80",
            "stage_specific_notes": {
                "Tasseling / Silking": "Moisture stress can reduce cob fill."
            },
        },
        "Cotton": {
            "critical_stages": ["Square formation", "Peak Flowering", "Boll development"],
            "water_sensitivity": "Moderate (Avoid excess waterlogging, causes boll shed)",
            "optimum_ndvi": "0.55 - 0.75"
        },
        "Groundnut": {
            "critical_stages": ["Flowering", "Pegging (critical for soil penetration)", "Pod formation"],
            "water_sensitivity": "High during peg penetration",
            "optimum_ndvi": "0.50 - 0.70",
            "stage_specific_notes": {
                "Pegging (critical for soil penetration)": "Pegging is critical for soil penetration."
            },
        },
        "Chilli": {
            "critical_stages": ["Vegetative branching", "Flower initiation", "Fruit set & picking"],
            "water_sensitivity": "High (Sensitive to both moisture drought & standing water wilt)",
            "optimum_ndvi": "0.55 - 0.75"
        },
        "Vegetables": {
            "critical_stages": ["Transplanting establishment", "Flowering", "Fruit development"],
            "water_sensitivity": "Very High (Shallow root systems need frequent light irrigation)",
            "optimum_ndvi": "0.50 - 0.75"
        }
    }
    return guidelines.get(crop_name, {
        "critical_stages": ["Vegetative", "Flowering", "Yield Formation"],
        "water_sensitivity": "Moderate",
        "optimum_ndvi": "0.50 - 0.75",
        "stage_specific_notes": {},
    })
