import pandas as pd

cols = [
    "radio", "mcc", "net", "area", "cell", "unit",
    "lon", "lat", "range", "samples", "changeable",
    "created", "updated", "averageSignal"
]

df = pd.read_csv("510.csv", header=None, names=cols)

sby = df[
    (df["lat"].between(-7.35, -7.20)) &
    (df["lon"].between(112.62, 112.84))
].copy()

# LTE + 2G (GSM), sans filtre sur samples
sby_lte_2g_all = sby[sby["radio"].isin(["LTE", "GSM"])].copy()

print("Total LTE + 2G (tous samples):", len(sby_lte_2g_all))
sby_lte_2g_all.to_csv("surabaya_lte_2g_all.csv", index=False)