# Three's a Crowd

Can a multi-agent coordinator promise envy-freeness up to one item when an
agent cares who receives a shared resource? With at most two agents or two
items, the promise is always attainable. With three agents and three items,
two ordinary credits and a recipient-dependent execution slot can already
make it impossible.

## Repository map

| Path | Contents |
| --- | --- |
| `paper/` | Anonymous manuscript, supplementary appendix, bibliography, figures, and asset generators |
| `experiments/ef1.py` | Direct swap audit, deletion test, and pseudo-polynomial dynamic program |
| `experiments/constructions.py` | Ring and rival-map instances, constructive witnesses, and the PARTITION reduction |
| `experiments/checks.py` | Exhaustive and seeded checks for the proof constructions and algorithms |
| `experiments/frequency.cpp` | Exact enumeration for the 90-cell EF1/EF2 frequency study |
| `experiments/bounded_solver.py` | CP-SAT counterexample search and independent witness verification |
| `experiments/certificate_search.py` and `certificate_verify.py` | Rational-majorant search and independent integer certificate verification |
| `results/` | Recorded CSV, solver records, checks, and certificate inputs and outputs |

## Recorded results

The CPU runs were recorded on 1 January 2027, machine local time. They used
Python 3.13.7, GCC 16.2.0, OR-Tools 9.15.6755, NumPy 2.4.4, and SciPy 1.18.1
on Windows 11.

- The frequency sweep used 20,000 instances per cell and 1.8 million in
  total. It records the generator, seed, number of EF1 failures, Wilson
  interval, and number of EF2 failures for every cell.
- The constructive checks include 531,441 two-item sign patterns, exact
  enumeration of 1,113 small rival maps, and comparison of the dynamic
  program with full search. The PARTITION audit counted allocations across
  119 inputs.
- The bounded searches produced a verified four-agent, three-item witness
  with utility cap 2 and reproduced the three-agent, three-item utility
  threshold in the tested integer range. Full per-setting records and
  returned tensors are included for reproducibility.
- The exact certificate verifier checked 57,291 pair inequalities and
  verified an upper bound below 0.232043 for the expected number of EF1
  allocations in the 96-agent, 337-item binary construction.

## Build the manuscript and appendix

From the repository root:

```powershell
Set-Location paper
tectonic --keep-logs crowd.tex
tectonic --keep-logs appendix.tex
```

The PDFs of the figures and the generated table fragments are included.
To rebuild the figures and tables from the recorded data, run
`python paper/make_assets.py` and `python paper/make_appendix_tables.py`
from the repository root. The figures use Matplotlib 3.11.1.

## Rerun the experiments

Run these commands from the repository root. The theorem checks and
certificate verifier require only Python's standard library. Install the
optional dependencies with `python -m pip install -r requirements.txt`
for the solver, certificate search, and plot generation.

```powershell
New-Item -ItemType Directory -Force reruns
python -m experiments.checks
python -m experiments.certificate_verify results/certificate_96_337.json

g++ -O3 -Wall -Wextra -std=c++20 experiments/frequency.cpp -o reruns/frequency.exe
.\reruns\frequency.exe reruns/frequency.csv 20000

python -m experiments.bounded_solver reruns/solver-baseline.jsonl --seconds 90 --jobs 5 --expanded-binary
python -m experiments.bounded_solver reruns/solver-extensions.jsonl --group extended --seconds 120 --jobs 3 --expanded-binary
python -m experiments.bounded_solver reruns/solver-retry.jsonl --group retry --seconds 150 --jobs 4

python -m experiments.certificate_search reruns/certificate.json
python -m experiments.certificate_verify reruns/certificate.json
```

The C++ draws use the standard library's integer distribution. Use the
recorded toolchain to compare exact CSVs, since other libraries may map the
same generator state to bounded integers differently. Each CP-SAT solve
uses two internal workers. Status at a time limit can depend on hardware and
scheduling. All included results are from CPU runs.

A possible follow-up is to batch the independent assignment audits for
larger grids on a GPU. The recorded CPU grids and literal swap validator
give reference results for checking an implementation on overlapping
cases.

The manuscript discloses OpenAI Codex assistance with the writing, proofs,
figures, code, and computational checks.
