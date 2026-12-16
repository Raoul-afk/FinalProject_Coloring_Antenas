import csv
import math
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
INPUT_CSV = BASE_DIR / "510.csv"
LTE_CSV = BASE_DIR / "surabaya_lte.csv"
OUTPUT_CSV = BASE_DIR / "surabaya_dataset.csv"

EPS_M = 30.0

COLUMNS = [
    "radio",
    "mcc",
    "net",
    "area",
    "cell",
    "unit",
    "lon",
    "lat",
    "range",
    "samples",
    "changeable",
    "created",
    "updated",
    "averageSignal",
]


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
        group_sorted = sorted(
            group,
            key=lambda row: float(row.get("samples") or 0),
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


def clean_surabaya_data() -> int:
    df = pd.read_csv(INPUT_CSV, header=None, names=COLUMNS)
    df = df.replace(r"^\s*$", pd.NA, regex=True).dropna(how="all")

    surabaya = df[
        df["lat"].between(-7.35, -7.20)
        & df["lon"].between(112.62, 112.84)
    ].copy()
    surabaya_lte = surabaya[
        surabaya["radio"].astype("string").str.strip().eq("LTE")
    ].copy()
    surabaya_lte.to_csv(LTE_CSV, index=False)

    return len(surabaya_lte)


def deduplicate_surabaya_data() -> tuple[int, int]:
    with open(LTE_CSV, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        fieldnames = [header.strip() for header in (reader.fieldnames or [])]
        rows = [{key.strip(): value for key, value in row.items()} for row in reader]

    deduplicated = deduplicate_by_operator(rows, eps_m=EPS_M)

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(deduplicated)

    return len(rows), len(deduplicated)


def main() -> None:
    lte_count = clean_surabaya_data()
    before_count, after_count = deduplicate_surabaya_data()
    print(f"LTE rows: {lte_count}")
    print(f"Before deduplication: {before_count} -> After: {after_count}")


if __name__ == "__main__":
    main()
