
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import linregress 

# Load the CSV file
file_path = "data/ArcticGRO/Mackenzie_ArcticRedRiver_Version_20250327.csv"
df = pd.read_csv(file_path)

# Clean and prepare data
df['date'] = pd.to_datetime(df['date'], errors='coerce')
df = df.dropna(subset=['date', 'discharge'])

q_df = df.copy()
q_df['date'] = pd.to_datetime(q_df['date'])
q_df = q_df.dropna(subset=['date', 'discharge'])

q_df['year'] = q_df['date'].dt.year
q_df['doy']  = q_df['date'].dt.dayofyear

# For each year, find the day-of-year with max discharge
peak_rows = q_df.loc[q_df.groupby('year')['discharge'].idxmax(), ['year', 'doy']]
peak_rows = peak_rows.dropna()

res_peak = linregress(peak_rows['year'], peak_rows['doy'])

print(f"Peak DOY trend: slope = {res_peak.slope:.2f} days/yr, "
      f"p = {res_peak.pvalue:.3g}, r = {res_peak.rvalue:.2f}")

# Plot for Figure 5
plt.figure(figsize=(8,5))
plt.scatter(peak_rows['year'], peak_rows['doy'], s=20)
line_y = res_peak.intercept + res_peak.slope * peak_rows['year']
plt.plot(peak_rows['year'], line_y)
plt.xlabel("Year")
plt.ylabel("Peak discharge day-of-year")
plt.title("Trend in Peak Discharge Timing - Arctic Red River Station")
plt.grid(True)
plt.tight_layout()
plt.show()

# Plot discharge over time (Figure 3)
# plt.figure(figsize=(12, 6))
# plt.scatter(df['date'], df['discharge'])
# plt.title("Discharge Time Series - Arctic Red River Station")
# plt.xlabel("Date")
# plt.ylabel("Discharge (m³/s)")
# plt.grid(True, linestyle='--', alpha=0.5)
# plt.tight_layout()
# plt.show()