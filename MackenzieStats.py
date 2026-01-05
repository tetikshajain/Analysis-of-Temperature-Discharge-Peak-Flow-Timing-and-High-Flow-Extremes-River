import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import linregress 

data_dir = "data/ECCC/Mackenzie"
def load_mackenzie_data(data_dir):
    all_files = [os.path.join(data_dir, f) for f in os.listdir(data_dir) if f.endswith(".csv")]
    dfs = []

    for f in all_files:
        try:
            df = pd.read_csv(f)
        except Exception as e1:
            print(f"Re-trying with python engine for {f}: {e1}")
            try:
                df = pd.read_csv(f, engine="python")
            except Exception as e2:
                print(f"Skipping {f}: {e2}")
                continue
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

df = load_mackenzie_data(data_dir)
temp_cols = [c for c in df.columns if "temp" in c.lower() and "mean" in c.lower()]
if not temp_cols:
    temp_cols = [c for c in df.columns if "temp" in c.lower()]
if not temp_cols:
    raise ValueError("No temperature column found in CSVs.")
temp_col = temp_cols[0] 
print(f"Using temperature column: {temp_col}")
temp_df = df.sort_values("Date")     
temp_df = temp_df.set_index("Date")

######### Discharge Load #######
file_path = "data/ArcticGRO/Mackenzie_ArcticRedRiver_Version_20250327.csv"
df_d = pd.read_csv(file_path)

# Clean and prepare data
df_d['date'] = pd.to_datetime(df_d['date'], errors='coerce')
df_d = df_d.dropna(subset=['date', 'discharge'])

q_df = df_d.copy()
q_df['date'] = pd.to_datetime(q_df['date'])
q_df = q_df.dropna(subset=['date', 'discharge'])

# ----- Figure 11: Annual mean T vs annual mean Q -----

# Set indices
T = temp_df
Q = q_df.set_index('date')

# Annual means
annual_T = T[temp_col].resample('Y').mean()
annual_Q = Q['discharge'].resample('Y').mean()

# Align on common years
annual = pd.concat([annual_T, annual_Q], axis=1, join='inner')
annual.columns = ['T', 'Q']
annual = annual.dropna()

# Correlation + regression
res_TQ = linregress(annual['T'], annual['Q'])

print("\n=== Figure 11: Annual T–Q stats (Mackenzie) ===")
print(f"n = {len(annual)} years")
print(f"r = {res_TQ.rvalue:.2f}, p = {res_TQ.pvalue:.3g}")
print(f"slope = {res_TQ.slope:.1f} m³/s per °C (intercept = {res_TQ.intercept:.1f})")

# Plot
# plt.figure(figsize=(8, 5))
# plt.scatter(annual['T'], annual['Q'], s=25, label='Year')
# x = np.linspace(annual['T'].min(), annual['T'].max(), 100)
# y = res_TQ.intercept + res_TQ.slope * x
# plt.plot(x, y, label='OLS fit')

# plt.xlabel("Annual mean temperature (°C)")
# plt.ylabel("Annual mean discharge (m³/s)")
# plt.title("Annual Temperature vs Annual Discharge – Arctic Red River Station")
# plt.grid(True, linestyle='--', alpha=0.5)
# plt.legend()
# plt.tight_layout()
# plt.show()

# ----- Figure 10: Jun–Oct mean T vs Jun–Oct mean Q -----

# Filter to June–October
T_season = T[(T.index.month >= 6) & (T.index.month <= 10)]
Q_season = Q[(Q.index.month >= 6) & (Q.index.month <= 10)]

# Seasonal (Jun–Oct) means by year
T_JunOct = T_season[temp_col].resample('Y').mean()
Q_JunOct = Q_season['discharge'].resample('Y').mean()

seasonal = pd.concat([T_JunOct, Q_JunOct], axis=1, join='inner')
seasonal.columns = ['T', 'Q']
seasonal = seasonal.dropna()

res_season = linregress(seasonal['T'], seasonal['Q'])

print("\n=== Figure 10: Jun–Oct T–Q stats (Mackenzie) ===")
print(f"n = {len(seasonal)} years")
print(f"r = {res_season.rvalue:.2f}, p = {res_season.pvalue:.3g}")
print(f"slope = {res_season.slope:.1f} m³/s per °C (intercept = {res_season.intercept:.1f})")

# Plot
# plt.figure(figsize=(8, 5))
# plt.scatter(seasonal['T'], seasonal['Q'], s=25, label='Year')
# x = np.linspace(seasonal['T'].min(), seasonal['T'].max(), 100)
# y = res_season.intercept + res_season.slope * x
# plt.plot(x, y, label='OLS fit')

# plt.xlabel("Jun–Oct mean temperature (°C)")
# plt.ylabel("Jun–Oct mean discharge (m³/s)")
# plt.title("Summer–Autumn Temperature vs Discharge – Arctic Red River Station")
# plt.grid(True, linestyle='--', alpha=0.5)
# plt.legend()
# plt.tight_layout()
# plt.show()

# ----- Figure 12: Extreme high-flow days trend -----

# Use full record threshold (95th percentile)
Q_full = Q.copy()
q95 = Q_full['discharge'].quantile(0.95)
print(f"\n95th percentile discharge threshold (Mackenzei) = {q95:.0f} m³/s")

# Count extreme days per year
Q_full['year'] = Q_full.index.year
extreme_counts = Q_full[Q_full['discharge'] > q95].groupby('year').size()

# Optional: restrict to your study window
extreme_counts = extreme_counts[(extreme_counts.index >= 1976) & (extreme_counts.index <= 2024)]

res_ext = linregress(extreme_counts.index.values, extreme_counts.values)

print("\n=== Figure 12: Extreme high-flow day trend (Mackenzie) ===")
print(f"n = {len(extreme_counts)} years")
print(f"slope = {res_ext.slope:.2f} days/yr, p = {res_ext.pvalue:.3g}, r = {res_ext.rvalue:.2f}")

# Plot
plt.figure(figsize=(8, 5))
plt.scatter(extreme_counts.index, extreme_counts.values, s=25, label='Year')
y_line = res_ext.intercept + res_ext.slope * extreme_counts.index
plt.plot(extreme_counts.index, y_line, label='OLS fit')

plt.xlabel("Year")
plt.ylabel("Number of >95th percentile flow days")
plt.title("Trend in Extreme High-Flow Days – Arctic River Red Station")
plt.grid(True, linestyle='--', alpha=0.5)
plt.legend()
plt.tight_layout()
plt.show()