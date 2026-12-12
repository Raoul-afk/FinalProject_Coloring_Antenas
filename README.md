# Interference-free frequency planning for 4G antennas in Surabaya

A graph coloring approach on real OpenCelliD data.

## 1. Identity

| | |
|---|---|
| **Project** | Interference-free frequency planning for 4G antennas in Surabaya |
| **Group** | Group 9 |
| **Course** | Graph Theory |
| **Members** | Rida BINDECH (5999261011) · Emmanuel SANTINI (5999261124) · Calixte BERTHIER (5999261123) |

## 2. Problem statement

Every 4G antenna covers a zone around it. When the zones of two antennas overlap and both antennas transmit on the same frequency, their signals interfere: calls drop and mobile data slows down. Radio spectrum is limited and expensive, so an operator cannot give every antenna its own frequency. Frequencies must be reused, but never by two antennas whose zones overlap.

**The question:** how can we give every antenna a frequency so that no two overlapping antennas share one, while using as few frequencies as possible?

**Who it is for:** radio planning teams at mobile operators (Telkomsel, XL, Indosat, Tri), who must plan thousands of cells and re-plan whenever an antenna is added, and, indirectly, the users who suffer from interference.

**Why a graph fits:** the difficulty is global. The frequency given to one antenna restricts its neighbours, which restricts their own neighbours, and so on. A spreadsheet can list distances, but it cannot answer "what is the minimum number of frequencies?" or "is this plan valid?". Modelled as a graph, the problem is exactly **graph coloring**: one color = one frequency, a proper coloring = an interference-free plan, and the minimum number of frequencies is the chromatic number χ(G).

Note: the dataset gives no frequency for any antenna. The frequency plan is the **output** of the project, not an input.

## 3. Data explanation

**Source:** [OpenCelliD](https://opencellid.org), the open database of cell towers, file for Indonesia (MCC 510). Licence: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Data © OpenCelliD contributors.

**Format:** CSV without header, one row per cell, 14 columns: `radio, mcc, net, area, cell, unit, lon, lat, range, samples, changeable, created, updated, averageSignal`.

**Fields used:**

| Field | Meaning | Use in the project |
|---|---|---|
| `radio` | Technology (LTE, GSM, …) | Keep LTE (4G) only |
| `net` | Operator code (MNC) | One graph per operator: 10 = Telkomsel, 11 = XL, 1 = Indosat, 89 = Tri |
| `lat`, `lon` | Estimated position | Distance between antennas |
| `range` | Estimated coverage radius, in metres | Edge rule |
| `samples` | Number of measurements | Choose which row to keep among duplicates |

**Size and cleaning:**

| Step | Rows |
|---|---|
| `data/510.csv`, all of Indonesia | 64,896 |
| Keep the Surabaya box (lat −7.35 to −7.20, lon 112.62 to 112.84) | 2,497 |
| Remove the 13 GSM (2G) rows, keep LTE only | 2,484 |
| Remove 2 empty rows, and duplicates: cells of the same operator less than 30 m apart are one site, keep the one with the most samples | **2,153** (`data/surabaya_dataset.csv`) |

Antennas per operator after cleaning: Telkomsel 1,265 · XL 636 · Indosat 221 · Tri 30 · Smartfren 1 (not used: a single antenna gives no interesting graph).

**Known limitation of the data:** 1,903 of the 2,153 antennas (88 %) have a `range` of exactly 1,000 m, OpenCelliD's default value when it has too few measurements, while 44 antennas have a range above 5 km (up to 26 km). The interface lets you cap the radius to measure how sensitive the results are to these values.

## 4. How the graph is implemented

**One graph per operator.** Each operator transmits in its own licensed band, so antennas of two different operators never interfere. We build and color 4 independent graphs.

| | |
|---|---|
| **Vertices** | One LTE antenna: `id`, `lat`, `lon`, `range` |
| **Edges** | Two antennas whose coverage zones overlap: **d(u, v) < r(u) + r(v)**, with d the haversine distance between the GPS points |
| **Direction** | Undirected: interference is mutual |
| **Weights** | Unweighted: an edge only means "cannot share a frequency" |
| **Data structure** | Adjacency list, a dictionary `{antenna id: [neighbour ids]}`, saved as JSON in `graphs_out/graph_<operator>.json` |

**Algorithms** (n = number of antennas, m = number of edges, Δ = maximum degree, ω = clique size found):

| File | Algorithm | What it does | Time complexity |
|---|---|---|---|
| `Dataset_to_Graph.py` | Graph building | Compares every pair of antennas and adds an edge when their zones overlap | O(n²) |
| `welsh_powell.py` | Welsh-Powell | Sorts antennas by degree, highest first, and gives each the smallest frequency none of its neighbours uses | O(n log n + m) |
| `Dsatur.py` | DSatur | At each step, colors the uncolored antenna whose neighbours already use the most different frequencies (ties: highest degree) | O(n² + m) as implemented |
| `Clique.py` | Greedy clique | Finds a group of antennas that all overlap each other. A clique of k antennas needs k frequencies, so k is a **lower bound** on χ(G) | O(n · Δ · (ω + log Δ)) |
| `Dsatur.py` | `count_conflicts` | Checks the plan: counts edges whose two ends share a frequency (always 0) | O(m) |

If a coloring uses exactly as many frequencies as the clique size, the plan is **proven optimal**.

**Results** (no radius cap):

| Operator | Antennas | Edges | Welsh-Powell | DSatur | Clique (lower bound) | Conclusion |
|---|---|---|---|---|---|---|
| Telkomsel | 1,265 | 129,365 | 172 | 160 | 151 | 151 ≤ χ(G) ≤ 160 |
| XL | 636 | 30,425 | 90 | 89 | 85 | 85 ≤ χ(G) ≤ 89 |
| Indosat | 221 | 5,983 | 63 | 63 | 63 | Optimal, χ(G) = 63 |
| Tri | 30 | 333 | 19 | 19 | 19 | Optimal, χ(G) = 19 |

All plans have 0 conflicts, and every coloring runs in less than 0.2 s.

## 5. How to install and run

**Requirements:** Python 3.10 or newer, internet access for the interactive map (an offline map is included).

```bash
git clone https://github.com/Raoul-afk/FinalProject_Coloring_Antenas.git
cd FinalProject_Coloring_Antenas
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
```

**Run the interface:**

```bash
streamlit run app.py
```

The page opens in your browser. Choose an operator, an algorithm and, optionally, a maximum coverage radius, or pick one of the sample cases below.

**Run the algorithms from the terminal** (operator set by `OPERATOR` in `graph_map.py`):

```bash
python graph_map.py      # graph on the map, number of nodes and edges
python welsh_powell.py   # Welsh-Powell coloring
python Dsatur.py         # DSatur coloring
python Clique.py         # lower bound
```

**Rebuild the data from scratch** (optional, the results are already in `data/` and `graphs_out/`):

```bash
[TODO Calixte: exact commands, once the scripts read and write the files in the repo]
cd data
python To_Surabaya.py        # 510.csv -> Surabaya box
python remove_dedup.py       # -> surabaya_dataset.csv
cd ..
python Dataset_to_Graph.py   # -> graphs_out/graph_<operator>.json
```

## 6. Sample cases

Each case can be loaded from the "Sample case" menu in the interface.

### Case 1 · Tri, DSatur: an optimal plan

- **Input:** operator Tri, algorithm DSatur, no radius cap.
- **Expected output:** 30 antennas, 333 edges, **19 frequencies**, clique of 19, 0 conflicts. Since the number of frequencies equals the clique size, the plan is optimal: χ(G) = 19.

![Sample case 1 in the interface](docs/case1.png)

### Case 2 · XL, Welsh-Powell vs DSatur

- **Input:** operator XL, algorithm Welsh-Powell, no radius cap, then switch to DSatur.
- **Expected output:** 636 antennas, 30,425 edges. Welsh-Powell uses **90 frequencies**, DSatur **89**, the clique gives a lower bound of 85, so 85 ≤ χ(G) ≤ 89. 0 conflicts for both.

![Sample case 2 in the interface](docs/case2.png)

### Case 3 · Telkomsel, coverage radius capped at 1 km

- **Input:** operator Telkomsel, algorithm DSatur, maximum coverage radius 1,000 m.
- **Expected output:** 1,265 antennas, 72,989 edges (129,365 without the cap), **120 frequencies** (160 without the cap), clique of 107, 0 conflicts. Capping the unrealistic ranges removes about 40 frequencies, which shows how much the result depends on the quality of the `range` field.

![Sample case 3 in the interface](docs/case3.png)

## Credits

Data © [OpenCelliD](https://opencellid.org) contributors, CC BY-SA 4.0. Map tiles © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors and © CARTO. AI use is described in [AI_DISCLOSURE.md](AI_DISCLOSURE.md).
