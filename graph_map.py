"""Step 1: load the antenna graph and display it on a map of Surabaya.

Needs one library:  pip install matplotlib
"""

import json
import math
import urllib.request
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

FOLDER = Path(__file__).parent
ZOOM = 13  # map detail level
OPERATOR = "XL"  # "XL", "Indosat", "Telkomsel" or "Tri"
GRAPH_FILE = f"graphs_out/graph_{OPERATOR}.json"


def load_graph(filename):
    """Return the positions and the neighbors of each antenna."""
    with open(FOLDER / filename) as file:
        data = json.load(file)

    # positions[id] = (longitude, latitude)
    positions = {node["id"]: (node["lon"], node["lat"]) for node in data["nodes"]}

    # neighbors[id] = list of connected antennas (JSON keys are text)
    neighbors = {node: data["edges"].get(str(node), []) for node in positions}

    return positions, neighbors


def tile_number(lon, lat):
    """Return the (x, y) number of the map tile containing a GPS point."""
    n = 2 ** ZOOM
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return x, y


def tile_corner(x, y):
    """Return the (longitude, latitude) of the top-left corner of a tile."""
    n = 2 ** ZOOM
    lon = x / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    return lon, lat


def download_tile(x, y):
    """Download one OpenStreetMap tile (only once, then reuse the saved file)."""
    path = FOLDER / "tiles" / f"{ZOOM}_{x}_{y}.png"
    if not path.exists():
        url = f"https://tile.openstreetmap.org/{ZOOM}/{x}/{y}.png"
        # OpenStreetMap requires each program to give its name.
        request = urllib.request.Request(
            url, headers={"User-Agent": "SurabayaFrequencyProject/1.0 (student project)"})
        with urllib.request.urlopen(request, timeout=10) as response:
            image = response.read()
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(image)
    return plt.imread(path)


def draw_background(positions):
    """Draw the map tiles that cover all the antennas."""
    lons = [lon for lon, lat in positions.values()]
    lats = [lat for lon, lat in positions.values()]
    x_min, y_min = tile_number(min(lons), max(lats))  # top-left
    x_max, y_max = tile_number(max(lons), min(lats))  # bottom-right

    try:
        for x in range(x_min, x_max + 1):
            for y in range(y_min, y_max + 1):
                left, top = tile_corner(x, y)
                right, bottom = tile_corner(x + 1, y + 1)
                plt.imshow(download_tile(x, y), extent=(left, right, bottom, top))
    except OSError as error:
        print("Map background not available:", error)

    # Zoom on the antennas and keep the correct proportions.
    plt.xlim(min(lons) - 0.01, max(lons) + 0.01)
    plt.ylim(min(lats) - 0.01, max(lats) + 0.01)
    plt.gca().set_aspect(1 / math.cos(math.radians(lats[0])))


def draw_graph(positions, neighbors, node_colors="blue", title="Antenna graph"):
    plt.figure(figsize=(10, 9))
    draw_background(positions)

    # Edges (each one only once)
    lines = [(positions[u], positions[v])
             for u in neighbors for v in neighbors[u] if u < v]
    plt.gca().add_collection(
        LineCollection(lines, colors="gray", linewidths=0.3, alpha=0.1, zorder=1))

    # Nodes
    lons = [positions[node][0] for node in positions]
    lats = [positions[node][1] for node in positions]
    plt.scatter(lons, lats, c=node_colors, s=20,
                edgecolors="black", linewidths=0.5, zorder=2)

    plt.title(title)
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.figtext(0.99, 0.01, "Map © OpenStreetMap contributors", ha="right", fontsize=8)
    plt.show()


if __name__ == "__main__":
    positions, neighbors = load_graph(GRAPH_FILE)
    print("Nodes:", len(positions))
    print("Edges:", sum(len(others) for others in neighbors.values()) // 2)
    draw_graph(positions, neighbors, title=f"Antenna graph: {OPERATOR}")
