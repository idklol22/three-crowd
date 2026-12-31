"""Rebuild the three vector figures and LaTeX data macros."""
import csv
from decimal import Decimal, ROUND_CEILING
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parent
FONT = "#222222"
plt.rcParams.update({
    "font.size": 9.5,
    "font.family": "serif",
    "mathtext.fontset": "stix",
    "pdf.fonttype": 42,
    "pdf.use14corefonts": False,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.labelcolor": FONT,
    "text.color": FONT,
})


def save(fig, name):
    fig.savefig(ROOT / "figures" / name, metadata={
        "Author": "", "Creator": "Matplotlib", "CreationDate": None, "ModDate": None,
    })
    plt.close(fig)


def heading(ax, text):
    ax.text(.5, .93, text, fontweight="bold", ha="center", va="center")


def ring():
    fig, panels = plt.subplots(1, 3, figsize=(6.75, 2.12))
    fig.subplots_adjust(left=.012, right=.988, bottom=.145, top=.97, wspace=.14)
    for ax in panels:
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.axis("off")

    ax = panels[0]
    heading(ax, "Slot utilities")
    ax.text(.57, .77, "Slot holder", ha="center")
    ax.text(.095, .41, "Agent", va="center", ha="center", rotation=90)
    for i, role in enumerate(("h", "r", "s")):
        ax.text(.37 + i * .205, .65, f"${role}$", ha="center", va="center")
        ax.text(.216, .53 - i * .13, f"${role}$", ha="center", va="center")
    for i, values in enumerate(((2, 0, 4), (4, 2, 0), (0, 4, 2))):
        for j, value in enumerate(values):
            x, y = .37 + j * .205, .53 - i * .13
            fill = "#f4f4f4" if i == j else "#ffffff"
            ax.add_patch(Rectangle((x - .103, y - .065), .205, .13,
                                   facecolor=fill, edgecolor="#c6c6c6", linewidth=.55))
            ax.text(x, y, str(value), ha="center", va="center")
    ax.text(.55, .087, "Credit values: 1 and 2", ha="center")

    ax = panels[1]
    heading(ax, "Forced credit tie")
    ax.text(.5, .68, r"$h\to s:\; W_s\leq W_h$", ha="center")
    ax.text(.5, .51, r"$s\to h:\; W_h\leq W_s$", ha="center")
    ax.plot([.22, .78], [.41, .41], color="#aaa", linewidth=.65)
    ax.text(.5, .28, r"$W_h=W_s=0$", ha="center", fontsize=11)
    ax.text(.5, .087, r"Both credits go to $r$", ha="center")

    ax = panels[2]
    heading(ax, "Envy after one deletion")
    ax.text(.5, .68, r"$s\to r$", ha="center", fontsize=11)
    ax.text(.5, .51, r"Credit total: $1+2=3$", ha="center")
    ax.plot([.12, .88], [.41, .41], color="#aaa", linewidth=.65)
    ax.text(.5, .28, r"Best deletion: $2$", ha="center")
    ax.text(.5, .087, r"Remaining gain: $3-2=1$", ha="center", fontweight="bold")
    fig.text(.5, .052, r"$h$ holds the slot; $r$ is $h$'s rival; $s$'s rival is $h$; $W_i$ is agent $i$'s credit total.",
             ha="center", va="center")
    save(fig, "rival-instance.pdf")


def threshold():
    fig, ax = plt.subplots(figsize=(3.22, 1.42))
    fig.subplots_adjust(left=.025, right=.975, top=.985, bottom=.045)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    ax.text(.65, .94, "Number of items", ha="center", va="center")
    ax.text(.469, .77, "1 or 2", ha="center", va="center")
    ax.text(.807, .77, "3 or more", ha="center", va="center")
    ax.text(.181, .77, "Agents", ha="center", va="center")
    for row, caption in enumerate(("1 or 2", "3 or more")):
        y = .62 - row * .28
        ax.text(.181, y - .139, caption, ha="center", va="center")
        for col in range(2):
            x = .298 + .339 * col
            fails = row == col == 1
            ax.add_patch(Rectangle((x, y - .28), .339, .28,
                                   facecolor="#e2e2e2" if fails else "white",
                                   edgecolor="#777777", linewidth=.7))
            ax.text(x + .1695, y - .14, "Can fail" if fails else "Guaranteed",
                    ha="center", va="center", fontweight="bold" if fails else "normal")
    save(fig, "existence-threshold.pdf")


def frequency(rows):
    fig, ax = plt.subplots(figsize=(3.23, 2.12))
    fig.subplots_adjust(left=.215, right=.98, top=.965, bottom=.22)
    for n, marker, dash, shade, offset in [
        (3, "o", "-", "#1c1c1c", -.07),
        (4, "s", "--", "#505050", 0),
        (5, "^", ":", "#767676", .07),
    ]:
        selected = sorted(
            (r for r in rows if r["family"] == "ring_slot" and r["credit_cap"] == "10"
             and int(r["agents"]) == n), key=lambda r: int(r["items"]),
        )
        assert len(selected) == 6
        x = [int(r["items"]) + offset for r in selected]
        p = [int(r["no_ef1"]) / int(r["trials"]) for r in selected]
        lo = [max(0, y - float(r["wilson_lower"])) for y, r in zip(p, selected)]
        hi = [max(0, float(r["wilson_upper"]) - y) for y, r in zip(p, selected)]
        ax.errorbar(x, p, yerr=(lo, hi), color=shade, marker=marker, linestyle=dash,
                    capsize=1.8, linewidth=1.15, markersize=3.2, label=f"{n} agents")
    ax.set(xlabel="Number of items", ylabel="No EF1 allocation",
           xlim=(2.78, 8.22), xticks=range(3, 9), ylim=(-.037, 1.025),
           yticks=[0, .25, .5, .75, 1])
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="y", color="#dedede", linewidth=.6)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", frameon=False, handlelength=1.6,
              borderaxespad=.2, labelspacing=.26)
    save(fig, "ring-frequency.pdf")


def facts(rows):
    check = json.loads((ROOT.parent / "results" / "checks.json").read_text(encoding="utf-8"))
    cert = json.loads((ROOT.parent / "results" / "certificate-verification.json").read_text(encoding="utf-8"))
    assert cert["bound_below_one"] and cert["damaged_certificate_rejected"]
    assert len(rows) == 90 and {int(r["trials"]) for r in rows} == {20000}
    assert sum(int(r["no_ef2"]) for r in rows) == 0
    macros = {
        "ExperimentTotal": sum(int(r["trials"]) for r in rows),
        "CellTrials": int(rows[0]["trials"]),
        "ExperimentCells": len(rows),
        "ExperimentSeed": int(rows[0]["seed"]),
        "ReductionAllocations": check["reduction"]["allocations"],
        "RingAllocations": check["ring"]["allocations_deletion"],
        "CertificateAgents": cert["agents"],
        "CertificateItems": cert["items"],
        "CertificateInequalities": cert["pair_inequalities_checked"],
    }
    for family, prefix in (("any", "AllRandom"), ("random_slot", "RandomSlot")):
        subset = [r for r in rows if r["family"] == family]
        macros[f"{prefix}Trials"] = sum(int(r["trials"]) for r in subset)
        macros[f"{prefix}Failures"] = sum(int(r["no_ef1"]) for r in subset)
    lines = [r"% Generated from results by make_assets.py."]
    for name, result in macros.items():
        value = f"{result:,}" if name != "ExperimentSeed" else str(result)
        lines.append(rf"\newcommand{{\{name}}}{{{value}}}")
    rounded = Decimal(cert["upper_bound"]).quantize(Decimal("0.000001"), rounding=ROUND_CEILING)
    lines.append(rf"\newcommand{{\CertificateBound}}{{{rounded}}}")
    (ROOT / "research" / "facts.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    with (ROOT.parent / "results" / "frequency.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    ring()
    threshold()
    frequency(rows)
    facts(rows)
