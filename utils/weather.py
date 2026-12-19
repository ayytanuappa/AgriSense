"""
AgriSense - Cute Weather Module
Fetches live agro-meteorological data and renders a cute, charming Weather Box.
Displays whether it is Rainy, Summer/Sunny, Windy, or Mild, with cute farm advisories.
"""

from typing import Dict, Any, Optional
import requests

def fetch_live_weather(lat: float = 17.9642, lon: float = 79.6245) -> Dict[str, Any]:
    """
    Fetch free real-time weather from Open-Meteo API (No API key required).
    Falls back to high-quality agricultural defaults if network is offline.
    """
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,rain,weather_code,wind_speed_10m,wind_direction_10m&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&timezone=auto&forecast_days=7"
    try:
        response = requests.get(url, timeout=4)
        if response.status_code == 200:
            data = response.json()
            current = data.get("current", {})
            temp = current.get("temperature_2m", 31.5)
            humidity = current.get("relative_humidity_2m", 64)
            wind = current.get("wind_speed_10m", 12.0)
            rain = current.get("rain", 0.0)
            code = current.get("weather_code", 0)
            daily = data.get("daily", {})
            daily_forecast = []
            for index, date in enumerate(daily.get("time", [])):
                try:
                    daily_forecast.append({
                        "date": date,
                        "temperature_max": float(daily["temperature_2m_max"][index]),
                        "temperature_min": float(daily["temperature_2m_min"][index]),
                        "precipitation": float(daily["precipitation_sum"][index]),
                    })
                except (KeyError, IndexError, TypeError, ValueError):
                    continue

            # Categorize into cute modes: Rainy, Summer, Windy, or Cozy
            if rain > 0.5 or code in [51, 53, 55, 61, 63, 65, 80, 81, 82, 95]:
                category = "rainy"
            elif wind >= 20.0:
                category = "windy"
            elif temp >= 32.0 or code in [0, 1]:
                category = "summer"
            else:
                category = "cozy"

            return {
                "temp": round(temp, 1),
                "feels_like": round(current.get("apparent_temperature", temp), 1),
                "humidity": round(humidity, 0),
                "wind_speed": round(wind, 1),
                "precipitation": round(rain, 1),
                "category": category,
                "is_live": True,
                "location": f"{lat:.2f}°N, {lon:.2f}°E",
                "daily_forecast": daily_forecast,
                "error": None,
            }
        error = f"Weather service returned HTTP {response.status_code}."
    except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
        error = str(exc)

    # Default fallback data (Warm sunny Indian agricultural belt)
    return {
        "temp": 31.8,
        "feels_like": 34.0,
        "humidity": 62,
        "wind_speed": 11.5,
        "precipitation": 0.0,
        "category": "summer",
        "is_live": False,
        "location": f"{lat:.2f}°N, {lon:.2f}°E",
        "daily_forecast": [],
        "error": error,
    }


def get_cute_weather_details(category: str, custom_temp: Optional[float] = None) -> Dict[str, Any]:
    """
    Returns cute visual metadata, emojis, animated styling, and gentle farmer advisories.
    """
    if category == "rainy":
        return {
            "title": "Rainy Monsoon Day",
            "cute_emoji": "🌧️",
            "mascot": "🐸 ☔",
            "tagline": "Nature's watering can is on duty!",
            "bg_gradient": "linear-gradient(135deg, #1b3345 0%, #0d202d 100%)",
            "border_glow": "rgba(56, 189, 248, 0.4)",
            "accent_color": "#38bdf8",
            "chip_text": "🌧️ Rainy & Wet",
            "temperature": custom_temp or 26.5,
            "humidity": "88%",
            "wind": "14 km/h",
            "rain_gauge": "18 mm",
            "cute_advice": "No pump needed today! Check your field drainage channels so gentle crop roots don't get soggy feet. 💧🌱"
        }
    elif category == "windy":
        return {
            "title": "Breezy & Windy Weather",
            "cute_emoji": "💨",
            "mascot": "🍃 🪁",
            "tagline": "Dancing leaves & breezy winds!",
            "bg_gradient": "linear-gradient(135deg, #163836 0%, #0d2625 100%)",
            "border_glow": "rgba(45, 212, 191, 0.4)",
            "accent_color": "#2dd4bf",
            "chip_text": "💨 Breezy & Gusty",
            "temperature": custom_temp or 29.0,
            "humidity": "54%",
            "wind": "26 km/h",
            "rain_gauge": "0.0 mm",
            "cute_advice": "Whoosh! Hold off on spraying pest medicine today—the playful breeze might carry droplets away from the crops! 🍃✨"
        }
    elif category == "summer":
        return {
            "title": "Warm Summer Sunshine",
            "cute_emoji": "☀️",
            "mascot": "🌻 😎",
            "tagline": "Bright rays & golden warmth!",
            "bg_gradient": "linear-gradient(135deg, #3d2c12 0%, #20170a 100%)",
            "border_glow": "rgba(251, 191, 36, 0.4)",
            "accent_color": "#fbbf24",
            "chip_text": "☀️ Sunny / Summer",
            "temperature": custom_temp or 34.2,
            "humidity": "48%",
            "wind": "9 km/h",
            "rain_gauge": "0.0 mm",
            "cute_advice": "It's sunny and warm! Give your plants a nice cool drink in the early morning (6–8 AM) to avoid fast evaporation! 🌞🥤"
        }
    else:  # Cozy / Mild
        return {
            "title": "Mild & Pleasant Skies",
            "cute_emoji": "⛅",
            "mascot": "🌾 🕊️",
            "tagline": "Perfect cozy weather for green growth!",
            "bg_gradient": "linear-gradient(135deg, #1a332a 0%, #0b1f19 100%)",
            "border_glow": "rgba(52, 211, 153, 0.4)",
            "accent_color": "#34d399",
            "chip_text": "⛅ Mild & Balanced",
            "temperature": custom_temp or 28.4,
            "humidity": "60%",
            "wind": "11 km/h",
            "rain_gauge": "0.0 mm",
            "cute_advice": "A lovely smiling day! Ideal photosynthesis conditions for tillering and leaf canopy expansion. 🌱💚"
        }


def render_cute_weather_box_html(weather_info: Dict[str, Any]) -> str:
    """
    Renders an adorable, responsive weather box with cards, glowing borders, and cute icons.
    Matches the dark emerald aesthetic of AgroSat/AgriSense!
    """
    bg = weather_info["bg_gradient"]
    glow = weather_info["border_glow"]
    accent = weather_info["accent_color"]
    emoji = weather_info["cute_emoji"]
    mascot = weather_info["mascot"]
    title = weather_info["title"]
    tagline = weather_info["tagline"]
    temp = weather_info["temperature"]
    humidity = weather_info["humidity"]
    wind = weather_info["wind"]
    rain = weather_info["rain_gauge"]
    advice = weather_info["cute_advice"]
    chip = weather_info["chip_text"]

    html = f"""
    <div style="
        background: {bg};
        border: 1px solid {glow};
        border-radius: 16px;
        padding: 16px 20px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.1);
        margin: 10px 0 18px 0;
        position: relative;
        overflow: hidden;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    ">
        <!-- Floating cute badge -->
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 28px; filter: drop-shadow(0 2px 8px rgba(0,0,0,0.4));">{emoji}</span>
                <div>
                    <div style="font-size: 15px; font-weight: 700; color: #FFFFFF; letter-spacing: 0.2px;">
                        {title}
                    </div>
                    <div style="font-size: 12px; color: #FFFFFF;">
                        {tagline}
                    </div>
                </div>
            </div>
            <div style="
                background: rgba(255, 255, 255, 0.08);
                border: 1px solid {glow};
                color: {accent};
                font-size: 11px;
                font-weight: 700;
                padding: 4px 10px;
                border-radius: 20px;
                display: flex;
                align-items: center;
                gap: 5px;
            ">
                <span>{mascot}</span>
                <span>{chip}</span>
            </div>
        </div>

        <!-- Metrics pill row -->
        <div style="
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 8px;
            background: rgba(0, 0, 0, 0.25);
            border-radius: 12px;
            padding: 10px;
            margin-bottom: 12px;
            text-align: center;
        ">
            <div>
                <div style="font-size: 11px; color: #FFFFFF;">🌡️ Temp</div>
                <div style="font-size: 16px; font-weight: 700; color: #FFFFFF;">{temp}°C</div>
            </div>
            <div>
                <div style="font-size: 11px; color: #FFFFFF;">💧 Moisture</div>
                <div style="font-size: 16px; font-weight: 700; color: #38bdf8;">{humidity}</div>
            </div>
            <div>
                <div style="font-size: 11px; color: #FFFFFF;">💨 Wind</div>
                <div style="font-size: 16px; font-weight: 700; color: #2dd4bf;">{wind}</div>
            </div>
            <div>
                <div style="font-size: 11px; color: #FFFFFF;">🌧️ Rain Gauge</div>
                <div style="font-size: 16px; font-weight: 700; color: #a78bfa;">{rain}</div>
            </div>
        </div>

        <!-- Cute speech bubble advisory -->
        <div style="
            background: rgba(255, 255, 255, 0.05);
            border-left: 3px solid {accent};
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 12.5px;
            color: #FFFFFF;
            line-height: 1.4;
            display: flex;
            align-items: center;
            gap: 8px;
        ">
            <span style="font-size: 16px;">🌱</span>
            <div><strong style="color: {accent};">Farmer Tip:</strong> {advice}</div>
        </div>
    </div>
    """
    return html
