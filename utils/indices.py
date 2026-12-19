"""
AgriSense - Satellite Indices Module
Implements Sentinel-2 Multispectral Indices for Crop Health, Moisture, and Waterlogging.
"""

from typing import Dict, Any
import numpy as np

# Metadata for each index including mathematical formulation and agricultural significance
INDEX_METADATA = {
    "NDVI": {
        "name": "Normalized Difference Vegetation Index",
        "formula": "(B8 - B4) / (B8 + B4)",
        "bands": ["B8 (NIR - 842nm)", "B4 (Red - 665nm)"],
        "resolution": "10 meters",
        "description": "Quantifies vegetation vigor, chlorophyll absorption, and canopy greenness.",
        "farmer_meaning": "Tells you how green and densely growing your crops are.",
        "range": [-1.0, 1.0],
        "palette": ["#d7191c", "#fdae61", "#ffffbf", "#a6d96a", "#1a9641"]
    },
    "NDMI": {
        "name": "Normalized Difference Moisture Index",
        "formula": "(B8 - B11) / (B8 + B11)",
        "bands": ["B8 (NIR - 842nm)", "B11 (SWIR1 - 1610nm)"],
        "resolution": "20 meters",
        "description": "Measures liquid water molecules stored inside crop leaf tissues and root-zone moisture tension.",
        "farmer_meaning": "Tells you how thirsty your crops are and if soil moisture is depleting.",
        "range": [-1.0, 1.0],
        "palette": ["#8c510a", "#d8b365", "#f6e8c3", "#c7eae5", "#5ab4ac", "#01665e"]
    },
    "NDWI": {
        "name": "Normalized Difference Water Index (McFeeters)",
        "formula": "(B3 - B8) / (B3 + B8)",
        "bands": ["B3 (Green - 560nm)", "B8 (NIR - 842nm)"],
        "resolution": "10 meters",
        "description": "Sensitive to surface water bodies, waterlogging, and excessive soil inundation.",
        "farmer_meaning": "Detects standing water pools or flood submergence that could choke plant roots.",
        "range": [-1.0, 1.0],
        "palette": ["#ffffcc", "#a1dab4", "#41b6c4", "#2c7fb8", "#253494"]
    }
}


def calculate_ndvi_numpy(b8: np.ndarray, b4: np.ndarray) -> np.ndarray:
    """Calculate NDVI from numpy arrays of NIR (B8) and Red (B4)."""
    denominator = b8 + b4
    ndvi = np.where(denominator != 0, (b8 - b4) / denominator, 0.0)
    return np.clip(ndvi, -1.0, 1.0)


def calculate_ndmi_numpy(b8: np.ndarray, b11: np.ndarray) -> np.ndarray:
    """Calculate NDMI from numpy arrays of NIR (B8) and SWIR1 (B11)."""
    denominator = b8 + b11
    ndmi = np.where(denominator != 0, (b8 - b11) / denominator, 0.0)
    return np.clip(ndmi, -1.0, 1.0)


def calculate_ndwi_numpy(b3: np.ndarray, b8: np.ndarray) -> np.ndarray:
    """Calculate NDWI from numpy arrays of Green (B3) and NIR (B8)."""
    denominator = b3 + b8
    ndwi = np.where(denominator != 0, (b3 - b8) / denominator, 0.0)
    return np.clip(ndwi, -1.0, 1.0)
