# Replication

Use 64-bit Python 3.12, a fresh virtual environment and the three pinned wheels in requirements.txt. From the repository root run

```
python -m venv .venv
```

Activate it with `.venv\Scripts\activate` on Windows or `. .venv/bin/activate` on a POSIX shell. Then run

```
python -m pip install --only-binary=:all: -r requirements.txt
python -B code/run.py
```

The first run downloads twelve quarterly transaction workbooks and twelve quarterly JSON responses from the Federal Reserve Bank of New York. It caches them in cache/, verifies every SHA-256 digest, computes in a temporary directory and compares the eight output files with results/. To write an independent copy, pass `--out my_results` with a new destination. For an offline run supply `--raw path_to_files` containing all 24 files under the names in [sources.json](data/sources.json). A changed upstream byte stops the run. Preserve earlier downloads if a revision appears. No external accounts, proprietary feeds, raw transaction files or personal credentials are bundled. Original data remain subject to the source's terms.

The article compiles with two passes of XeLaTeX on paper.tex using Times New Roman and TeX Gyre Termes Math. No TeX installation is needed to run the numerical work.

## From records to results

All amount columns are in millions of dollars. A transition is dated by its two operation dates. CSV files are UTF-8 with LF line endings.

* [source.py](code/source.py) reconciles dates, award sizes, rates, maturity links, participants and accepted versus settled totals. The shortfall of 3,600 on January 5, 2023 is included in the reconciliation. The rank computation and the exact check of all group sums are independent of the precision of the least-squares proposal.
* [engine.py](code/engine.py) constructs minimum paths, evaluates intervals and computes cyclic and retrospective calendars. [network.py](code/network.py) solves the active-list problems, rounds the proposed primal and dual to integers and checks both signs and costs by the lower bound in equation (6). Equal objectives and all feasibility checks are required. The solver chooses among tied positions internally. Published quantities depend on objective values alone.
* [checks.py](code/checks.py) enumerates small paths, anonymous assignments and calendars. [run.py](code/run.py) produces all tables and the reconciliation summary.

## Reading the eight outputs

1. [flows.csv](results/flows.csv) gives the first three rows and the total row of Table 1. The row three_totals treats each group as a single position. For a three-year total, sum the transition amounts without weighting by time to maturity.
2. [changes.csv](results/changes.csv) supplies the date examples and the three October-to-September comparisons. For each period select by the to field. For the 18 small changes filter the absolute difference between settled_to and settled_from to at most 1,000.
3. [intervals.csv](results/intervals.csv) gives the two ingredients of the snapshot bound and its value for all 144 intervals across the four scopes. The positive_net column sums daily positive changes in the relevant total.
4. [network.csv](results/network.csv) gives the dimensions and exactly matched objective per interval under two cap schedules. Subtract positive_net from primal_equals_dual. Sum the last column within a cap schedule and scope. For grouped totals add the across column in changes.csv once to the three within-group minima. The residual freeze uses the observed bank_pd offset in place of its minimum.
5. [calendars.csv](results/calendars.csv) stores the fixed base and incremental bounds separately. Add fixed_base to each score. For the cyclic mean first divide cyclic_sum_increments by cyclic_starts.
6. [designs.csv](results/designs.csv) records successive endpoints for each fixed or optimized design.
7. [cyclic.csv](results/cyclic.csv) includes all starts. Indices begin at 1 for the first interior date, with 0 reserved for the opening date.
8. [summary.json](results/summary.json) includes the spelling and settlement sensitivities, test counts and central totals. Dollar values in the paper's tables are divided by 1,000 for billions. Percentage denominators for Table 2 use the observed 22,957,739.
