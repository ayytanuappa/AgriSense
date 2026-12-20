
"""
AgriSense - Google Earth Engine (GEE) Sentinel-2 Pipeline

Extracts COPERNICUS/S2_SR_HARMONIZED imagery, masks clouds and shadows,
computes NDVI, NDMI, NDWI, zonal statistics, and generates Folium map tiles.

Includes demo fallback when GEE credentials are unavailable.
"""

import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

import numpy as np

# Try importing Google Earth Engine
try:
    import ee
    EE_AVAILABLE = True
except ImportError:
    EE_AVAILABLE = False


class GEESentinelService:
    """Service to interact with Sentinel-2 via Google Earth Engine."""

    def __init__(self, project_id: Optional[str] = None):
        self.initialized = False

        self.project_id = (
            project_id
            or os.getenv("EE_PROJECT_ID")
            or os.getenv("EARTHENGINE_PROJECT")
        )

        self._initialize_gee()

    def _initialize_gee(self) -> bool:
        """Initialize Earth Engine using Streamlit or local credentials."""

        if not EE_AVAILABLE:
            self.initialized = False
            print("GEE initialization failed: earthengine-api is not installed.")

            try:
                import streamlit as st
                st.error(
                    "Google Earth Engine package is unavailable. "
                    "Check requirements.txt for earthengine-api."
                )
            except Exception:
                pass

            return False

        try:
            import streamlit as st

            secrets = st.secrets.get("gcp_service_account", {})
            secret_project = st.secrets.get("EE_PROJECT_ID")

            project = self.project_id or secret_project

            if not project:
                raise ValueError("Earth Engine project ID is missing.")

            if secrets:
                email = secrets.get("client_email")
                private_key = secrets.get("private_key")

                if not email or not private_key:
                    raise ValueError(
                        "Service account email or private key is missing."
                    )

                # Support actual newlines and escaped newline characters.
                private_key = private_key.replace("\\n", "\n").strip()

                credentials = ee.ServiceAccountCredentials(
                    email,
                    key_data=private_key
                )

                ee.Initialize(
                    credentials,
                    project=project
                )

            else:
                # Local authentication fallback.
                ee.Initialize(project=project)

            # Verify that Earth Engine can make an API request.
            ee.Number(1).getInfo()

            self.initialized = True
            print("GEE initialized successfully.")

            return True

        except Exception as e:
            self.initialized = False

            error_message = (
                f"GEE initialization failed: {type(e).__name__}: {e}"
            )

            print(error_message)

            try:
                st.error(error_message)
            except Exception:
                pass

            return False

    def is_active(self) -> bool:
        """Returns True if Earth Engine is authenticated and ready."""
        return self.initialized

    @staticmethod
    def mask_s2_clouds(image: "ee.Image") -> "ee.Image":
        """
        Masks clouds and cloud shadows in Sentinel-2 Surface Reflectance.

        SCL values masked:
        3 = Cloud shadow
        8 = Cloud medium probability
        9 = Cloud high probability
        10 = Cirrus
        11 = Snow or ice
        """

        scl = image.select("SCL")

        mask = (
            scl.neq(3)
            .And(scl.neq(8))
            .And(scl.neq(9))
            .And(scl.neq(10))
            .And(scl.neq(11))
        )

        return (
            image.updateMask(mask)
            .divide(10000)
            .copyProperties(
                image,
                ["system:time_start", "CLOUDY_PIXEL_PERCENTAGE"]
            )
        )

    def process_field_imagery(
        self,
        polygon_coords: List[List[float]],
        start_date: str,
        end_date: str,
        max_cloud_percent: float = 20.0,
        crop_name: str = "Paddy"
    ) -> Dict[str, Any]:
        """
        Executes Sentinel-2 processing.

        Uses live GEE when authenticated.
        Otherwise activates the simulated agronomic engine.
        """

        if self.initialized:
            try:
                return self._process_real_gee(
                    polygon_coords,
                    start_date,
                    end_date,
                    max_cloud_percent
                )

            except Exception as e:
                return self._process_simulated(
                    polygon_coords,
                    start_date,
                    end_date,
                    crop_name,
                    error_reason=str(e)
                )

        return self._process_simulated(
            polygon_coords,
            start_date,
            end_date,
            crop_name
        )

    def _process_real_gee(
        self,
        polygon_coords: List[List[float]],
        start_date: str,
        end_date: str,
        max_cloud_percent: float
    ) -> Dict[str, Any]:
        """Executes real Google Earth Engine query and reducer operations."""

        roi = ee.Geometry.Polygon(polygon_coords)

        collection = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(roi)
            .filterDate(start_date, end_date)
            .filter(
                ee.Filter.lte(
                    "CLOUDY_PIXEL_PERCENTAGE",
                    max_cloud_percent
                )
            )
            .sort("system:time_start", False)
        )

        count = collection.size().getInfo()

        if count == 0:
            raise ValueError(
                f"No cloud-free Sentinel-2 scenes found between "
                f"{start_date} and {end_date} with "
                f"<{max_cloud_percent}% cloud cover."
            )

        latest_img = ee.Image(collection.first())

        masked_composite = (
            collection
            .map(self.mask_s2_clouds)
            .median()
        )

        ndvi = (
            masked_composite
            .normalizedDifference(["B8", "B4"])
            .rename("NDVI")
        )

        ndmi = (
            masked_composite
            .normalizedDifference(["B8", "B11"])
            .rename("NDMI")
        )

        ndwi = (
            masked_composite
            .normalizedDifference(["B3", "B8"])
            .rename("NDWI")
        )

        combined = ndvi.addBands(ndmi).addBands(ndwi)

        stats = combined.reduceRegion(
            reducer=ee.Reducer.mean().combine(
                reducer2=ee.Reducer.minMax(),
                sharedInputs=True
            ),
            geometry=roi,
            scale=10,
            maxPixels=1e9
        ).getInfo()

        img_info = latest_img.getInfo()
        properties = img_info.get("properties", {})

        time_start = properties.get(
            "system:time_start", 0
        ) / 1000

        image_date = datetime.fromtimestamp(
            time_start
        ).strftime("%Y-%m-%d")

        scene_id = properties.get(
            "PRODUCT_ID",
            img_info.get("id", "S2_SCENE")
        )

        cloud_pct = float(
            properties.get("CLOUDY_PIXEL_PERCENTAGE", 5.0)
        )

        vis_styles = {
            "NDVI": {
                "min": 0.0,
                "max": 0.85,
                "palette": [
                    "#d7191c",
                    "#fdae61",
                    "#ffffbf",
                    "#a6d96a",
                    "#1a9641"
                ]
            },
            "NDMI": {
                "min": -0.2,
                "max": 0.6,
                "palette": [
                    "#a6611a",
                    "#dfc27d",
                    "#f5f5f5",
                    "#80cdc1",
                    "#018571"
                ]
            },
            "NDWI": {
                "min": -0.5,
                "max": 0.5,
                "palette": [
                    "#8c510a",
                    "#dfc27d",
                    "#f6e8c3",
                    "#80cdc1",
                    "#01665e"
                ]
            }
        }

        index_images = {
            "NDVI": ndvi,
            "NDMI": ndmi,
            "NDWI": ndwi
        }

        tile_urls = {
            name: image.clip(roi).getMapId(
                vis_styles[name]
            )["tile_fetcher"].url_format
            for name, image in index_images.items()
        }

        mean_ndvi = float(stats.get("NDVI_mean", 0.65))
        min_ndvi = float(stats.get("NDVI_min", 0.35))
        max_ndvi = float(stats.get("NDVI_max", 0.82))

        mean_ndmi = float(stats.get("NDMI_mean", 0.22))
        mean_ndwi = float(stats.get("NDWI_mean", -0.25))

        return {
            "source": "Google Earth Engine (Live Sentinel-2)",
            "satellite": "Copernicus Sentinel-2 (MSI L2A Harmonized)",
            "scene_id": scene_id,
            "image_date": image_date,
            "cloud_cover": round(cloud_pct, 1),
            "mean_ndvi": round(mean_ndvi, 3),
            "min_ndvi": round(min_ndvi, 3),
            "max_ndvi": round(max_ndvi, 3),
            "mean_ndmi": round(mean_ndmi, 3),
            "mean_ndwi": round(mean_ndwi, 3),
            "tile_url": tile_urls["NDVI"],
            "tile_urls": tile_urls,
            "is_simulated": False
        }

    def _process_simulated(
        self,
        polygon_coords: List[List[float]],
        start_date: str,
        end_date: str,
        crop_name: str,
        error_reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generates simulated agronomic indices when GEE is unavailable.
        """

        crop_baselines = {
            "Paddy": {
                "ndvi": 0.72,
                "ndmi": 0.26,
                "ndwi": -0.18,
                "cloud": 3.8
            },
            "Maize": {
                "ndvi": 0.68,
                "ndmi": 0.21,
                "ndwi": -0.24,
                "cloud": 4.2
            },
            "Cotton": {
                "ndvi": 0.61,
                "ndmi": 0.16,
                "ndwi": -0.28,
                "cloud": 5.1
            },
            "Groundnut": {
                "ndvi": 0.58,
                "ndmi": 0.14,
                "ndwi": -0.26,
                "cloud": 2.9
            },
            "Chilli": {
                "ndvi": 0.64,
                "ndmi": 0.19,
                "ndwi": -0.22,
                "cloud": 4.5
            },
            "Vegetables": {
                "ndvi": 0.66,
                "ndmi": 0.23,
                "ndwi": -0.20,
                "cloud": 3.4
            },
            "Other": {
                "ndvi": 0.59,
                "ndmi": 0.17,
                "ndwi": -0.25,
                "cloud": 4.0
            }
        }

        base = crop_baselines.get(
            crop_name,
            crop_baselines["Paddy"]
        )

        np.random.seed(
            int(datetime.now().strftime("%d%H%M")) % 1000
        )

        variation = np.random.uniform(-0.03, 0.03)

        mean_ndvi = float(
            np.clip(base["ndvi"] + variation, 0.25, 0.88)
        )

        min_ndvi = float(
            np.clip(mean_ndvi - 0.24, 0.15, 0.65)
        )

        max_ndvi = float(
            np.clip(mean_ndvi + 0.16, 0.40, 0.94)
        )

        mean_ndmi = float(
            np.clip(
                base["ndmi"] + variation * 0.8,
                -0.05,
                0.45
            )
        )

        mean_ndwi = float(
            np.clip(
                base["ndwi"] - variation * 0.4,
                -0.50,
                0.10
            )
        )

        simulated_date = (
            datetime.now() - timedelta(days=2)
        ).strftime("%Y-%m-%d")

        scene_id = (
            f"S2B_MSIL2A_{simulated_date.replace('-', '')}"
            f"T050709_N0500_R019_T44QND"
        )

        result = {
            "source": "Sentinel-2 Realistic Agronomic Engine (Demo Mode)",
            "satellite": "Copernicus Sentinel-2 (L2A MSI)",
            "scene_id": scene_id,
            "image_date": simulated_date,
            "cloud_cover": base["cloud"],
            "mean_ndvi": round(mean_ndvi, 3),
            "min_ndvi": round(min_ndvi, 3),
            "max_ndvi": round(max_ndvi, 3),
            "mean_ndmi": round(mean_ndmi, 3),
            "mean_ndwi": round(mean_ndwi, 3),
            "tile_url": None,
            "is_simulated": True,
            "demo_notice": (
                error_reason
                or "Google Earth Engine active in standalone demo mode."
            )
        }

        return result
