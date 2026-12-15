"""Creates data/trips.csv (synthetic, no real personal data). Run: python generate_data.py"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
ZONES = ["T Nagar", "Adyar", "Velachery", "OMR", "Anna Nagar", "Airport", "Central Station", "Guindy"]
zone_w = np.array([12, 10, 14, 16, 11, 9, 13, 8], dtype=float)

# demand by hour: morning peak 8-10, evening peak 18-21, small night bump
hour_w = np.array([2, 1, 1, 1, 1, 2, 4, 8, 14, 12, 7, 6, 7, 6, 5, 6, 8, 12, 16, 15, 11, 7, 4, 3], dtype=float)

N = 420
rows = []
for i in range(N):
    h = rng.choice(24, p=hour_w / hour_w.sum())
    day = int(rng.integers(1, 15))
    ts = pd.Timestamp(2026, 11, day, int(h), int(rng.integers(0, 60)))
    pz = rng.choice(ZONES, p=zone_w / zone_w.sum())
    dz = rng.choice([z for z in ZONES if z != pz])
    dist = round(float(rng.uniform(2.0, 22.0)), 1)
    surge = 1.25 if h in (8, 9, 18, 19, 20) else 1.0
    fare = round((40 + 14 * dist) * surge + rng.normal(0, 12), 0)
    peak = h in (8, 9, 18, 19, 20)
    p_cancel = 0.08 + (0.10 if peak else 0) + (0.08 if pz == "Velachery" else 0)
    cancelled = rng.random() < p_cancel
    if cancelled:
        rating = np.nan
        fare = float(rng.choice([0, 30, 50]))        # some cancelled trips carry a fee (edge case)
    else:
        base = 4.4 - (0.7 if peak else 0) - (0.4 if pz == "Velachery" else 0)
        rating = int(np.clip(round(rng.normal(base, 0.9)), 1, 5))
    rows.append([ts, pz, dz, dist, fare, rating, "Yes" if cancelled else "No"])

df = pd.DataFrame(rows, columns=["start_time", "pickup_zone", "drop_zone", "distance_km", "fare", "rating", "cancelled"])

# edge case: trips that cross midnight (start 23:5x, ride runs into next day)
for k, (z, mins) in enumerate([("OMR", 52), ("Airport", 55), ("Central Station", 58)]):
    df.loc[len(df)] = [pd.Timestamp(2026, 11, 5 + k, 23, mins), z, "Adyar", 18.0, 320.0, 4, "No"]
# edge case: a cancelled trip that still has a fare
df.loc[len(df)] = [pd.Timestamp(2026, 11, 6, 19, 10), "Velachery", "T Nagar", 9.0, 60.0, np.nan, "Yes"]

# injected outliers: 6 zero-distance, 6 absurd fare/km
for k in range(6):
    df.loc[len(df)] = [pd.Timestamp(2026, 11, 2 + k, 12, 5), rng.choice(ZONES), rng.choice(ZONES), 0.0, 150.0, 3, "No"]
for k in range(6):
    d = round(float(rng.uniform(3, 8)), 1)
    df.loc[len(df)] = [pd.Timestamp(2026, 11, 8 + k, 14, 20), rng.choice(ZONES), rng.choice(ZONES), d, round(d * 95), 2, "No"]

df = df.sample(frac=1, random_state=1).sort_values("start_time").reset_index(drop=True)
df.insert(0, "trip_id", [f"T{100000 + i}" for i in range(len(df))])
df["start_time"] = df["start_time"].dt.strftime("%Y-%m-%d %H:%M:%S")
df.to_csv("data/trips.csv", index=False)
print(f"Wrote data/trips.csv with {len(df)} rows")
