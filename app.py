import html
from datetime import datetime
from urllib.parse import urlparse

import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

st.set_page_config(
    page_title="California HomeVal — House Price Estimator",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

API_URL = "https://house-price-prediction-api-92o3.onrender.com"

# Reference medians from the California Housing dataset (housing.csv)
CA_DATASET_MEDIAN = 179_700
OCEAN_MEDIANS = {
    "<1H OCEAN": 214_850,
    "INLAND": 108_500,
    "ISLAND": 414_700,
    "NEAR BAY": 233_800,
    "NEAR OCEAN": 229_450,
}

OCEAN_LABELS = {
    "<1H OCEAN": "<1H OCEAN · Within 1 hour of the coast",
    "INLAND": "INLAND · Central Valley & inland regions",
    "NEAR BAY": "NEAR BAY · San Francisco Bay Area",
    "NEAR OCEAN": "NEAR OCEAN · Direct coastal access",
    "ISLAND": "ISLAND · Catalina & coastal islands",
}

CA_REFERENCE_CITIES = [
    {"city": "San Francisco", "lat": 37.7749, "lon": -122.4194, "zone": "NEAR BAY"},
    {"city": "San Jose", "lat": 37.3382, "lon": -121.8863, "zone": "<1H OCEAN"},
    {"city": "Sacramento", "lat": 38.5816, "lon": -121.4944, "zone": "INLAND"},
    {"city": "Fresno", "lat": 36.7378, "lon": -119.7871, "zone": "INLAND"},
    {"city": "Santa Barbara", "lat": 34.4208, "lon": -119.6982, "zone": "NEAR OCEAN"},
    {"city": "Los Angeles", "lat": 34.0522, "lon": -118.2437, "zone": "<1H OCEAN"},
    {"city": "San Diego", "lat": 32.7157, "lon": -117.1611, "zone": "NEAR OCEAN"},
]

PRESETS = {
    "los_angeles": {
        "label": "🌴 Los Angeles",
        "caption": "Westside · <1H Ocean",
        "longitude": -118.39,
        "latitude": 34.12,
        "housing_median_age": 29,
        "total_rooms": 6447,
        "total_bedrooms": 1012,
        "population": 2184,
        "households": 960,
        "median_income": 8.28,
        "ocean_proximity": "<1H OCEAN",
    },
    "bay_area": {
        "label": "🌉 Bay Area",
        "caption": "Berkeley Hills · Near Bay",
        "longitude": -122.23,
        "latitude": 37.88,
        "housing_median_age": 41,
        "total_rooms": 880,
        "total_bedrooms": 129,
        "population": 322,
        "households": 126,
        "median_income": 8.3252,
        "ocean_proximity": "NEAR BAY",
    },
    "sacramento": {
        "label": "🌾 Sacramento",
        "caption": "Central Valley · Inland",
        "longitude": -121.49,
        "latitude": 38.58,
        "housing_median_age": 32,
        "total_rooms": 2150,
        "total_bedrooms": 430,
        "population": 1180,
        "households": 420,
        "median_income": 3.40,
        "ocean_proximity": "INLAND",
    },
    "san_diego": {
        "label": "🏖️ San Diego",
        "caption": "Coastal · Near Ocean",
        "longitude": -117.25,
        "latitude": 32.80,
        "housing_median_age": 25,
        "total_rooms": 2650,
        "total_bedrooms": 490,
        "population": 1240,
        "households": 485,
        "median_income": 5.60,
        "ocean_proximity": "NEAR OCEAN",
    },
}


def inject_styles() -> None:
    """Apply modern, theme-adaptive CSS tokens and component styling."""
    st.markdown(
        """
        <style>
        :root {
            color-scheme: light dark;
            --hv-accent: #2563eb;
            --hv-accent-2: #0ea5e9;
            --hv-emerald: #10b981;
            --hv-amber: #f59e0b;
            --hv-border: rgba(148, 163, 184, 0.24);
            --hv-surface: rgba(148, 163, 184, 0.08);
            --hv-surface-strong: rgba(148, 163, 184, 0.14);
            --hv-radius: 16px;
        }

        .block-container {
            max-width: 1220px;
            padding-top: 1.75rem;
            padding-bottom: 3rem;
        }

        /* Hero Header */
        .hv-hero {
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #0f3a5d 100%);
            border: 1px solid rgba(56, 189, 248, 0.28);
            border-radius: 20px;
            padding: 1.65rem 1.9rem;
            margin-bottom: 1.25rem;
            color: #f8fafc;
            box-shadow: 0 14px 34px rgba(2, 6, 23, 0.28);
        }

        .hv-hero-top {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: flex-start;
            gap: 1rem;
        }

        .hv-eyebrow {
            display: inline-block;
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #7dd3fc;
            background: rgba(56, 189, 248, 0.14);
            border: 1px solid rgba(56, 189, 248, 0.3);
            padding: 0.25rem 0.65rem;
            border-radius: 999px;
            margin-bottom: 0.6rem;
        }

        .hv-title {
            margin: 0;
            font-size: clamp(1.55rem, 2.5vw, 2.15rem);
            font-weight: 700;
            line-height: 1.2;
            color: #ffffff;
        }

        .hv-subtitle {
            margin: 0.45rem 0 0;
            font-size: 0.98rem;
            line-height: 1.5;
            color: #cbd5e1;
            max-width: 68ch;
        }

        .hv-status-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.45rem 0.85rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            white-space: nowrap;
        }

        .hv-status-online {
            background: rgba(16, 185, 129, 0.16);
            border: 1px solid rgba(52, 211, 153, 0.45);
            color: #a7f3d0;
        }

        .hv-status-offline {
            background: rgba(244, 63, 94, 0.18);
            border: 1px solid rgba(251, 113, 133, 0.45);
            color: #fecdd3;
        }

        .hv-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
        }

        .hv-dot-online { background: #34d399; }
        .hv-dot-offline { background: #fb7185; }

        /* Section headers & helper badges */
        .hv-section-title {
            font-size: 1.02rem;
            font-weight: 700;
            margin: 0 0 0.2rem;
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }

        .hv-section-desc {
            font-size: 0.84rem;
            opacity: 0.78;
            margin: 0 0 0.85rem;
        }

        .hv-inline-hint {
            font-size: 0.8rem;
            padding: 0.35rem 0.65rem;
            border-radius: 8px;
            background: var(--hv-surface);
            border: 1px solid var(--hv-border);
            margin-top: -0.35rem;
            margin-bottom: 0.65rem;
        }

        /* Snapshot stats strip */
        .hv-stat-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.65rem;
            margin-top: 0.65rem;
        }

        .hv-stat-box {
            background: var(--hv-surface);
            border: 1px solid var(--hv-border);
            border-radius: 12px;
            padding: 0.7rem 0.8rem;
        }

        .hv-stat-label {
            font-size: 0.73rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            opacity: 0.72;
            margin-bottom: 0.2rem;
        }

        .hv-stat-val {
            font-size: 1.02rem;
            font-weight: 700;
        }

        /* Valuation result card */
        .hv-result-card {
            background: linear-gradient(145deg, rgba(16, 185, 129, 0.14), rgba(14, 165, 233, 0.12));
            border: 1px solid rgba(52, 211, 153, 0.45);
            border-radius: var(--hv-radius);
            padding: 1.35rem 1.4rem;
            margin-top: 0.5rem;
        }

        .hv-result-eyebrow {
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #34d399;
            margin-bottom: 0.35rem;
        }

        .hv-result-price {
            font-size: clamp(2rem, 3.2vw, 2.65rem);
            font-weight: 800;
            line-height: 1.1;
            margin: 0.15rem 0 0.6rem;
        }

        .hv-tier-badge {
            display: inline-block;
            font-size: 0.78rem;
            font-weight: 600;
            padding: 0.25rem 0.65rem;
            border-radius: 999px;
            background: rgba(56, 189, 248, 0.16);
            border: 1px solid rgba(56, 189, 248, 0.38);
            margin-bottom: 0.85rem;
        }

        .hv-compare-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.85rem;
            padding: 0.45rem 0;
            border-top: 1px solid var(--hv-border);
        }

        .hv-placeholder-card {
            background: var(--hv-surface);
            border: 1px dashed var(--hv-border);
            border-radius: var(--hv-radius);
            padding: 1.35rem;
            text-align: center;
            margin-top: 0.5rem;
        }

        .hv-map-legend {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 0.5rem 1rem;
            font-size: 0.8rem;
            padding: 0.5rem 0.75rem;
            margin-top: 0.45rem;
            border-radius: 10px;
            background: var(--hv-surface);
            border: 1px solid var(--hv-border);
        }

        .hv-legend-items {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 0.85rem;
        }

        .hv-legend-item {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
        }

        .hv-pin-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #ef4444;
            border: 2px solid #ffffff;
            box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.45);
            display: inline-block;
        }

        .hv-city-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #1d4ed8;
            border: 1.5px solid #ffffff;
            display: inline-block;
        }

        /* Primary CTA button polish */
        div[data-testid="stButton"] > button[kind="primary"] {
            border-radius: 12px;
            font-weight: 700;
            padding: 0.7rem 1.25rem;
            font-size: 1rem;
            border: none;
            background: linear-gradient(135deg, #2563eb 0%, #0ea5e9 100%);
            color: #ffffff;
            box-shadow: 0 8px 20px rgba(37, 99, 235, 0.3);
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }

        div[data-testid="stButton"] > button[kind="primary"]:hover {
            transform: translateY(-1px);
            box-shadow: 0 10px 24px rgba(14, 165, 233, 0.38);
        }

        div[data-testid="stButton"] > button[kind="secondary"] {
            border-radius: 12px;
            border: 1px solid var(--hv-border);
            transition: border-color 0.15s ease, background-color 0.15s ease;
        }

        div[data-testid="stButton"] > button[kind="secondary"]:hover {
            border-color: rgba(56, 189, 248, 0.55);
        }

        @media (max-width: 768px) {
            .hv-stat-grid {
                grid-template-columns: 1fr;
            }
            .hv-hero {
                padding: 1.25rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_state() -> None:
    """Initialize session state with a realistic default neighborhood."""
    default = PRESETS["los_angeles"]
    defaults = {
        "longitude": default["longitude"],
        "latitude": default["latitude"],
        "housing_median_age": default["housing_median_age"],
        "total_rooms": default["total_rooms"],
        "total_bedrooms": default["total_bedrooms"],
        "population": default["population"],
        "households": default["households"],
        "median_income": default["median_income"],
        "ocean_proximity": default["ocean_proximity"],
        "api_base_url": API_URL,
        "latest_result": None,
        "prediction_history": [],
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def apply_preset(preset_key: str) -> None:
    """Load a neighborhood preset into widget session state."""
    preset = PRESETS[preset_key]
    for field in (
        "longitude",
        "latitude",
        "housing_median_age",
        "total_rooms",
        "total_bedrooms",
        "population",
        "households",
        "median_income",
        "ocean_proximity",
    ):
        st.session_state[field] = preset[field]


def check_api_health(api_base: str) -> tuple[bool, str]:
    """Check whether the Flask prediction API is reachable and ready."""
    try:
        resp = requests.get(f"{api_base.rstrip('/')}/health", timeout=1.5)
        if resp.ok:
            data = resp.json()
            if data.get("model_loaded") and data.get("pipeline_loaded"):
                return True, "API Online · Model Ready"
            return False, "API Online · Model Not Loaded"
        return False, f"API Error ({resp.status_code})"
    except requests.exceptions.RequestException:
        return False, "API Offline"


def classify_price_tier(price: float) -> str:
    """Return a plain-English tier label based on California dataset distribution."""
    if price < 120_000:
        return "Affordable / Entry-Level"
    if price < 180_000:
        return "Below State Median"
    if price < 265_000:
        return "Mid-to-Upper Market"
    if price < 400_000:
        return "High-Value Neighborhood"
    return "Premium / Luxury Tier"


def format_delta_pct(value: float, benchmark: float) -> str:
    """Format percentage difference relative to a benchmark."""
    diff_pct = ((value - benchmark) / benchmark) * 100
    sign = "+" if diff_pct >= 0 else ""
    return f"{sign}{diff_pct:.1f}%"


def parse_error_message(response: requests.Response) -> str:
    """Extract a readable error string from an HTTP error response."""
    try:
        payload = response.json()
        if isinstance(payload, dict):
            missing = payload.get("missing_fields")
            if missing:
                return f"{payload.get('error', 'Missing fields')}: {', '.join(missing)}"
            return str(payload.get("error", "Prediction failed."))
    except ValueError:
        pass
    return f"Prediction failed (HTTP {response.status_code})."


def is_valid_http_url(url: str) -> bool:
    """Validate that a user-supplied API URL uses http or https with a host."""
    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def build_location_deck(
    latitude: float,
    longitude: float,
    ocean_proximity: str,
    median_income: float,
    map_scope: str,
) -> pdk.Deck:
    """Build a clear, full-color Carto Voyager map centered on the property."""
    selected_df = pd.DataFrame(
        [
            {
                "name": "Selected Neighborhood",
                "details": (
                    f"{ocean_proximity} · Income ${median_income * 10_000:,.0f}/yr"
                ),
                "lat": latitude,
                "lon": longitude,
                "coords": f"{latitude:.4f}°N, {longitude:.4f}°W",
            }
        ]
    )

    cities_df = pd.DataFrame(
        [
            {
                "name": city["city"],
                "details": f"Reference City · {city['zone']}",
                "lat": city["lat"],
                "lon": city["lon"],
                "coords": f"{city['lat']:.2f}°N, {city['lon']:.2f}°W",
            }
            for city in CA_REFERENCE_CITIES
        ]
    )

    halo_layer = pdk.Layer(
        "ScatterplotLayer",
        data=selected_df,
        get_position="[lon, lat]",
        get_radius=4500,
        radius_min_pixels=18,
        radius_max_pixels=30,
        get_fill_color=[37, 99, 235, 48],
        get_line_color=[37, 99, 235, 190],
        stroked=True,
        line_width_min_pixels=2,
    )

    selected_pin_layer = pdk.Layer(
        "ScatterplotLayer",
        data=selected_df,
        get_position="[lon, lat]",
        get_radius=1200,
        radius_min_pixels=8,
        radius_max_pixels=13,
        get_fill_color=[239, 68, 68, 245],
        get_line_color=[255, 255, 255, 255],
        stroked=True,
        line_width_min_pixels=2.5,
        pickable=True,
    )

    city_layer = pdk.Layer(
        "ScatterplotLayer",
        data=cities_df,
        get_position="[lon, lat]",
        get_radius=1500,
        radius_min_pixels=5,
        radius_max_pixels=8,
        get_fill_color=[29, 78, 216, 210],
        get_line_color=[255, 255, 255, 230],
        stroked=True,
        line_width_min_pixels=1.5,
        pickable=True,
    )

    city_label_layer = pdk.Layer(
        "TextLayer",
        data=cities_df,
        get_position="[lon, lat]",
        get_text="name",
        get_size=12,
        get_color=[15, 23, 42, 235],
        get_background_color=[255, 255, 255, 210],
        background=True,
        background_padding=[5, 2],
        get_pixel_offset=[0, -16],
        get_alignment_baseline="'bottom'",
    )

    is_state_view = map_scope == "California Overview"
    view_state = pdk.ViewState(
        latitude=36.75 if is_state_view else latitude,
        longitude=-119.65 if is_state_view else longitude,
        zoom=5.1 if is_state_view else 9.2,
        pitch=0,
    )

    return pdk.Deck(
        map_provider="carto",
        map_style=pdk.map_styles.CARTO_ROAD,
        initial_view_state=view_state,
        layers=[city_layer, city_label_layer, halo_layer, selected_pin_layer],
        tooltip={
            "html": "<b>{name}</b><br/>{details}<br/><span style='opacity:0.8'>{coords}</span>",
            "style": {
                "backgroundColor": "#0f172a",
                "color": "#f8fafc",
                "borderRadius": "8px",
                "padding": "6px 10px",
                "fontSize": "12px",
            },
        },
    )


def main() -> None:
    inject_styles()
    init_state()

    with st.sidebar:
        st.subheader("⚙️ Connection Settings")
        api_input = st.text_input(
            "Flask API Base URL",
            value=st.session_state["api_base_url"],
            help="Base URL of your running Flask API (default: http://127.0.0.1:5000).",
        )
        if is_valid_http_url(api_input):
            st.session_state["api_base_url"] = api_input.strip().rstrip("/")
        else:
            st.warning("Enter a valid http:// or https:// URL.")

        st.divider()
        st.markdown(
            "**About the Model**\n\n"
            "Predictions are generated via your Flask REST API using a trained "
            "Random Forest model on the California Housing census block dataset "
            "(20,640 block groups)."
        )

    api_base = st.session_state["api_base_url"]
    api_online, api_status_text = check_api_health(api_base)
    status_class = "hv-status-online" if api_online else "hv-status-offline"
    dot_class = "hv-dot-online" if api_online else "hv-dot-offline"

    # Hero Section
    st.markdown(
        f"""
        <div class="hv-hero">
            <div class="hv-hero-top">
                <div>
                    <span class="hv-eyebrow">California Real Estate Valuation</span>
                    <h1 class="hv-title">🏡 California House Price Predictor</h1>
                    <p class="hv-subtitle">
                        Pick a California neighborhood preset or customize the location, income, and housing
                        block details below to estimate the median home value.
                    </p>
                </div>
                <div class="hv-status-pill {status_class}">
                    <span class="hv-dot {dot_class}"></span>
                    <span>{html.escape(api_status_text)}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not api_online:
        st.warning(
            f"The Flask prediction service at `{api_base}` is currently unreachable. "
            "Start it in another terminal with `python flask_api/app.py` before running a prediction."
        )

    # Quick Presets Row
    st.markdown("**Quick Neighborhood Examples** — click any city to prefill realistic California values:")
    preset_cols = st.columns(len(PRESETS))
    for col, (key, preset) in zip(preset_cols, PRESETS.items()):
        with col:
            st.button(
                f"{preset['label']}\n{preset['caption']}",
                key=f"preset_{key}",
                on_click=apply_preset,
                args=(key,),
                width="stretch",
            )

    st.write("")

    # Main 2-column workspace
    left_col, right_col = st.columns([1.45, 1.0], gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown(
                '<div class="hv-section-title">📍 1. Location & Coastal Proximity</div>'
                '<div class="hv-section-desc">Where in California the neighborhood block is located.</div>',
                unsafe_allow_html=True,
            )

            ocean_proximity = st.selectbox(
                "Ocean Proximity",
                options=list(OCEAN_LABELS.keys()),
                format_func=lambda k: OCEAN_LABELS[k],
                key="ocean_proximity",
                help="How close the neighborhood is to the Pacific Ocean or San Francisco Bay. Coastal areas typically command higher values.",
            )

            loc_c1, loc_c2 = st.columns(2)
            with loc_c1:
                latitude = st.number_input(
                    "Latitude (°N)",
                    min_value=32.0,
                    max_value=42.5,
                    step=0.05,
                    format="%.4f",
                    key="latitude",
                    help="North–South coordinate in California (San Diego ~32.7, Los Angeles ~34.1, San Francisco ~37.8).",
                )
            with loc_c2:
                longitude = st.number_input(
                    "Longitude (°W)",
                    min_value=-125.0,
                    max_value=-114.0,
                    step=0.05,
                    format="%.4f",
                    key="longitude",
                    help="East–West coordinate in California (San Francisco ~-122.4, Los Angeles ~-118.2).",
                )

        with st.container(border=True):
            st.markdown(
                '<div class="hv-section-title">💵 2. Income, Home Age & Population</div>'
                '<div class="hv-section-desc">Economic profile and size of the surrounding census block group.</div>',
                unsafe_allow_html=True,
            )

            inc_c1, inc_c2 = st.columns(2)
            with inc_c1:
                median_income = st.number_input(
                    "Median Income (in $10,000s)",
                    min_value=0.0,
                    max_value=20.0,
                    step=0.1,
                    format="%.4f",
                    key="median_income",
                    help="Dataset stores income in tens of thousands of USD (e.g., 5.0 = $50,000/yr, 8.28 = $82,800/yr).",
                )
                annual_income_usd = median_income * 10_000
                st.markdown(
                    f'<div class="hv-inline-hint">Equals <strong>${annual_income_usd:,.0f}</strong> / year median household income</div>',
                    unsafe_allow_html=True,
                )
            with inc_c2:
                housing_median_age = st.number_input(
                    "Housing Median Age (years)",
                    min_value=0,
                    max_value=100,
                    step=1,
                    key="housing_median_age",
                    help="Typical age of homes in this block (1 = newly built, 52+ = established historic neighborhoods).",
                )

            pop_c1, pop_c2 = st.columns(2)
            with pop_c1:
                population = st.number_input(
                    "Block Population",
                    min_value=0,
                    step=25,
                    key="population",
                    help="Total residents living within this census block group (California median: ~1,166).",
                )
            with pop_c2:
                households = st.number_input(
                    "Total Households",
                    min_value=0,
                    step=10,
                    key="households",
                    help="Total occupied housing units/families in this block group (California median: ~409).",
                )

        with st.container(border=True):
            st.markdown(
                '<div class="hv-section-title">🏘️ 3. Neighborhood Housing Stock</div>'
                '<div class="hv-section-desc">Total rooms and bedrooms across all homes in this block group.</div>',
                unsafe_allow_html=True,
            )

            room_c1, room_c2 = st.columns(2)
            with room_c1:
                total_rooms = st.number_input(
                    "Total Rooms (all homes in block)",
                    min_value=0,
                    step=50,
                    key="total_rooms",
                    help="Sum of all rooms across homes in the block group (California median: ~2,127).",
                )
            with room_c2:
                total_bedrooms = st.number_input(
                    "Total Bedrooms (all homes in block)",
                    min_value=0,
                    step=20,
                    key="total_bedrooms",
                    help="Sum of all bedrooms across homes in the block group (California median: ~435).",
                )

            if total_bedrooms > total_rooms:
                st.warning(
                    "Total bedrooms exceeds total rooms — double-check your inputs for a realistic estimate."
                )

        predict_clicked = st.button(
            "✨ Predict House Price",
            type="primary",
            width="stretch",
        )

    # Derived intuitive metrics for the right column
    rooms_per_home = (total_rooms / households) if households > 0 else 0.0
    people_per_home = (population / households) if households > 0 else 0.0
    bedroom_ratio = (total_bedrooms / total_rooms * 100) if total_rooms > 0 else 0.0

    # Handle Prediction Request
    if predict_clicked:
        input_data = {
            "longitude": float(longitude),
            "latitude": float(latitude),
            "housing_median_age": int(housing_median_age),
            "total_rooms": int(total_rooms),
            "total_bedrooms": int(total_bedrooms),
            "population": int(population),
            "households": int(households),
            "median_income": float(median_income),
            "ocean_proximity": ocean_proximity,
        }

        try:
            with st.spinner("Calculating property valuation..."):
                response = requests.post(
                    f"{api_base.rstrip('/')}/predict",
                    json=input_data,
                    timeout=30,
                )

            if response.ok:
                result = response.json()
                prediction = float(result["predicted_house_price"])
                st.session_state["latest_result"] = {
                    "price": prediction,
                    "inputs": input_data,
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                }
                history_entry = {
                    "Time": datetime.now().strftime("%H:%M:%S"),
                    "Location": f"({latitude:.2f}, {longitude:.2f})",
                    "Coastal Zone": ocean_proximity,
                    "Income ($/yr)": f"${median_income * 10_000:,.0f}",
                    "Age (yrs)": housing_median_age,
                    "Rooms/Home": round(rooms_per_home, 1),
                    "Predicted Price": f"${prediction:,.2f}",
                }
                st.session_state["prediction_history"].insert(0, history_entry)
                st.session_state["prediction_history"] = st.session_state["prediction_history"][:6]
            else:
                st.error(parse_error_message(response))

        except requests.exceptions.ConnectionError:
            st.error(
                f"Unable to connect to the Flask API at `{api_base}`. "
                "Make sure `python flask_api/app.py` is running."
            )
        except requests.exceptions.RequestException as exc:
            st.error(f"API request failed: {exc}")

    # Right Column: Map, Derived Snapshot & Valuation Card
    with right_col:
        with st.container(border=True):
            st.markdown(
                '<div class="hv-section-title">🗺️ Live California Map</div>'
                '<div class="hv-section-desc">Full-color street & coastal view of your location.</div>',
                unsafe_allow_html=True,
            )
            map_scope = st.segmented_control(
                "Map Zoom",
                options=["Local Streets", "California Overview"],
                default="Local Streets",
                selection_mode="single",
                required=True,
                label_visibility="collapsed",
                width="stretch",
                key="map_scope",
            )

            deck = build_location_deck(
                latitude=latitude,
                longitude=longitude,
                ocean_proximity=ocean_proximity,
                median_income=median_income,
                map_scope=map_scope,
            )
            st.pydeck_chart(deck, width="stretch", height=275)

            st.markdown(
                f"""
                <div class="hv-map-legend">
                    <div class="hv-legend-items">
                        <span class="hv-legend-item"><span class="hv-pin-dot"></span> Selected Area</span>
                        <span class="hv-legend-item"><span class="hv-city-dot"></span> CA Cities</span>
                    </div>
                    <span><strong>{latitude:.2f}°N, {longitude:.2f}°W</strong></span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown(
                f"""
                <div class="hv-stat-grid">
                    <div class="hv-stat-box">
                        <div class="hv-stat-label">Rooms / Home</div>
                        <div class="hv-stat-val">{rooms_per_home:.1f}</div>
                    </div>
                    <div class="hv-stat-box">
                        <div class="hv-stat-label">People / Home</div>
                        <div class="hv-stat-val">{people_per_home:.1f}</div>
                    </div>
                    <div class="hv-stat-box">
                        <div class="hv-stat-label">Bedroom Share</div>
                        <div class="hv-stat-val">{bedroom_ratio:.0f}%</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        latest = st.session_state.get("latest_result")
        if latest:
            pred_price = latest["price"]
            pred_ocean = latest["inputs"]["ocean_proximity"]
            ocean_bench = OCEAN_MEDIANS.get(pred_ocean, CA_DATASET_MEDIAN)
            tier_label = classify_price_tier(pred_price)
            vs_state = format_delta_pct(pred_price, CA_DATASET_MEDIAN)
            vs_zone = format_delta_pct(pred_price, ocean_bench)

            st.markdown(
                f"""
                <div class="hv-result-card">
                    <div class="hv-result-eyebrow">Estimated Median Home Value</div>
                    <div class="hv-result-price">${pred_price:,.2f}</div>
                    <div class="hv-tier-badge">{html.escape(tier_label)}</div>
                    <div class="hv-compare-row">
                        <span>vs. California Median (${CA_DATASET_MEDIAN:,})</span>
                        <strong>{html.escape(vs_state)}</strong>
                    </div>
                    <div class="hv-compare-row">
                        <span>vs. {html.escape(pred_ocean)} Median (${ocean_bench:,})</span>
                        <strong>{html.escape(vs_zone)}</strong>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if pred_price >= 490_000:
                st.caption(
                    "Note: The underlying 1990 California Housing dataset caps recorded values at $500,001, "
                    "so luxury neighborhoods tend to cluster near $500k."
                )
        else:
            st.markdown(
                """
                <div class="hv-placeholder-card">
                    <div style="font-size: 1.75rem; margin-bottom: 0.4rem;">🏡</div>
                    <div style="font-weight: 700; margin-bottom: 0.3rem;">Ready to Estimate</div>
                    <div style="font-size: 0.88rem; opacity: 0.8;">
                        Review the neighborhood details on the left and click
                        <strong>Predict House Price</strong> to see the estimated value and market comparison.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Scenario Comparison History
    history = st.session_state.get("prediction_history", [])
    if history:
        st.write("")
        with st.expander(f"📊 Recent Comparisons ({len(history)})", expanded=True):
            hist_col1, hist_col2 = st.columns([5, 1])
            with hist_col1:
                st.caption("Compare multiple neighborhoods or test how changing income and coastal access affects price.")
            with hist_col2:
                if st.button("Clear", key="clear_history", width="stretch"):
                    st.session_state["prediction_history"] = []
                    st.session_state["latest_result"] = None
                    st.rerun()
            st.dataframe(pd.DataFrame(history), width="stretch", hide_index=True)

    # Plain-English Field Guide
    with st.expander("❓ What do these fields mean? (Quick Guide)"):
        g1, g2, g3 = st.columns(3)
        with g1:
            st.markdown(
                "**📍 Location & Proximity**\n"
                "- **Latitude / Longitude**: GPS coordinates in California.\n"
                "- **Ocean Proximity**: Distance band to the Pacific Ocean or Bay Area. "
                "Historically, coastal properties (`NEAR BAY`, `NEAR OCEAN`, `<1H OCEAN`) sell for roughly double `INLAND` homes."
            )
        with g2:
            st.markdown(
                "**💵 Income & Demographics**\n"
                "- **Median Income**: Stored in **$10,000 units** (so `6.5` = `$65,000/yr`). "
                "This is one of the strongest predictors of home price.\n"
                "- **Housing Median Age**: Typical age (years) of houses in the block.\n"
                "- **Population & Households**: Number of people and family units in the census block."
            )
        with g3:
            st.markdown(
                "**🏘️ Block Housing Totals**\n"
                "- **Total Rooms / Bedrooms**: Combined room counts for *every* home in the census block group (not a single house).\n"
                "- **Rooms per Home** in the right panel automatically divides Total Rooms by Households so you can verify the numbers make sense."
            )


if __name__ == "__main__":
    main()
