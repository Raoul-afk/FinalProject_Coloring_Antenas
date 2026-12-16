# AI Disclosure

This file states honestly how AI tools were used in this project, as required by the course.

## Tools used

| Tool | Used by |
|---|---|
| Claude (Anthropic) | Rida BINDECH |
| Gemini | Calixte BERTHIER |
| [TODO: tool name, or "none"] | Emmanuel SANTINI |

## What AI was used for, and which parts are AI-generated or AI-assisted

| Part of the project | AI use | Details |
|---|---|---|
| Presentation slides (proposal, progress report, final demo) | AI-assisted | Claude drafted the slide layouts, the problem statement, the explanation of the graph model and the speaker notes. The group chose the topic, the data and the method, then reviewed and edited the slides. |
| `app.py` (Streamlit interface) | AI-generated, reviewed | Claude wrote the interface. It calls the group's own functions (`build_graph`, `welsh_powell`, `dsatur`, `find_clique`, `draw_background`) and does not change their logic. |
| `welsh_powell.py` | Small AI-assisted change | Claude moved the code that runs the coloring and opens the map under `if __name__ == "__main__":`, so that the interface can import the function. The algorithm itself was written by [TODO]. |
| `README.md` | AI-assisted | Claude drafted the README from the code, the data and the results; the group checked and completed it. |
| Data scripts (`data/cleaning_data.py`, `Dataset_to_Graph.py`) | AI - assisted | Gemini wrote the code for the data cleaning and transformation into a graph based on the instruction and the architecture I gave  after some modifications |
| Algorithms ( `Dsatur.py`, `Clique.py`) and map (`graph_map.py`) | AI generated | Gemini wrote the code for Dsatur and clique algorithms after being given the context it should be integrated into . AI helped for finding the complexity of algorithms |

## How we checked and understood the AI output

- We ran the interface on the 4 operators and compared its numbers with the group's own scripts run from the terminal: they match (for example XL: 90 frequencies with Welsh-Powell, 89 with DSatur, lower bound 85).
- Every coloring is verified by `count_conflicts`, which counts the edges whose two antennas share a frequency: it is 0 for all operators and all settings.
- We checked the optimal cases by hand logic: when the number of frequencies equals the size of a clique, no plan can use fewer.
- We read the generated code line by line, and every group member can explain how the graph is built, how each algorithm works and what the interface shows.
- [TODO: add any other check you did]
