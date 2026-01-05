import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature

# ------------------------------
# Coordinates for stations
# ------------------------------
stations = {
    "Arctic Red River (Mackenzie)": ( -133.733, 67.447 ),
    "Yukon Pilot Station": ( -162.878, 61.934 ),
    "Fort McPherson (T)": ( -134.885, 67.437 ),
    "Inuvik (T)": ( -133.721, 68.360 ),
    "Dawson (T)": ( -139.418, 64.060 ),
}

# ------------------------------
# Create map
# ------------------------------
fig = plt.figure(figsize=(10, 8))
ax = plt.axes(projection=ccrs.LambertConformal(central_longitude=-140, central_latitude=65))

ax.set_extent([-170, -120, 55, 72], crs=ccrs.PlateCarree())

# Add base features
ax.add_feature(cfeature.LAND, edgecolor='black', linewidth=0.5, zorder=0)
ax.add_feature(cfeature.COASTLINE, linewidth=0.6)
ax.add_feature(cfeature.BORDERS, linestyle='--', linewidth=0.5)
ax.add_feature(cfeature.RIVERS, alpha=0.4)

# Plot stations
label_offsets = {
    "Arctic Red River (Mackenzie)": (0.5, -0.4),   # a bit right & below
    "Fort McPherson (T)":          (-3.0, 0.3),   # left so it clears the gauge
    "Inuvik (T)":                  (0.5, 0.3),
    "Yukon Pilot Station":         (0.5, -0.3),
    "Dawson (T)":                  (0.5, 0.3),
}

for name, (lon, lat) in stations.items():
    # point colour
    colour = 'red' if "(T)" not in name else 'blue'
    ax.plot(lon, lat, 'o', color=colour, markersize=6,
            transform=ccrs.PlateCarree())

    dx, dy = label_offsets.get(name, (0.5, 0.3))
    ax.text(lon + dx, lat + dy, name,
            transform=ccrs.PlateCarree(),
            fontsize=9, ha="left", va="center")

# Title
plt.title("Study Area and Monitoring Stations\nMackenzie & Yukon River Basins (1976–2024)",
          fontsize=14, weight='bold')

plt.tight_layout()
plt.show()