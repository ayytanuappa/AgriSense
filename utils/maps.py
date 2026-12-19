"""
AgriSense - Interactive Folium Mapping Module
Zero-Watermark High-Resolution Satellite & Clean Colormapped NDVI Layers
"""

from typing import List, Dict, Any, Optional
import folium
from folium import plugins
from branca.element import MacroElement
from jinja2 import Template
import numpy as np


class _DrawnItemsBridge(MacroElement):
    _template = Template("""
        {% macro script(this, kwargs) %}
        window.drawnItems = drawnItems;
        {% endmacro %}
    """)


def create_field_map(
    center_lat: float,
    center_lon: float,
    zoom_start: int = 16,
    polygon_coords: Optional[List[List[float]]] = None,
    grid_cells: Optional[List[Dict[str, Any]]] = None,
    active_layer: str = "NDVI",
    enable_draw: bool = False,
    drawn_boundaries: Optional[List[List[List[float]]]] = None,
    gee_tile_url: Optional[str] = None
) -> folium.Map:
    """
    Creates an interactive map using clean Esri World Imagery (No Watermark/API keys),
    field boundaries, and vibrant NDVI/NDMI health zone polygons.
    """
    # 1. Initialize map centered on field
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=zoom_start,
        tiles=None,
        control_scale=False,
        prefer_canvas=True
    )

    # 2. Add High-Resolution Esri World Imagery (Public, Free, Zero Watermark)
    folium.TileLayer(
        tiles="https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Satellite Imagery",
        overlay=False,
        control=False
    ).add_to(m)

    # Clean OpenStreetMap alternative
    folium.TileLayer(
        tiles="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        attr="OpenStreetMap",
        name="Streets / Villages",
        overlay=False,
        control=True
    ).add_to(m)

    # 3. Add Live GEE Tile Overlay if authenticated
    if gee_tile_url:
        folium.TileLayer(
            tiles=gee_tile_url,
            attr="Google Earth Engine - Copernicus Sentinel-2",
            name=f"Live Sentinel-2 {active_layer}",
            overlay=True,
            control=True,
            opacity=0.8
        ).add_to(m)

    # 4. Add Color-coded NDVI Health Zones (Vibrant Colormap matching Picture 1 & 2)
    if grid_cells:
        zone_group = folium.FeatureGroup(name="Crop Health Zones", show=True)
        for cell in grid_cells:
            coords = cell["coords"]
            index_name = active_layer.upper()
            val = cell.get(index_name.lower(), cell.get("ndvi", 0.72))
            if index_name == "NDMI":
                if val >= 0.30:
                    color, status = "#06b6d4", "Good Moisture"
                elif val >= 0.10:
                    color, status = "#eab308", "Moderate Moisture"
                elif val >= 0.00:
                    color, status = "#f97316", "Possible Water Stress"
                else:
                    color, status = "#ef4444", "High Water-Stress Risk"
            elif index_name == "NDWI":
                if val >= 0.05:
                    color, status = "#ef4444", "Waterlogging"
                elif val >= -0.10:
                    color, status = "#06b6d4", "Saturated Soil"
                else:
                    color, status = "#10b981", "Well Drained"
            else:
                color = cell.get("color", "#10b981")
                status = cell.get("status", "Healthy")

            # Convert to [lat, lon] for folium
            folium_coords = [[pt[1], pt[0]] for pt in coords]

            tooltip_html = f"""
            <div style="font-family: -apple-system, sans-serif; font-size: 12px; padding: 4px; line-height: 1.4;">
                <strong style="color: {color};">● {status}</strong><br/>
                <b>{index_name}:</b> {val:.2f}<br/>
                <b>Zone:</b> {cell.get('zone_name', 'Sub-plot')}
            </div>
            """

            folium.Polygon(
                locations=folium_coords,
                color=color,
                weight=1.5,
                fill=True,
                fill_color=color,
                fill_opacity=0.72,
                tooltip=folium.Tooltip(tooltip_html, sticky=True)
            ).add_to(zone_group)
        zone_group.add_to(m)

    # 5. Add Field Boundary with glowing white/cyan border
    if polygon_coords:
        folium_poly = [[pt[1], pt[0]] for pt in polygon_coords]

        if not (enable_draw and drawn_boundaries):
            folium.Polygon(
                locations=folium_poly,
                color="#ffffff",
                weight=3,
                fill=False,
                tooltip="Farm Boundary (Field 1 • 6.8 acres)"
            ).add_to(m)

        # Centroid Marker
        folium.CircleMarker(
            location=[center_lat, center_lon],
            radius=5,
            color="#ffffff",
            fill=True,
            fill_color="#00e599",
            fill_opacity=1.0,
            tooltip="Center Point"
        ).add_to(m)

        # Auto-fit bounds so the farm is perfectly centered and zoomed
        lats = [pt[1] for pt in polygon_coords]
        lons = [pt[0] for pt in polygon_coords]
        m.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=[20, 20])

    # 6. Optional Draw plugin for custom boundary selection
    if enable_draw:
        drawn_items = folium.FeatureGroup(name="Drawn Boundaries")
        for boundary in drawn_boundaries or []:
            folium.Polygon(
                locations=[[point[1], point[0]] for point in boundary],
                color="#ffffff",
                weight=3,
                fill=False,
            ).add_to(drawn_items)
        drawn_items.add_to(m)

        plugins.Draw(
            feature_group=drawn_items,
            export=False,
            filename="field_boundary.geojson",
            position="topleft",
            draw_options={
                "polyline": False,
                "circle": False,
                "rectangle": True,
                "circlemarker": False,
                "marker": False,
                "polygon": {"shapeOptions": {"color": "#00e599", "weight": 2, "fillOpacity": 0.2}}
            }
        ).add_to(m)
        m.add_child(_DrawnItemsBridge())

    # CSS to hide watermarks and keep the map clean
    clean_map_css = """
    <style>
        .leaflet-control-attribution {
            background: rgba(0, 0, 0, 0.45) !important;
            color: #FFFFFF !important;
            font-size: 9px !important;
            border-radius: 4px !important;
            padding: 2px 6px !important;
        }
        .leaflet-control-attribution a {
            color: #FFFFFF !important;
            text-decoration: none !important;
        }
    </style>
    """
    m.get_root().html.add_child(folium.Element(clean_map_css))

    return m


def generate_simulated_field_grid(
    polygon_coords: List[List[float]],
    mean_ndvi: float = 0.72,
    mean_ndmi: float = 0.22,
    mean_ndwi: float = -0.22,
    rows: int = 7,
    cols: int = 9
) -> List[Dict[str, Any]]:
    """
    Subdivides the farm boundary into realistic health zones matching Reference Picture 1:
    - Lush Green Healthy Canopy on North/West
    - Moderate Yellow Transition in Middle
    - Stressed Red/Orange Zone on South-East sector
    """
    # Analysis values can be None when no verified live satellite analysis exists.
    # This function generates a simulated visualization, so use its documented
    # fallback values rather than performing arithmetic with None.
    mean_ndvi = 0.72 if mean_ndvi is None else float(mean_ndvi)
    mean_ndmi = 0.22 if mean_ndmi is None else float(mean_ndmi)
    mean_ndwi = -0.22 if mean_ndwi is None else float(mean_ndwi)

    coords_np = np.array(polygon_coords)
    min_lon, min_lat = coords_np[:, 0].min(), coords_np[:, 1].min()
    max_lon, max_lat = coords_np[:, 0].max(), coords_np[:, 1].max()

    d_lon = (max_lon - min_lon) / cols
    d_lat = (max_lat - min_lat) / rows

    grid_cells = []
    np.random.seed(42)

    for r in range(rows):
        for c in range(cols):
            cell_min_lon = min_lon + c * d_lon
            cell_max_lon = cell_min_lon + d_lon
            cell_min_lat = min_lat + r * d_lat
            cell_max_lat = cell_min_lat + d_lat

            # Gradient: healthy green on north/west, stressed red on south-east corner (matching Picture 1)
            dist_to_se = (c / cols) * 0.65 - (r / rows) * 0.45
            noise = np.random.uniform(-0.04, 0.04)

            cell_ndvi = float(np.clip(mean_ndvi - dist_to_se + noise, 0.15, 0.92))
            cell_ndmi = float(np.clip(mean_ndmi - dist_to_se * 0.18 + noise * 0.3, -0.5, 0.8))
            cell_ndwi = float(np.clip(mean_ndwi + dist_to_se * 0.15 - noise * 0.3, -1.0, 1.0))

            # 5-tier classification matching Reference Picture 2
            if cell_ndvi >= 0.70:
                color = "#10b981"  # Emerald Green (Healthy)
                status = "Healthy (0.8 - 1.0)"
            elif cell_ndvi >= 0.55:
                color = "#22c55e"  # Light Green (Good)
                status = "Good (0.6 - 0.8)"
            elif cell_ndvi >= 0.38:
                color = "#eab308"  # Yellow (Moderate)
                status = "Moderate (0.4 - 0.6)"
            elif cell_ndvi >= 0.22:
                color = "#f97316"  # Orange (Stressed)
                status = "Stressed (0.2 - 0.4)"
            else:
                color = "#ef4444"  # Red (Severe)
                status = "Severe (<0.2)"

            cell_polygon = [
                [cell_min_lon, cell_min_lat],
                [cell_max_lon, cell_min_lat],
                [cell_max_lon, cell_max_lat],
                [cell_min_lon, cell_max_lat],
                [cell_min_lon, cell_min_lat]
            ]

            grid_cells.append({
                "coords": cell_polygon,
                "ndvi": round(cell_ndvi, 2),
                "ndmi": round(cell_ndmi, 2),
                "ndwi": round(cell_ndwi, 2),
                "color": color,
                "status": status,
                "zone_name": f"Sub-plot ({r+1},{c+1})"
            })

    return grid_cells
