# California House Price Predictor

A Streamlit application for estimating median house values for California census block groups. The interface provides neighborhood presets, customizable property and demographic inputs, a live California map, price tier comparisons, and recent prediction history.

The app sends requests to a Flask prediction API. It uses a hosted API by default and can also connect to a local API or another compatible REST endpoint.

![Streamlit](https://img.shields.io/badge/Streamlit-UI-ff4b4b)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![API](https://img.shields.io/badge/API-Flask-green)

## Features

- Predict median house values from location, income, population, housing age, and block housing totals
- Choose from Los Angeles, Bay Area, Sacramento, and San Diego presets
- View the selected neighborhood on an interactive California map
- Compare predictions with California and coastal-zone median reference values
- Display estimated value tiers and a comparison with the $500,001 dataset cap
- Review recent predictions and derived metrics such as rooms per home
- Configure the prediction API URL from the Streamlit sidebar
- Check API health and model readiness before making a prediction

## Tech Stack

- Python
- Streamlit
- Pandas
- PyDeck
- Requests
- Flask prediction API

## How It Works

1. The user enters or selects California housing-block information.
2. Streamlit sends the values to `POST /predict`.
3. The API processes the values and returns a `predicted_house_price`.
4. Streamlit displays the estimate, market comparison, map, and prediction history.

The app sends this JSON structure:

```json
{
  "longitude": -118.39,
  "latitude": 34.12,
  "housing_median_age": 29,
  "total_rooms": 6447,
  "total_bedrooms": 1012,
  "population": 2184,
  "households": 960,
  "median_income": 8.28,
  "ocean_proximity": "<1H OCEAN"
}
```

## Project Structure

```text
house-price-prediction-streamlit/
|-- app.py
|-- requirements.txt
`-- README.md
```

## Prerequisites

- Python 3.10 or newer
- `pip`
- Internet access for the hosted API and map tiles

## Installation

Clone the repository and move into the project directory:

```bash
git clone https://github.com/hardikjari/house-price-prediction-streamlit.git
cd house-price-prediction-streamlit
```

Create and activate a virtual environment:

**Windows**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run the App

Start Streamlit:

```bash
streamlit run app.py
```

Open the local URL shown in the terminal, usually `http://localhost:8501`.

The app uses this hosted API by default:

```text
https://house-price-prediction-api-92o3.onrender.com
```

API health is checked at `GET /health`. Predictions are requested from `POST /predict`.

## API Configuration

To use another API:

1. Open the Streamlit sidebar.
2. Expand **Connection Settings**.
3. Enter an `http://` or `https://` API base URL.
4. Confirm that `GET /health` is reachable and reports that the model and pipeline are loaded.

Example local API base URL:

```text
http://127.0.0.1:5000
```

## Input Guide

| Input | Description |
|---|---|
| Latitude / Longitude | California coordinates for the census block |
| Ocean Proximity | Coastal proximity category |
| Housing Median Age | Median age of housing in the block |
| Total Rooms | Combined room count for all homes in the block |
| Total Bedrooms | Combined bedroom count for all homes in the block |
| Population | Residents in the census block group |
| Households | Occupied households in the block group |
| Median Income | Income in $10,000 units, for example `8.28` means `$82,800/year` |

Supported ocean proximity values:

- `<1H OCEAN`
- `INLAND`
- `ISLAND`
- `NEAR BAY`
- `NEAR OCEAN`

## API Response

The prediction endpoint must return:

```json
{
  "predicted_house_price": 325000.42
}
```

The health endpoint should return enough information for the app to verify both resources:

```json
{
  "model_loaded": true,
  "pipeline_loaded": true
}
```

## Data and Model Notes

- The app references the California Housing dataset and uses 20,640 census block groups.
- The $179,700 state median and coastal-zone medians are reference values for comparison.
- The source California Housing target values are capped at $500,001, so very high predictions may cluster near that limit.
- Predictions are estimates and should not be treated as formal appraisals or financial advice.

## Troubleshooting

**The app reports that the API is offline**

- Confirm the API URL in the sidebar.
- Open `<API_URL>/health` in a browser.
- If using a local API, make sure it is running before starting Streamlit.

**The map or map tiles do not load**

- Confirm that the network allows PyDeck and Carto map tile requests.
- Check that browser or network settings are not blocking external resources.

**Missing or incorrect prediction fields**

- `GET /health` must report `model_loaded: true` and `pipeline_loaded: true`.
- `POST /predict` must return `predicted_house_price` as a number.
- Ocean proximity must match one of the supported values above.
