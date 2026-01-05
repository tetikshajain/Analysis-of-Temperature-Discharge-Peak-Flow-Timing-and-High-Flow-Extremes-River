# MackenzieRiver.py
import os
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import linregress 

# Directory where our daily CSVs
data_dir = "data/ECCC/Mackenzie"

# Combine all daily CSV files
def load_mackenzie_data(data_dir):
    all_files = [os.path.join(data_dir, f) for f in os.listdir(data_dir) if f.endswith(".csv")]
    dfs = []

    for f in all_files:
        try:
            # First try fast C engine
            df = pd.read_csv(f)
        except Exception as e1:
            print(f"Re-trying with python engine for {f}: {e1}")
            try:
                df = pd.read_csv(f, engine="python")
            except Exception as e2:
                print(f"Skipping {f}: {e2}")
                continue

        # Normalize the date column name
        date_col = next((c for c in df.columns if "date" in c.lower()), None)
        if date_col:
            df["Date"] = pd.to_datetime(df[date_col], errors="coerce")
            df = df.dropna(subset=["Date"])
            dfs.append(df)
        else:
            print(f"Skipping {f}: no date column found")

    if not dfs:
        raise ValueError("No valid CSV files found.")
    return pd.concat(dfs, ignore_index=True)

# Load data
df = load_mackenzie_data(data_dir)

# Identify temperature column
temp_cols = [c for c in df.columns if "temp" in c.lower() and "mean" in c.lower()]
if not temp_cols:
    # Fallback: try any column containing 'temp'
    temp_cols = [c for c in df.columns if "temp" in c.lower()]

if not temp_cols:
    raise ValueError("No temperature column found in CSVs.")

temp_col = temp_cols[0]  # use the first matching column
print(f"Using temperature column: {temp_col}")

# Sort by date
temp_df = df.sort_values("Date")         
temp_df = temp_df.set_index("Date")

# Annual mean temperature
annual_T = temp_df[temp_col].resample("Y").mean().dropna()
years = annual_T.index.year.values
temps = annual_T.values

res_T = linregress(years, temps)
print(f"Annual mean T trend: slope = {res_T.slope:.3f} °C/yr, "
      f"p = {res_T.pvalue:.3g}, r = {res_T.rvalue:.2f}")

# (Optional) quick check of total warming over the record
print(f"Total warming ~ {res_T.slope * (years.max() - years.min()):.1f} °C")

# Plot temperature time series
plt.figure(figsize=(18,6))
plt.scatter(temp_df.index, temp_df[temp_col], label="Temperature (°C)", linewidth=1)
plt.title("Mackenzie River Temperature Time Series")
plt.xlabel("Date")
plt.ylabel("Temperature (°C)")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()