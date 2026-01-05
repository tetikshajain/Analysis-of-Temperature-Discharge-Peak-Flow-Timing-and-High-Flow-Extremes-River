#                                 Quick Reference 
# -----------------|-----------------------|------------|------------|-------------
#  Station Name    | Territory             | Climate ID | Station ID | Date Range
# -----------------|-----------------------|------------|------------|-------------
#  DAWSON          | YUKON TERRITORY       | 2100400    | 1534       | Jan 1, 1976 - Dec 31, 1976
#  DAWSON A        | YUKON TERRITORY       | 100402     | 1535       | Jan 1, 1977 - Dec 31, 1995
#  DAWSON          | YUKON TERRITORY       | 2100LRP    | 10194      | Jan 1, 1996 - Dec 31, 2024
# -----------------|-----------------------|------------|------------|-------------
#  Station Name    | Territory             | Climate ID | Station ID | Date Range
# -----------------|-----------------------|------------|------------|-------------
# FORT MCPHERSON   | NORTHWEST TERRITORIES | 2201600    | 1647       | Jan 1, 1976 - Dec 31, 1976
# INUVIK A         | NORTHWEST TERRITORIES | 2202570    | 1669       | Jan 1, 1977 - Dec 31, 1981
# FORT MCPHERSON A | NORTHWEST TERRITORIES | 2201601    | 1648       | Jan 1, 1982 - Nov 30, 2014
# FORT MCPHERSON A | NORTHWEST TERRITORIES | 2201599    | 51882      | Dec 1, 2014 - Dec 31, 2024 (Hourly)

import requests
import os
import csv
from io import StringIO
import pandas as pd

def _aggregate_hourly_to_daily(csv_bytes):

    import io
    df = pd.read_csv(io.BytesIO(csv_bytes))
    # Find the datetime column heuristically
    dt_col = None
    for c in df.columns:
        lc = str(c).strip().lower()
        if 'date/time' in lc or lc == 'date' or lc.startswith('date'):
            dt_col = c
            break
    if dt_col is None:
        raise ValueError("Could not find a Date/Time column in hourly CSV")

    # Parse dates and extract date part
    df[dt_col] = pd.to_datetime(df[dt_col], errors='coerce')
    df = df.dropna(subset=[dt_col])
    df['__DATE__'] = df[dt_col].dt.strftime('%Y-%m-%d')

    # Build aggregation mapping
    agg = {}
    for c in df.columns:
        if c in (dt_col, '__DATE__'):
            continue
        if pd.api.types.is_numeric_dtype(df[c]):
            cl = str(c).lower()
            if 'precip' in cl:
                agg[c] = 'sum'
            else:
                agg[c] = 'mean'
    if not agg:
        # No numeric columns, return just dates
        out = df[['__DATE__']].drop_duplicates().rename(columns={'__DATE__': 'Date'})
        return out

    grouped = df.groupby('__DATE__').agg(agg).reset_index().rename(columns={'__DATE__': 'Date'})
    return grouped

base_url = "https://climate.weather.gc.ca/climate_data/bulk_data_e.html"

def download_climate_data(station_id, start_year, end_year, start_month, end_month, river, timeframe=2, utc=False, split_daily_by_month=False, convert_hourly_to_daily=False):
    def _split_daily_csv_by_month(csv_bytes, out_dir, station_id, year):
        text = csv_bytes.decode("utf-8", errors="replace")
        reader = csv.reader(StringIO(text))
        rows = list(reader)
        if not rows:
            return
        header = rows[0]
        # find a date column heuristically
        date_idx = None
        for i, name in enumerate(header):
            n = name.strip().lower()
            if "date/time" in n or n == "date" or n.startswith("date"):
                date_idx = i
                break
        if date_idx is None:
            # fallback: don't split if we can't find a date column
            out_path = os.path.join(out_dir, f"climate_{station_id}_{year}_daily.csv")
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "wb") as f:
                f.write(csv_bytes)
            print(f"Saved (no-split fallback): {out_path}")
            return
        # group by month (01..12) by parsing leading YYYY-MM or YYYY/MM
        buckets = {f"{m:02d}": [header] for m in range(1, 13)}
        for r in rows[1:]:
            if len(r) <= date_idx:
                continue
            d = r[date_idx].strip()
            if len(d) < 7:
                continue
            ym = d[:7].replace("/", "-")  # supports YYYY/MM and YYYY-MM
            if ym.startswith(str(year)):
                mm = ym.split("-")[1] if "-" in ym else None
                if mm and mm in buckets:
                    buckets[mm].append(r)
        # write out one file per month that has data
        for mm, data in buckets.items():
            if len(data) > 1:
                out_path = os.path.join(out_dir, f"climate_{station_id}_{year}_{mm}_daily.csv")
                os.makedirs(os.path.dirname(out_path), exist_ok=True)
                with open(out_path, "w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerows(data)
                print(f"Saved month split: {out_path}")

    # For ECCC bulk daily (timeframe=2), the API returns a single YEAR file regardless of Month.
    # Request it once per year and optionally split into per-month files.
    if timeframe == 2:
        for year in range(start_year, end_year + 1):
            params = {
                "format": "csv",
                "stationID": station_id,
                "Year": year,
                "Month": 1,
                "Day": 14,
                "timeframe": timeframe,
                "submit": "Download+Data"
            }
            if utc:
                params["time"] = "utc"
            response = requests.get(base_url, params=params)
            if response.status_code == 200:
                out_dir = f"data/ECCC/{river}"
                os.makedirs(out_dir, exist_ok=True)
                if split_daily_by_month:
                    _split_daily_csv_by_month(response.content, out_dir, station_id, year)
                else:
                    filename = os.path.join(out_dir, f"climate_{station_id}_{year}_daily.csv")
                    with open(filename, "wb") as f:
                        f.write(response.content)
                    print(f"Downloaded: {filename}")
            else:
                print(f"Failed for {year}: {response.status_code}")
        return

    for year in range(start_year, end_year + 1):
        for month in range(start_month, end_month + 1):
            params = {
                "format": "csv",
                "stationID": station_id,
                "Year": year,
                "Month": month,
                "Day": 14,
                "timeframe": timeframe,
                "submit": "Download+Data"
            }
            if utc:
                params["time"] = "utc"

            response = requests.get(base_url, params=params)
            if response.status_code == 200:
                out_dir = f"data/ECCC/{river}"
                os.makedirs(out_dir, exist_ok=True)
                if timeframe == 1 and convert_hourly_to_daily:
                    try:
                        daily_df = _aggregate_hourly_to_daily(response.content)
                        # Write aggregated daily CSV
                        daily_path = os.path.join(out_dir, f"climate_{station_id}_{year}_{month:02d}_daily.csv")
                        daily_df.to_csv(daily_path, index=False)
                        print(f"Downloaded & aggregated to daily: {daily_path}")
                    except Exception as e:
                        # Fallback: save raw hourly if aggregation fails
                        raw_path = os.path.join(out_dir, f"station_{station_id}_{year}_{month:02d}_hourly.csv")
                        with open(raw_path, "wb") as f:
                            f.write(response.content)
                        print(f"Downloaded hourly (aggregation failed: {e}): {raw_path}")
                else:
                    # Original behavior: save the raw CSV
                    filename = os.path.join(out_dir, f"station_{station_id}_{year}_{month:02d}.csv")
                    with open(filename, "wb") as f:
                        f.write(response.content)
                    print(f"Downloaded: {filename}")
            else:
                print(f"Failed for {year}-{month}: {response.status_code}")

def download_daily_for_year(station_id, year, river, start_month=1, end_month=12, utc=False):
    download_climate_data(
        station_id=station_id,
        start_year=year,
        end_year=year,
        start_month=start_month,
        end_month=end_month,
        river=river,
        timeframe=2,
        utc=utc
    )

if __name__ == "__main__":
   
    import shutil

    #Clears existing data folders
    for region in ["Mackenzie", "Yukon"]:
        dir_path = f"data/ECCC/{region}"
        if os.path.exists(dir_path):
            shutil.rmtree(dir_path)
            print(f"Cleared existing folder: {dir_path}")
        os.makedirs(dir_path, exist_ok=True)

    # Download data for Yukon River stations
    download_climate_data(station_id=1534, start_year=1976, end_year=1976, start_month=1, end_month=12, river="Yukon", timeframe=2, utc=False, split_daily_by_month=True)
    download_climate_data(station_id=1535, start_year=1977, end_year=1995, start_month=1, end_month=12, river="Yukon", timeframe=2, utc=False, split_daily_by_month=True)
    download_climate_data(station_id=10194, start_year=1996, end_year=2024, start_month=1, end_month=12, river="Yukon", timeframe=2, utc=False, split_daily_by_month=True)
    # Download data for Mackenzie River stations
    download_climate_data(station_id=1647, start_year=1976, end_year=1976, start_month=1, end_month=12, river="Mackenzie", timeframe=2, utc=False, split_daily_by_month=True)
    download_climate_data(station_id=1669, start_year=1977, end_year=1981, start_month=1, end_month=12, river="Mackenzie", timeframe=2, utc=False, split_daily_by_month=True)
    download_climate_data(station_id=1648, start_year=1982, end_year=2014, start_month=1, end_month=11, river="Mackenzie", timeframe=2, utc=False, split_daily_by_month=True)
    download_climate_data(station_id=51882, start_year=2014, end_year=2024, start_month=1, end_month=12, river="Mackenzie", timeframe=1, utc=False, convert_hourly_to_daily=True)