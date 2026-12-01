import csv
import json
import math
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "graphs_out"
OUT_DIR.mkdir(exist_ok=True)

OPERATORS = {
    "10": "Telkomsel",
    "11": "XL",
    "1": "Indosat",
    "89": "Tri",
}


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * r * math.asin(math.sqrt(min(1.0, a)))


def build_graph(rows: list[dict]) -> dict:
    n = len(rows)
    nodes = [
        {
            "id": i,
            "lat": float(row["lat"]),
            "lon": float(row["lon"]),
            "range": float(row["range"]),
        }
        for i, row in enumerate(rows)
    ]
    edges = {i: [] for i in range(n)}

    for i in range(n):
        r_i = nodes[i]["range"]
        for j in range(i + 1, n):
            r_j = nodes[j]["range"]
            dist = haversine_m(
                nodes[i]["lat"],
                nodes[i]["lon"],
                nodes[j]["lat"],
                nodes[j]["lon"],
            )
            if dist < r_i + r_j:
                edges[i].append(j)
                edges[j].append(i)

    return {
        "num_nodes": n,
        "nodes": nodes,
        "edges": edges,
    }


def main():
    csv_path = BASE_DIR / "surabaya_lte_2g_all - surabaya_lte_2g_all.csv"
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        data = [{k.strip(): v for k, v in row.items()} for row in reader]

    for code, op_name in OPERATORS.items():
        sub = [row for row in data if row["net"].strip() == code]
        g = build_graph(sub)
        payload = {"operator": op_name, **g}
        out_file = OUT_DIR / f"graph_{op_name}.json"
        out_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"{op_name:<10} (net={code:>2}) -> {g['num_nodes']} sommets -> {out_file.name}")


if __name__ == "__main__":
    main()
