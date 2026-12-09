import json
from matplotlib import colormaps

from graph_map import OPERATOR, GRAPH_FILE, load_graph, draw_graph


def dsatur(neighbors: dict[int, list[int]]) -> dict[int, int]:
    """Colorie le graphe avec DSATUR (saturation max, puis degré max, puis ID croissant)."""
    colors: dict[int, int] = {}
    uncolored = set(neighbors.keys())
    neighbor_colors: dict[int, set[int]] = {u: set() for u in neighbors}
    degrees: dict[int, int] = {u: len(neighbors[u]) for u in neighbors}

    while uncolored:
        node = max(
            uncolored,
            key=lambda u: (len(neighbor_colors[u]), degrees[u], -u),
        )

        used = neighbor_colors[node]
        color = 1
        while color in used:
            color += 1
        colors[node] = color
        uncolored.remove(node)

        for v in neighbors[node]:
            if v in uncolored:
                neighbor_colors[v].add(color)

    return colors


def load_edges_from_json(path: str) -> dict[int, list[int]]:
    """Charge le dictionnaire d'adjacence d'un fichier graph_*.json."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    edges = {int(k): list(v) for k, v in data["edges"].items()}
    num_nodes = data.get("num_nodes", len(edges))
    for i in range(num_nodes):
        edges.setdefault(i, [])
    return edges


def count_conflicts(colors: dict[int, int], neighbors: dict[int, list[int]]) -> int:
    return sum(
        1
        for u in neighbors
        for v in neighbors[u]
        if u < v and colors[u] == colors[v]
    )


if __name__ == "__main__":
    positions, neighbors = load_graph(GRAPH_FILE)
    colors = dsatur(neighbors)

    conflicts = count_conflicts(colors, neighbors)
    num_colors = max(colors.values()) if colors else 0

    print("Frequencies used:", num_colors)
    print("Conflicts:", conflicts)

    node_colors = [colormaps["hsv"]((colors[node] * 0.618) % 1) for node in positions]
    draw_graph(
        positions,
        neighbors,
        node_colors,
        f"DSATUR, {OPERATOR}: {num_colors} frequencies",
    )
