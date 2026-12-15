"""Validation, outlier exclusion and all statistics. Every number is computed with pandas, never by the LLM."""
from __future__ import annotations

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ["trip_id", "pickup_zone", "drop_zone", "start_time",
                    "distance_km", "fare", "rating", "cancelled"]
LOW_RATING_MAX = 2          # rating <= 2 counts as "low rating"
OUTLIER_MULTIPLIER = 3      # fare per km > 3 x median


class DataError(Exception):
    """Raised for a wrong / empty file. Message is shown directly in the UI."""


def validate_and_clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    if raw is None or raw.empty:
        raise DataError("The file is empty. Please upload a CSV that contains trip rows.")
    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DataError("Wrong file: missing required column(s): " + ", ".join(missing)
                        + ". Expected: " + ", ".join(REQUIRED_COLUMNS))

    df["start_time"] = pd.to_datetime(df["start_time"], errors="coerce")
    for c in ("distance_km", "fare", "rating"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df.loc[~df["rating"].between(1, 5), "rating"] = np.nan          # invalid rating -> missing
    df["cancelled"] = (df["cancelled"].astype(str).str.strip().str.lower()
                       .map({"yes": True, "y": True, "true": True, "no": False, "n": False, "false": False}))

    bad = df["start_time"].isna() | df["cancelled"].isna() | df["distance_km"].isna() | df["fare"].isna()
    unparseable = int(bad.sum())
    df = df[~bad].copy()
    df["cancelled"] = df["cancelled"].astype(bool)
    if df.empty:
        raise DataError("No usable rows: start_time, distance_km, fare and cancelled (Yes/No) could not be read.")
    return df, unparseable


def analyze(df: pd.DataFrame, uploaded_rows: int, unparseable_rows: int) -> dict:
    df = df.copy()
    zero = df["distance_km"] <= 0
    df["fare_per_km"] = np.where(zero, np.nan, df["fare"] / df["distance_km"].where(~zero))
    median = df.loc[~zero, "fare_per_km"].median()
    if pd.isna(median):
        raise DataError("Every trip has distance 0, so there is nothing to analyse.")
    threshold = OUTLIER_MULTIPLIER * median
    high = (~zero) & (df["fare_per_km"] > threshold)

    # ---- CRITICAL RULE: exclude + count outliers BEFORE any analysis ----
    outlier_mask = zero | high
    excluded = df[outlier_mask].copy()
    excluded["exclusion_reason"] = np.where(zero[outlier_mask].values, "distance is 0",
                                            f"fare per km above {OUTLIER_MULTIPLIER}x median (> {threshold:.2f})")
    clean = df[~outlier_mask].copy()
    if clean.empty:
        raise DataError("All trips were excluded as outliers; nothing left to analyse.")

    clean["hour"] = clean["start_time"].dt.hour            # hour of trip START (midnight-crossing trips stay in start hour)
    completed = clean[~clean["cancelled"]]
    rated = completed.dropna(subset=["rating"]).copy()
    rated["low"] = rated["rating"] <= LOW_RATING_MAX

    def fare_per_km(frame, key):
        g = frame.groupby(key).agg(fare=("fare", "sum"), km=("distance_km", "sum"))
        return (g["fare"] / g["km"]).round(2)

    # ---- hour table ----
    hour = clean.groupby("hour").agg(trips=("trip_id", "count"), cancelled=("cancelled", "sum")).reindex(range(24), fill_value=0)
    hour["cancel_rate_pct"] = (hour["cancelled"] / hour["trips"].replace(0, np.nan) * 100).round(1)
    hour["low_rating_pct"] = (rated.groupby("hour")["low"].mean() * 100).round(1)
    hour = hour.drop(columns="cancelled").reset_index()

    # ---- zone table (by pickup zone) ----
    zone = clean.groupby("pickup_zone").agg(trips=("trip_id", "count"), cancelled=("cancelled", "sum"))
    zone["cancel_rate_pct"] = (zone["cancelled"] / zone["trips"] * 100).round(1)
    zone["fare_per_km"] = fare_per_km(completed, "pickup_zone")
    zone["low_rating_pct"] = (rated.groupby("pickup_zone")["low"].mean() * 100).round(1)
    zone = zone.drop(columns="cancelled").sort_values("trips", ascending=False).reset_index()

    # ---- hour x zone heatmap + hotspots ----
    heat = (clean.pivot_table(index="pickup_zone", columns="hour", values="trip_id", aggfunc="count", fill_value=0)
            .reindex(columns=range(24), fill_value=0))
    cells = clean.groupby(["pickup_zone", "hour"]).agg(trips=("trip_id", "count"), cancelled=("cancelled", "sum")).reset_index()
    cells["cancel_rate_pct"] = (cells["cancelled"] / cells["trips"] * 100).round(1)
    cells["hour_window"] = cells["hour"].map(lambda h: f"{h:02d}:00-{(h + 1) % 24:02d}:00")
    hotspots = (cells.sort_values(["trips", "cancel_rate_pct"], ascending=False).head(15)
                [["pickup_zone", "hour_window", "trips", "cancel_rate_pct"]].reset_index(drop=True))

    overall = {
        "uploaded_rows": int(uploaded_rows),
        "unreadable_rows_dropped": int(unparseable_rows),
        "excluded_zero_distance": int(zero.sum()),
        "excluded_high_fare_per_km": int(high.sum()),
        "excluded_total": int(outlier_mask.sum()),
        "median_fare_per_km_before_exclusion": round(float(median), 2),
        "outlier_threshold_fare_per_km": round(float(threshold), 2),
        "trips_analysed": int(len(clean)),
        "cancelled_trips": int(clean["cancelled"].sum()),
        "cancellation_rate_pct": round(float(clean["cancelled"].mean() * 100), 1),
        "overall_fare_per_km": round(float(completed["fare"].sum() / completed["distance_km"].sum()), 2) if len(completed) else None,
        "rated_trips": int(len(rated)),
        "low_rating_share_pct": round(float(rated["low"].mean() * 100), 1) if len(rated) else None,
        "date_from": str(clean["start_time"].min().date()),
        "date_to": str(clean["start_time"].max().date()),
    }
    return {"clean": clean, "excluded": excluded, "overall": overall, "hour": hour, "zone": zone,
            "heat": heat, "hotspots": hotspots}


def run_pipeline(raw: pd.DataFrame) -> dict:
    df, unparseable = validate_and_clean(raw)
    return analyze(df, uploaded_rows=len(raw), unparseable_rows=unparseable)


def context_values(res: dict) -> dict:
    """Small computed tables -> text for the prompt. The raw CSV is NEVER sent."""
    o = res["overall"]
    exclusion = (f"{o['excluded_total']} trip(s) excluded before analysis: {o['excluded_zero_distance']} with distance 0, "
                 f"{o['excluded_high_fare_per_km']} with fare per km above {OUTLIER_MULTIPLIER}x the median "
                 f"(median {o['median_fare_per_km_before_exclusion']}, limit {o['outlier_threshold_fare_per_km']} INR/km). "
                 f"{o['unreadable_rows_dropped']} unreadable row(s) dropped.")
    overall = "\n".join(f"{k}: {v}" for k, v in o.items() if not k.startswith(("excluded", "unreadable", "median", "outlier")))
    return {
        "EXCLUSION_SUMMARY": exclusion,
        "OVERALL": overall,
        "ZONE_TABLE": res["zone"].to_csv(index=False),
        "HOUR_TABLE": res["hour"].dropna(subset=["cancel_rate_pct"]).to_csv(index=False),
        "HOTSPOTS": res["hotspots"].to_csv(index=False),
    }
