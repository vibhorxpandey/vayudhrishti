"""
PM2.5 Forecaster — LightGBM per sensor
Features: PM lags, hour, DOW, wind, humidity, hotspot-nearby flag, recurrence flag
Train on days 1-25, validate on 26-30.
Reports MAE vs persistence baseline.
"""

import json
import math
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

try:
    import lightgbm as lgb
    HAS_LGB = True
except ImportError:
    HAS_LGB = False
    print("WARNING: LightGBM not available — using seasonal-naive fallback")


def train_and_forecast(app_state):
    """
    Train LightGBM per ward and generate 24h forecast.
    Returns dict of ward_id -> forecast data.
    """
    readings_df = app_state["readings_df"].copy()
    weather_df = app_state["weather_df"].copy()
    sensors = app_state["sensors"]
    wards = app_state["wards"]
    hotspots = app_state.get("hotspots", [])

    readings_df["timestamp"] = pd.to_datetime(readings_df["timestamp"])
    weather_df["timestamp"] = pd.to_datetime(weather_df["timestamp"])

    # Build hotspot ward set
    hotspot_wards = set(h["ward_id"] for h in hotspots if h["status"] == "CONFIRMED")

    # Map sensors to wards
    sensor_ward = {s["id"]: s["ward"] for s in sensors}
    sensor_role = {s["id"]: s["role"] for s in sensors}

    # Aggregate readings per ward (average of low-cost sensors, exclude CPCB and drift)
    readings_df["ward"] = readings_df["sensor_id"].map(sensor_ward)
    valid_sensors = [s["id"] for s in sensors
                     if s["type"] == "low_cost" and s["role"] != "drift"]
    valid_df = readings_df[readings_df["sensor_id"].isin(valid_sensors)]

    ward_ts = valid_df.groupby(["ward", "timestamp"]).agg(
        pm25=("pm25", "mean"),
        pm10=("pm10", "mean"),
    ).reset_index().sort_values(["ward", "timestamp"])

    # Merge weather (nearest hour)
    ward_ts["hour_key"] = ward_ts["timestamp"].dt.floor("h")
    weather_df["hour_key"] = weather_df["timestamp"].dt.floor("h")
    ward_ts = ward_ts.merge(
        weather_df[["hour_key", "wind_speed_kmh", "wind_direction_deg",
                     "humidity_pct", "temperature_c"]],
        on="hour_key", how="left"
    )

    # Feature engineering
    ward_ts["hour"] = ward_ts["timestamp"].dt.hour
    ward_ts["dow"] = ward_ts["timestamp"].dt.dayofweek
    ward_ts["is_weekend"] = (ward_ts["dow"] >= 5).astype(int)

    results = {}
    mae_scores = []
    baseline_mae_scores = []

    for ward in wards:
        wid = ward["id"]
        wdf = ward_ts[ward_ts["ward"] == wid].copy().sort_values("timestamp")

        if len(wdf) < 100:
            continue

        # Lag features
        wdf["pm25_lag1h"] = wdf["pm25"].shift(4)    # 4 × 15min = 1h
        wdf["pm25_lag3h"] = wdf["pm25"].shift(12)   # 12 × 15min = 3h
        wdf["pm25_lag24h"] = wdf["pm25"].shift(96)  # 96 × 15min = 24h
        wdf["pm25_rolling_6h"] = wdf["pm25"].rolling(24, min_periods=4).mean()

        # Hotspot-nearby flag
        wdf["hotspot_nearby"] = 1 if wid in hotspot_wards else 0

        # Recurrence flag (does this ward spike most evenings?)
        evening_mask = wdf["hour"].between(18, 22)
        if evening_mask.sum() > 0:
            evening_avg = wdf.loc[evening_mask, "pm25"].mean()
            wdf["recurrence_flag"] = 1 if evening_avg > 100 else 0
        else:
            wdf["recurrence_flag"] = 0

        wdf = wdf.dropna()

        if len(wdf) < 50:
            continue

        # Feature columns
        features = ["hour", "dow", "is_weekend", "wind_speed_kmh",
                     "wind_direction_deg", "humidity_pct", "temperature_c",
                     "pm25_lag1h", "pm25_lag3h", "pm25_lag24h", "pm25_rolling_6h",
                     "hotspot_nearby", "recurrence_flag"]

        # Train/test split: days 1-25 train, 26-30 test
        wdf["day"] = (wdf["timestamp"] - wdf["timestamp"].min()).dt.days
        train = wdf[wdf["day"] <= 24]
        test = wdf[wdf["day"] > 24]

        if len(train) < 30 or len(test) < 10:
            continue

        X_train = train[features]
        y_train = train["pm25"]
        X_test = test[features]
        y_test = test["pm25"]

        if HAS_LGB:
            try:
                model = lgb.LGBMRegressor(
                    n_estimators=100,
                    max_depth=6,
                    learning_rate=0.1,
                    num_leaves=31,
                    min_child_samples=5,
                    verbose=-1,
                )
                model.fit(X_train, y_train)
                preds = model.predict(X_test)
            except Exception as e:
                print(f"  LightGBM failed for {wid}: {e}, using fallback")
                preds = _seasonal_naive_forecast(train, test)
        else:
            preds = _seasonal_naive_forecast(train, test)

        # Metrics
        mae = np.mean(np.abs(y_test.values - preds))
        persistence_preds = test["pm25_lag24h"].values  # Yesterday = today
        persistence_mae = np.mean(np.abs(y_test.values - persistence_preds))

        mae_scores.append(mae)
        baseline_mae_scores.append(persistence_mae)

        # Generate 24h forecast from last known state
        last_row = wdf.iloc[-1]
        forecast_hours = []
        for h_offset in [6, 12, 18, 24]:
            future_hour = (int(last_row["hour"]) + h_offset) % 24
            # Simple projection
            feat_vals = {
                "hour": future_hour,
                "dow": int(last_row["dow"]),
                "is_weekend": 1 if last_row["dow"] >= 5 else 0,
                "wind_speed_kmh": float(last_row["wind_speed_kmh"]),
                "wind_direction_deg": float(last_row["wind_direction_deg"]),
                "humidity_pct": float(last_row["humidity_pct"]),
                "temperature_c": float(last_row["temperature_c"]),
                "pm25_lag1h": float(last_row["pm25"]),
                "pm25_lag3h": float(last_row["pm25"]),
                "pm25_lag24h": float(last_row.get("pm25_lag24h", last_row["pm25"])),
                "pm25_rolling_6h": float(last_row.get("pm25_rolling_6h", last_row["pm25"])),
                "hotspot_nearby": int(last_row.get("hotspot_nearby", 0)),
                "recurrence_flag": int(last_row.get("recurrence_flag", 0)),
            }

            if HAS_LGB and 'model' in dir():
                try:
                    pred_val = float(model.predict(pd.DataFrame([feat_vals]))[0])
                except Exception:
                    pred_val = float(last_row["pm25"])
            else:
                pred_val = float(last_row["pm25"]) * (1 + 0.1 * math.sin(math.pi * future_hour / 12))

            forecast_hours.append({
                "hours_ahead": h_offset,
                "predicted_pm25": round(max(5, pred_val), 1),
                "hour_of_day": future_hour,
            })

        # Spike prediction callout
        spike_pred = None
        for fh in forecast_hours:
            if fh["predicted_pm25"] > 150:
                spike_pred = (f"⚠️ PM2.5 spike predicted at {fh['hour_of_day']:02d}:00 — "
                             f"estimated {fh['predicted_pm25']} µg/m³")
                break

        results[wid] = {
            "ward_name": ward["name"],
            "forecast": forecast_hours,
            "model_mae": round(mae, 1),
            "persistence_baseline_mae": round(persistence_mae, 1),
            "improvement_pct": round((1 - mae / max(persistence_mae, 0.1)) * 100, 1),
            "spike_prediction": spike_pred,
            "method": "LightGBM" if HAS_LGB else "seasonal-naive + wind correction",
        }

    # Overall metrics
    if mae_scores:
        avg_mae = round(np.mean(mae_scores), 1)
        avg_baseline = round(np.mean(baseline_mae_scores), 1)
        print(f"  [Forecast] Avg MAE: {avg_mae} vs Persistence baseline: {avg_baseline} "
              f"(improvement: {round((1 - avg_mae / max(avg_baseline, 0.1)) * 100, 1)}%)")

    results["_meta"] = {
        "avg_mae": round(np.mean(mae_scores), 1) if mae_scores else None,
        "avg_persistence_mae": round(np.mean(baseline_mae_scores), 1) if baseline_mae_scores else None,
        "method": "LightGBM" if HAS_LGB else "seasonal-naive",
        "train_days": "1-25",
        "test_days": "26-30",
    }

    return results


def _seasonal_naive_forecast(train, test):
    """Fallback: seasonal naive with wind correction."""
    # Use same-hour-yesterday values
    preds = test["pm25_lag24h"].values.copy()

    # Wind correction: if wind speed is higher than yesterday, reduce prediction
    wind_today = test["wind_speed_kmh"].values
    wind_ratio = wind_today / wind_today.mean() if wind_today.mean() > 0 else np.ones_like(wind_today)
    preds *= (2 - wind_ratio)  # Higher wind → lower PM

    return np.clip(preds, 5, 500)
