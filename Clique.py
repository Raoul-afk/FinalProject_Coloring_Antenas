

from graph_map import OPERATOR, GRAPH_FILE, load_graph, draw_graph


def find_clique(neighbors: dict[int, list[int]]) -> list[int]:
    """Return a greedy clique (list of antenna IDs all connected to each other)."""
    adj = {u: set(vs) for u, vs in neighbors.items()}
    best_clique: list[int] = []

    # Sort starting nodes by degree (highest first) to find larger cliques faster
    sorted_nodes = sorted(adj, key=lambda node: len(adj[node]), reverse=True)

    for start in sorted_nodes:
        clique = [start]
        # Check candidates in descending order of degree as well
        candidates = sorted(adj[start], key=lambda node: len(adj[node]), reverse=True)
        for candidate in candidates:
            if candidate != start and all(candidate in adj[member] for member in clique):
                clique.append(candidate)

        if len(clique) > len(best_clique):
            best_clique = clique

    return best_clique


if __name__ == "__main__":
    positions, neighbors = load_graph(GRAPH_FILE)
    clique = find_clique(neighbors)
    clique_set = set(clique)

    print(f"Operator: {OPERATOR}")
    print(f"Clique size (lower bound): {len(clique)}")
    print(f"Antennas in clique: {clique}")
