"""Step 2: color the graph with the Welsh-Powell algorithm (1 color = 1 frequency)."""

from matplotlib import colormaps

from graph_map import OPERATOR, GRAPH_FILE, load_graph, draw_graph


def welsh_powell(neighbors):
    """Return colors[node] = frequency number (1, 2, 3, ...)."""
    # 1. Sort the nodes by degree, highest first.
    sorted_nodes = sorted(neighbors, key=lambda node: len(neighbors[node]), reverse=True)

    colors = {}
    for node in sorted_nodes:
        # 2. Find the colors already used by the neighbors.
        used_colors = {colors[other] for other in neighbors[node] if other in colors}

        # 3. Give the node the smallest free color.
        color = 1
        while color in used_colors:
            color += 1
        colors[node] = color

    return colors


if __name__ == "__main__":
    positions, neighbors = load_graph(GRAPH_FILE)
    colors = welsh_powell(neighbors)

    # Check: two connected nodes must never have the same color.
    conflicts = sum(1 for u in neighbors for v in neighbors[u]
                    if u < v and colors[u] == colors[v])
    number_of_colors = max(colors.values())

    print("Frequencies used:", number_of_colors)
    print("Conflicts:", conflicts)

    # Display (the multiplication by 0.618 and %1 transfert colors to the good interval).
    node_colors = [colormaps["hsv"]((colors[node] * 0.618) % 1) for node in positions]
    draw_graph(positions, neighbors, node_colors,
               f"Welsh-Powell, {OPERATOR}: {number_of_colors} frequencies")
