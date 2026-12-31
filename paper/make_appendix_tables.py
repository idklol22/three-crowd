"""Generate appendix tables from the simulation and CP-SAT records."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / "results"
ROW = r" \\"


def frequency_rows():
    with (DATA / "frequency.csv").open(newline="", encoding="utf-8") as stream:
        rows = {
            (row["family"], int(row["credit_cap"]), int(row["agents"]), int(row["items"])): row
            for row in csv.DictReader(stream)
        }
    assert len(rows) == 90
    assert all(int(row["trials"]) == 20_000 for row in rows.values())
    assert all(int(row["no_ef2"]) == 0 for row in rows.values())
    columns = [("any", 0), ("random_slot", 10), ("ring_slot", 3),
               ("ring_slot", 10), ("ring_slot", 100)]
    lines = []
    for agents in range(3, 6):
        if agents > 3:
            lines.append(r"\addlinespace")
        for items in range(3, 9):
            cells = [str(agents) if items == 3 else "", str(items)]
            cells.extend(
                f'{int(rows[family, cap, agents, items]["no_ef1"]):,}'
                for family, cap in columns
            )
            lines.append(" & ".join(cells) + ROW)
    return lines


def solver_records():
    best = {}
    rank = {"UNKNOWN": 0, "INFEASIBLE": 1, "FEASIBLE": 1, "OPTIMAL": 1}
    for path in sorted(DATA.glob("solver-*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            key = (row["no_chores"], row["agents"], row["items"], row["cap"])
            current = best.get(key)
            if current and rank[current["solver"]] and rank[row["solver"]]:
                assert (current["solver"] == "INFEASIBLE") == (row["solver"] == "INFEASIBLE")
            score = (rank[row["solver"]], row["time_limit_s"])
            if current is None or score > (rank[current["solver"]], current["time_limit_s"]):
                best[key] = row
    assert len(best) == 20
    assert sum(r["solver"] == "UNKNOWN" for r in best.values()) == 5
    return best


def solver_rows(records):
    outcomes = {
        "UNKNOWN": "Timed out",
        "INFEASIBLE": "Ruled out",
        "FEASIBLE": "Witness",
        "OPTIMAL": "Witness",
    }
    lines = []
    last_domain = None
    for (no_chores, n, m, cap), row in sorted(records.items()):
        if last_domain is not None and last_domain != no_chores:
            lines.append(r"\addlinespace")
        domain = "No chores" if no_chores else "Unrestricted"
        lines.append(f'{domain} & {n} & {m} & {cap} & '
                     f'{row["time_limit_s"]} & {outcomes[row["solver"]]}' + ROW)
        last_domain = no_chores
    return lines


def witness_rows(records):
    row = records[False, 4, 3, 2]
    assert row["literal_ef1_allocations"] == 0
    return [
        " & ".join([str(observer), *(f'({",".join(map(str, v))})' for v in entries)]) + ROW
        for observer, entries in enumerate(row["witness"], start=1)
    ]


if __name__ == "__main__":
    records = solver_records()
    for name, lines in [
        ("appendix-frequency.tex", frequency_rows()),
        ("appendix-solver.tex", solver_rows(records)),
        ("appendix-witness.tex", witness_rows(records)),
    ]:
        lines.append(r"\bottomrule")
        (ROOT / "research" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
