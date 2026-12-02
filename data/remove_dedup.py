import csv
import math
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_CSV = BASE_DIR / "surabaya_lte_2g_all - surabaya_lte_2g_all (1).csv"
OUTPUT_CSV = BASE_DIR / "surabaya_lte_2g_dedup.csv"

EPS_M = 30.0  # Distance max (en mètres) pour considérer deux lignes comme le même site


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


def deduplicate_by_operator(rows: list[dict], eps_m: float = EPS_M) -> list[dict]:
    by_net: dict[str, list[dict]] = {}
    for row in rows:
        net = str(row["net"]).strip()
        by_net.setdefault(net, []).append(row)

    kept_rows = []
    for net, group in by_net.items():
        # On garde en priorité la ligne avec le plus de 'samples' sur la zone
        group_sorted = sorted(
            group,
            key=lambda r: float(r.get("samples") or 0),
            reverse=True,
        )
        representatives: list[dict] = []
        for row in group_sorted:
            lat = float(row["lat"])
            lon = float(row["lon"])
            if not any(
                haversine_m(lat, lon, float(rep["lat"]), float(rep["lon"])) <= eps_m
                for rep in representatives
            ):
                representatives.append(row)
        kept_rows.extend(representatives)

    return kept_rows


def main():
    with open(INPUT_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = [h.strip() for h in (reader.fieldnames or [])]
        rows = [{k.strip(): v for k, v in r.items()} for r in reader]

    deduped = deduplicate_by_operator(rows, eps_m=EPS_M)

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(deduped)

    print(f"Avant : {len(rows)} lignes -> Après : {len(deduped)} lignes")


if __name__ == "__main__":
    main()