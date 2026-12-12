"""Interface: frequency planning for 4G antennas in Surabaya (graph coloring).

Run from the project folder:
    pip install -r requirements.txt
    streamlit run app.py

The interface reuses the project's own modules:
    Dataset_to_Graph.build_graph  -> builds the graph (edge when d(u, v) < r(u) + r(v))
    welsh_powell.welsh_powell     -> greedy coloring, highest degree first
    Dsatur.dsatur                 -> DSatur coloring
    Clique.find_clique            -> greedy clique = lower bound on the number of frequencies
    graph_map.draw_background     -> offline map from the saved OpenStreetMap tiles
"""

import colorsys
import json
import math
import time
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw maps into the page, never in a separate window

import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from matplotlib.collections import LineCollection

from Clique import find_clique
from Dataset_to_Graph import build_graph
from Dsatur import count_conflicts, dsatur
from graph_map import draw_background
from welsh_powell import welsh_powell

FOLDER = Path(__file__).parent
GRAPH_DIR = FOLDER / "graphs_out"
OPERATORS = ["Telkomsel", "XL", "Indosat", "Tri"]
ALGORITHMS = {"DSatur": dsatur, "Welsh-Powell": welsh_powell}
NO_CAP = "No cap (OpenCelliD range)"
CAP_OPTIONS = [NO_CAP, 5000, 3000, 2000, 1500, 1000, 750, 500]
MAX_EDGES_DRAWN = 40_000  # above this, drawing every edge makes the map too slow

SAMPLE_CASES = {
    "Custom settings": None,
    "Case 1 · Tri, DSatur: optimal frequency plan": ("Tri", "DSatur", NO_CAP),
    "Case 2 · XL, Welsh-Powell vs DSatur": ("XL", "Welsh-Powell", NO_CAP),
    "Case 3 · Telkomsel, coverage capped at 1 km": ("Telkomsel", "DSatur", 1000),
}


# ---------------------------------------------------------------- data and graph

@st.cache_data(show_spinner=False)
def load_operator(operator: str) -> dict:
    """Read graphs_out/graph_<operator>.json (produced by Dataset_to_Graph.py)."""
    data = json.loads((GRAPH_DIR / f"graph_{operator}.json").read_text(encoding="utf-8"))
    edges = {int(k): list(v) for k, v in data["edges"].items()}
    for node in data["nodes"]:
        edges.setdefault(node["id"], [])
    return {"nodes": data["nodes"], "edges": edges}


@st.cache_data(show_spinner=False)
def get_graph(operator: str, cap) -> dict:
    """Graph of one operator, with every coverage radius limited to `cap` metres."""
    data = load_operator(operator)
    if cap == NO_CAP:
        return data
    rows = [
        {"lat": n["lat"], "lon": n["lon"], "range": min(float(n["range"]), float(cap))}
        for n in data["nodes"]
    ]
    graph = build_graph(rows)  # the project's own edge rule: d(u, v) < r(u) + r(v)
    return {"nodes": graph["nodes"], "edges": graph["edges"]}


@st.cache_data(show_spinner=False)
def solve(operator: str, cap, algorithm: str) -> dict:
    """Color the graph and measure the time taken."""
    neighbors = get_graph(operator, cap)["edges"]
    start = time.perf_counter()
    colors = ALGORITHMS[algorithm](neighbors)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return {
        "colors": colors,
        "num_colors": max(colors.values()) if colors else 0,
        "conflicts": count_conflicts(colors, neighbors),
        "time_ms": elapsed_ms,
    }


@st.cache_data(show_spinner=False)
def lower_bound(operator: str, cap) -> list[int]:
    return find_clique(get_graph(operator, cap)["edges"])


def frequency_color(freq: int) -> str:
    """Same idea as the project's maps: golden-ratio steps around the color wheel."""
    r, g, b = colorsys.hsv_to_rgb((freq * 0.618) % 1, 0.78, 0.92)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


# ---------------------------------------------------------------- maps

def edge_coordinates(nodes, pairs):
    lats, lons = [], []
    for u, v in pairs:
        lats += [nodes[u]["lat"], nodes[v]["lat"], None]
        lons += [nodes[u]["lon"], nodes[v]["lon"], None]
    return lats, lons


def online_map(nodes, neighbors, colors, show_edges, selected):
    fig = go.Figure()
    if show_edges:
        pairs = [(u, v) for u in neighbors for v in neighbors[u] if u < v]
        lats, lons = edge_coordinates(nodes, pairs)
        fig.add_trace(go.Scattermap(lat=lats, lon=lons, mode="lines", hoverinfo="skip",
                                    line=dict(width=0.6, color="rgba(70,80,100,0.18)"),
                                    name="Overlaps"))
    if selected is not None:
        lats, lons = edge_coordinates(nodes, [(selected, v) for v in neighbors[selected]])
        fig.add_trace(go.Scattermap(lat=lats, lon=lons, mode="lines", hoverinfo="skip",
                                    line=dict(width=1.6, color="#14213D"),
                                    name="Selected antenna's overlaps"))

    ids = [n["id"] for n in nodes]
    fig.add_trace(go.Scattermap(
        lat=[n["lat"] for n in nodes],
        lon=[n["lon"] for n in nodes],
        mode="markers",
        marker=dict(size=8, color=[frequency_color(colors[i]) for i in ids], opacity=0.95),
        customdata=[[i, colors[i], int(n["range"]), len(neighbors[i])] for i, n in zip(ids, nodes)],
        hovertemplate=("Antenna %{customdata[0]}<br>Frequency f%{customdata[1]}"
                       "<br>Range %{customdata[2]} m<br>Overlaps %{customdata[3]}<extra></extra>"),
        name="Antennas",
    ))
    if selected is not None:
        n = nodes[selected]
        fig.add_trace(go.Scattermap(lat=[n["lat"]], lon=[n["lon"]], mode="markers",
                                    marker=dict(size=20, color="#14213D"), hoverinfo="skip",
                                    name="Selected antenna"))
        fig.add_trace(go.Scattermap(lat=[n["lat"]], lon=[n["lon"]], mode="markers",
                                    marker=dict(size=11, color=frequency_color(colors[selected])),
                                    hoverinfo="skip", showlegend=False))

    lats = [n["lat"] for n in nodes]
    lons = [n["lon"] for n in nodes]
    span = max(max(lats) - min(lats), max(lons) - min(lons), 0.005) * 1.15
    zoom = min(15.0, max(9.0, math.log2(360 / span) - 0.6))  # fit all antennas on screen
    fig.update_layout(map=dict(style="carto-positron", zoom=zoom,
                               center=dict(lat=(min(lats) + max(lats)) / 2,
                                           lon=(min(lons) + max(lons)) / 2)),
                      margin=dict(l=0, r=0, t=0, b=0), height=640, showlegend=False)
    st.plotly_chart(fig, width="stretch")


def offline_map(nodes, neighbors, colors, show_edges, selected):
    """Matplotlib map on the OpenStreetMap tiles saved in tiles/ (works without internet)."""
    positions = {n["id"]: (n["lon"], n["lat"]) for n in nodes}
    fig = plt.figure(figsize=(10, 8.5))
    draw_background(positions)
    if show_edges:
        lines = [(positions[u], positions[v]) for u in neighbors for v in neighbors[u] if u < v]
        plt.gca().add_collection(LineCollection(lines, colors="gray", linewidths=0.3,
                                                alpha=0.15, zorder=1))
    if selected is not None:
        lines = [(positions[selected], positions[v]) for v in neighbors[selected]]
        plt.gca().add_collection(LineCollection(lines, colors="#14213D", linewidths=1.0, zorder=2))
    plt.scatter([p[0] for p in positions.values()], [p[1] for p in positions.values()],
                c=[frequency_color(colors[i]) for i in positions], s=22,
                edgecolors="black", linewidths=0.4, zorder=3)
    if selected is not None:
        plt.scatter([positions[selected][0]], [positions[selected][1]], s=180,
                    facecolors="none", edgecolors="#14213D", linewidths=2.5, zorder=4)
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.figtext(0.99, 0.01, "Map © OpenStreetMap contributors", ha="right", fontsize=8)
    st.pyplot(fig, width="stretch")
    plt.close(fig)


# ---------------------------------------------------------------- page

st.set_page_config(page_title="Group 9 · Antenna frequency planning", layout="wide")


def apply_sample_case():
    case = SAMPLE_CASES[st.session_state.case]
    if case:
        st.session_state.operator, st.session_state.algorithm, st.session_state.cap = case


with st.sidebar:
    st.header("Settings")
    st.selectbox("Sample case (README)", list(SAMPLE_CASES), key="case", on_change=apply_sample_case)
    operator = st.selectbox("Operator", OPERATORS, key="operator")
    algorithm = st.radio("Coloring algorithm", list(ALGORITHMS), key="algorithm")
    cap = st.select_slider(
        "Maximum coverage radius (m)", options=CAP_OPTIONS, key="cap",
        format_func=lambda c: c if c == NO_CAP else f"{c:,} m",
        help="88 % of the antennas have OpenCelliD's default range of 1,000 m, and a few have "
             "ranges over 5 km. Capping the radius shows how sensitive the result is to these values.",
    )
    show_edges = st.checkbox("Show overlap edges", value=True)
    map_mode = st.radio("Map", ["Interactive (needs internet)", "Offline (saved tiles)"])
    st.caption("Data: OpenCelliD (CC BY-SA 4.0), LTE cells in Surabaya, one graph per operator.")

st.title("Frequency planning for 4G antennas in Surabaya")
st.caption("Group 9 · Graph Theory · each antenna is a vertex, an edge joins two antennas whose "
           "coverage zones overlap, and a graph coloring gives each antenna a frequency.")

with st.spinner("Building the graph and coloring it…"):
    graph = get_graph(operator, cap)
    result = solve(operator, cap, algorithm)
    clique = lower_bound(operator, cap)

nodes, neighbors, colors = graph["nodes"], graph["edges"], result["colors"]
num_edges = sum(len(v) for v in neighbors.values()) // 2
k, lb = result["num_colors"], len(clique)

cols = st.columns(6)
cols[0].metric("Antennas (vertices)", f"{len(nodes):,}")
cols[1].metric("Overlaps (edges)", f"{num_edges:,}")
cols[2].metric("Frequencies used", k)
cols[3].metric("Lower bound (clique)", lb)
cols[4].metric("Conflicts", result["conflicts"])
cols[5].metric("Coloring time", f"{result['time_ms']:.0f} ms")

if result["conflicts"] == 0 and k == lb:
    st.success(f"Optimal plan: {k} frequencies, equal to the size of a clique of {lb} antennas "
               f"that all overlap each other, so no plan can use fewer. χ(G) = {k}.")
elif result["conflicts"] == 0:
    st.info(f"Valid plan, no two overlapping antennas share a frequency. "
            f"The minimum lies between {lb} and {k}: {lb} ≤ χ(G) ≤ {k}.")
else:
    st.error(f"{result['conflicts']} conflicts: two overlapping antennas share a frequency.")

map_col, side_col = st.columns([2.2, 1])

with side_col:
    st.subheader("Inspect one antenna")
    by_degree = sorted(neighbors, key=lambda u: len(neighbors[u]), reverse=True)
    selected = st.selectbox(
        "Antenna (sorted by number of overlaps)", [None] + by_degree,
        format_func=lambda u: "None" if u is None else f"Antenna {u} · {len(neighbors[u])} overlaps",
    )
    if selected is not None:
        own = colors[selected]
        used_by_neighbors = sorted({colors[v] for v in neighbors[selected]})
        st.write(f"**Frequency f{own}** · range {int(nodes[selected]['range']):,} m · "
                 f"{len(neighbors[selected])} overlapping antennas")
        if own in used_by_neighbors:
            st.error(f"A neighbor also uses f{own}.")
        else:
            st.success(f"None of its {len(neighbors[selected])} neighbors uses f{own}.")
        st.caption("Frequencies used by its neighbors: "
                   + (", ".join(f"f{c}" for c in used_by_neighbors) or "none"))

    st.subheader("Compare the algorithms")
    rows = []
    for name in ALGORITHMS:
        r = solve(operator, cap, name)
        rows.append({"Algorithm": name, "Frequencies": r["num_colors"],
                     "Above bound": r["num_colors"] - lb, "Time (ms)": round(r["time_ms"], 1)})
    st.dataframe(rows, hide_index=True, width="stretch")

    st.subheader("Antennas per frequency")
    usage = Counter(colors.values())
    st.bar_chart(pd.DataFrame({"Antennas": [usage[f] for f in range(1, k + 1)]},
                              index=pd.Index(range(1, k + 1), name="Frequency")),
                 height=220, x_label="Frequency number", y_label="Antennas")

with map_col:
    draw_all_edges = show_edges and num_edges <= MAX_EDGES_DRAWN
    if show_edges and not draw_all_edges:
        st.caption(f"{num_edges:,} edges are too many to draw: pick an antenna to see its own "
                   f"overlaps, or cap the coverage radius.")
    if map_mode.startswith("Interactive"):
        online_map(nodes, neighbors, colors, draw_all_edges, selected)
    else:
        offline_map(nodes, neighbors, colors, draw_all_edges, selected)

with st.expander("How the graph is built and colored"):
    st.markdown(
        "- **Vertex:** one LTE antenna of the operator, with its position and its coverage "
        "range r from OpenCelliD.\n"
        "- **Edge:** two antennas whose coverage zones overlap, d(u, v) < r(u) + r(v), with d "
        "the haversine distance. Undirected and unweighted.\n"
        "- **Coloring:** one color = one frequency. Two antennas joined by an edge never get the "
        "same one. Welsh-Powell colors the most connected antennas first; DSatur always colors "
        "the antenna whose neighbors already use the most different frequencies.\n"
        "- **Lower bound:** a clique of k antennas that all overlap each other needs k "
        "frequencies, so the clique size is a minimum no plan can beat."
    )
