"""
AgriSense - Advisory and Statistics Export Module
Generates downloadable CSV zonal tables, formatted Markdown/HTML printable reports,
and JSON data packages for agricultural officers and farmers.
"""

import io
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List
from html import escape as escape_html


def format_display_date(value: Any) -> Any:
    """Formats ISO dates for display while preserving any time component."""
    if value is None or value == "":
        return value

    date_text = str(value)
    try:
        parsed_date = datetime.fromisoformat(date_text)
    except (TypeError, ValueError):
        return value

    time_text = date_text[10:]
    if time_text.startswith(("T", "t")):
        time_text = " " + time_text[1:]
    return parsed_date.strftime("%d/%m/%Y") + time_text


def _format_optional_number(value: Any, decimals: int = 3) -> str:
    """Formats a numeric metric safely, including missing or invalid values."""
    if value is None or value == "":
        return "Not recorded"
    try:
        return f"{float(value):.{decimals}f}"
    except (TypeError, ValueError, OverflowError):
        return escape_html(str(value))


def generate_csv_statistics(
    analysis_record: Dict[str, Any],
    health_distribution: Dict[str, float],
    moisture_distribution: Dict[str, float]
) -> str:
    """Generates CSV string containing complete zonal analysis statistics."""
    data = [
        {"Category": "General", "Metric": "Field ID", "Value": analysis_record.get("field_id", "N/A")},
        {"Category": "General", "Metric": "Field Name", "Value": analysis_record.get("name", "N/A")},
        {"Category": "General", "Metric": "Crop Type", "Value": analysis_record.get("crop", "N/A")},
        {"Category": "General", "Metric": "Analysis Date", "Value": analysis_record.get("analysis_date", "N/A")},
        {"Category": "Satellite", "Metric": "Satellite Pass Date", "Value": analysis_record.get("satellite_image_date", "N/A")},
        {"Category": "Satellite", "Metric": "Scene ID", "Value": analysis_record.get("satellite_scene_id", "N/A")},
        {"Category": "Satellite", "Metric": "Cloud Cover (%)", "Value": analysis_record.get("cloud_cover", 0.0)},
        {"Category": "Indices", "Metric": "Mean NDVI", "Value": analysis_record.get("mean_ndvi", 0.0)},
        {"Category": "Indices", "Metric": "Min NDVI", "Value": analysis_record.get("min_ndvi", 0.0)},
        {"Category": "Indices", "Metric": "Max NDVI", "Value": analysis_record.get("max_ndvi", 0.0)},
        {"Category": "Indices", "Metric": "Mean NDMI", "Value": analysis_record.get("mean_ndmi", 0.0)},
        {"Category": "Indices", "Metric": "Mean NDWI", "Value": analysis_record.get("mean_ndwi", 0.0)},
        {"Category": "Status", "Metric": "Crop Health", "Value": analysis_record.get("health_status", "N/A")},
        {"Category": "Status", "Metric": "Water Stress Status", "Value": analysis_record.get("moisture_status", "N/A")},
        {"Category": "Advisory", "Metric": "Irrigation Recommendation", "Value": analysis_record.get("irrigation_recommendation", "N/A")},
        {"Category": "Advisory", "Metric": "Advisory Text", "Value": analysis_record.get("advisory_text", "N/A")},
    ]

    for k, v in health_distribution.items():
        data.append({"Category": "Crop Health Distribution (%)", "Metric": f"Health - {k}", "Value": v})

    for k, v in moisture_distribution.items():
        data.append({"Category": "Water Stress Distribution (%)", "Metric": f"Moisture - {k}", "Value": v})

    df = pd.DataFrame(data)
    return df.to_csv(index=False)


def generate_printable_report_html(
    analysis_record: Dict[str, Any],
    field_info: Dict[str, Any],
    health_distribution: Dict[str, float],
    moisture_distribution: Dict[str, float]
) -> str:
    """Generates a clean, modern printable HTML advisory dossier."""
    field_name = escape_html(str(field_info.get("name", "Agricultural Farm")))
    farmer_name = escape_html(str(field_info.get("farmer_name", "Farmer")))
    village = escape_html(str(field_info.get("village", "N/A")))
    mandal = escape_html(str(field_info.get("mandal", "N/A")))
    district = escape_html(str(field_info.get("district", "N/A")))
    crop = escape_html(str(field_info.get("crop", "Paddy")))
    sowing_date = escape_html(str(field_info.get("sowing_date", "N/A")))
    acres = escape_html(str(field_info.get("area_acres", "N/A")))

    mean_ndvi = _format_optional_number(analysis_record.get("mean_ndvi"))
    mean_ndmi = _format_optional_number(analysis_record.get("mean_ndmi"))
    mean_ndwi = _format_optional_number(analysis_record.get("mean_ndwi"))
    health_status = escape_html(str(analysis_record.get("health_status", "N/A")))
    moisture_status = escape_html(str(analysis_record.get("moisture_status", "N/A")))
    irrigation_rec = escape_html(str(analysis_record.get("irrigation_recommendation", "N/A")))
    advisory_text = escape_html(str(analysis_record.get("advisory_text", "N/A")))
    image_date = escape_html(str(analysis_record.get("satellite_image_date", "N/A")))
    scene_id = escape_html(str(analysis_record.get("satellite_scene_id", "N/A")))
    cloud_cover = escape_html(str(analysis_record.get("cloud_cover", "N/A")))
    data_source = escape_html(str(analysis_record.get("data_source", "Unspecified")))

    health_distribution_html = "".join(
        f"<li>{escape_html(str(label))}: {escape_html(str(value))}%</li>"
        for label, value in health_distribution.items()
    ) or "<li>No zonal health distribution is available for this analysis.</li>"
    moisture_distribution_html = "".join(
        f"<li>{escape_html(str(label))}: {escape_html(str(value))}%</li>"
        for label, value in moisture_distribution.items()
    ) or "<li>No zonal moisture distribution is available for this analysis.</li>"

    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"/>
    <title>AgriSense Field Advisory Dossier</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color: #1e293b; background: #fff; margin: 30px; line-height: 1.5; }}
        .header {{ border-bottom: 3px solid #10b981; padding-bottom: 12px; margin-bottom: 24px; display: flex; justify-content: space-between; align-items: flex-end; }}
        .logo {{ font-size: 26px; font-weight: 800; color: #047857; }}
        .subtitle {{ font-size: 13px; color: #64748b; margin-top: 2px; }}
        .badge {{ background: #ecfdf5; color: #059669; padding: 4px 10px; border-radius: 6px; font-weight: 600; font-size: 13px; border: 1px solid #a7f3d0; }}
        .section-title {{ font-size: 15px; font-weight: 700; color: #0f172a; border-left: 4px solid #10b981; padding-left: 8px; margin: 20px 0 10px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 16px; font-size: 13px; }}
        th, td {{ padding: 8px 12px; text-align: left; border: 1px solid #e2e8f0; }}
        th {{ background: #f8fafc; color: #475569; font-weight: 600; width: 35%; }}
        .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
        .card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; margin-bottom: 16px; }}
        .advisory-box {{ background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; padding: 16px; margin: 20px 0; }}
        .disclaimer {{ font-size: 11px; color: #64748b; background: #fffbeb; border: 1px solid #fef3c7; padding: 10px 14px; border-radius: 6px; margin-top: 24px; line-height: 1.4; }}
        .footer {{ font-size: 11px; color: #94a3b8; text-align: center; margin-top: 30px; border-top: 1px solid #e2e8f0; padding-top: 10px; }}
    </style>
</head>
<body>
    <div class="header">
        <div>
            <div class="logo">🌿 AgriSense AgroSat</div>
            <div class="subtitle">AI-Assisted Satellite-Based Crop Health and Water-Management Advisory System</div>
            <div class="subtitle">SEVA First Innovation Challenge | Theme: Samriddh Annadata, Samriddh Bharath</div>
        </div>
        <div class="badge">Field Analysis Report</div>
    </div>

    <div class="grid">
        <div>
            <div class="section-title">Farm & Farmer Profile</div>
            <table>
                <tr><th>Farmer Name</th><td>{farmer_name}</td></tr>
                <tr><th>Field Name</th><td>{field_name}</td></tr>
                <tr><th>Location</th><td>{village}, {mandal}, {district}</td></tr>
                <tr><th>Crop & Variety</th><td>{crop}</td></tr>
                <tr><th>Sowing Date</th><td>{sowing_date}</td></tr>
                <tr><th>Parcel Area</th><td>{acres} Acres</td></tr>
            </table>
        </div>
        <div>
            <div class="section-title">Copernicus Sentinel-2 Telemetry</div>
            <table>
                <tr><th>Satellite</th><td>Sentinel-2 (MSI L2A Harmonized)</td></tr>
                <tr><th>Image Capture Date</th><td>{image_date}</td></tr>
                <tr><th>Scene ID</th><td><small>{scene_id}</small></td></tr>
                <tr><th>Cloud Cover (%)</th><td>{cloud_cover}</td></tr>
                <tr><th>Data Source</th><td>{data_source}</td></tr>
                <tr><th>Mean NDVI (Health)</th><td><strong>{mean_ndvi}</strong> ({health_status})</td></tr>
                <tr><th>Mean NDMI (Moisture)</th><td><strong>{mean_ndmi}</strong> ({moisture_status})</td></tr>
                <tr><th>Mean NDWI (Waterlogging)</th><td>{mean_ndwi}</td></tr>
            </table>
        </div>
    </div>

    <div class="section-title">Actionable Agronomic Advisory</div>
    <div class="advisory-box">
        <div style="font-size: 16px; font-weight: 700; color: #065f46; margin-bottom: 6px;">
            💧 Recommended Action: {irrigation_rec}
        </div>
        <div style="font-size: 13.5px; color: #1e293b; line-height: 1.6;">
            {advisory_text}
        </div>
    </div>

    <div class="section-title">Spatial Health & Moisture Distribution</div>
    <div class="grid">
        <div class="card">
            <strong>NDVI Crop Health Distribution</strong>
            <ul style="margin: 8px 0 0 16px; font-size: 12.5px; padding: 0;">{health_distribution_html}</ul>
        </div>
        <div class="card">
            <strong>NDMI Moisture Stress Distribution</strong>
            <ul style="margin: 8px 0 0 16px; font-size: 12.5px; padding: 0;">{moisture_distribution_html}</ul>
        </div>
    </div>

    <div class="disclaimer">
        <strong>⚠️ Important Agronomic Disclaimer:</strong><br/>
        Satellite-based results provide an indication of crop condition. Field verification is recommended before major irrigation, fertilizer, pesticide, or insurance decisions. Optical satellite sensors can be influenced by atmospheric hazes, cloud shadow fringes, and mixed edge boundary pixels.
    </div>

    <div class="footer">
        Generated by AgriSense: AgroSat Platform | Data source is identified in the report above
    </div>
</body>
</html>
"""
    return html


def generate_saved_analysis_report_html(
    analysis_record: Dict[str, Any],
    field_info: Dict[str, Any],
) -> str:
    """Generates an HTML report directly from a saved field analysis."""

    def report_value(value: Any) -> str:
        if value is None or value == "":
            return "Not recorded"
        return escape_html(str(value))

    report_rows = [
        ("Registered field ID", analysis_record.get("field_id")),
        ("Field name", field_info.get("name")),
        ("Farmer", field_info.get("farmer_name")),
        ("Analysis date", format_display_date(analysis_record.get("analysis_date"))),
        ("Satellite image date", format_display_date(analysis_record.get("satellite_image_date"))),
        ("Scene ID", analysis_record.get("satellite_scene_id")),
        ("Cloud cover (%)", analysis_record.get("cloud_cover")),
        ("Mean NDVI", analysis_record.get("mean_ndvi")),
        ("Mean NDMI", analysis_record.get("mean_ndmi")),
        ("Mean NDWI", analysis_record.get("mean_ndwi")),
        ("Health status", analysis_record.get("health_status")),
        ("Moisture status", analysis_record.get("moisture_status")),
        ("Irrigation recommendation", analysis_record.get("irrigation_recommendation")),
        ("Advisory text", analysis_record.get("advisory_text")),
        ("Weather condition", analysis_record.get("weather_condition")),
    ]
    rows_html = "".join(
        f"<tr><th>{report_value(label)}</th><td>{report_value(value)}</td></tr>"
        for label, value in report_rows
    )

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"/>
    <title>AgriSense Saved Field Analysis</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color: #1e293b; background: #fff; margin: 30px; line-height: 1.5; }}
        h1 {{ color: #047857; border-bottom: 3px solid #10b981; padding-bottom: 12px; }}
        p {{ color: #475569; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; font-size: 13px; }}
        th, td {{ padding: 8px 12px; text-align: left; vertical-align: top; border: 1px solid #e2e8f0; }}
        th {{ background: #f8fafc; color: #475569; font-weight: 600; width: 30%; }}
    </style>
</head>
<body>
    <h1>AgriSense Field Analysis Report</h1>
    <p>Data source: Source not verified.</p>
    <table>{rows_html}</table>
</body>
</html>
"""
