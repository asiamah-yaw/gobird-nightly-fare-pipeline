"""List every data check, whether it fails or warns, and which of Rafiq's tables wait for it.

    python evidence/phase8/what_each_check_stops.py

Reads dbt/target/manifest.json, which dbt writes in every nightly run. dbt holds a table back when a check before it
fails. A check comes before a table when everything the check reads is also behind that table.
"""
import json
import pathlib

FIGURES = {"average_fare_by_airline", "popular_routes", "fares_by_season"}
parents = json.loads((pathlib.Path(__file__).resolve().parents[2] / "dbt/target/manifest.json").read_text(encoding="utf-8"))
nodes, parents = parents["nodes"], parents["parent_map"]


def behind(node):
    found = set()
    for parent in parents.get(node, []):
        found |= {parent} | behind(parent)
    return found


figures = {node.split(".")[-1]: behind(node) for node in parents if node.split(".")[-1] in FIGURES}
groups = {}
for node in parents:
    if node.startswith("test."):
        held = sorted(name for name, before in figures.items() if set(parents[node]) <= before)
        if nodes[node]["config"]["severity"].lower() == "warn":
            group = "WARNS. An email is sent and the figures are new"
        elif held:
            group = "FAILS BEFORE THE FIGURES. Held back at the last good night: " + ", ".join(held)
        else:
            group = "FAILS AFTER THE FIGURES. The table is new, and the morning page says not to use it"
        groups.setdefault(group, []).append(nodes[node]["name"])
for group, names in sorted(groups.items(), key=lambda item: (item[0].startswith("WARNS"), item[0])):
    print(f"{group} ({len(names)} checks)")
    print("".join(f"  {name}\n" for name in sorted(names)))
