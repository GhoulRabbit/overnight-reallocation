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

The first run downloads twelve quarterly transaction workbooks and twelve quarterly JSON responses from the Federal Reserve Bank of New York. It caches them in cache/, verifies every SHA-256 digest, runs the finite checks in a temporary directory and compares the fourteen output files with results/. To write an independent copy, pass `--out my_results` with a new destination. For an offline run supply `--raw path_to_files` containing all 24 files under the names in [sources.json](data/sources.json). A changed upstream byte stops the run. Preserve earlier downloads if a revision appears. No external accounts, proprietary feeds, raw transaction files or personal credentials are bundled. Original data remain subject to the source's terms.

Version 2.0 retains the original eight result files and adds six. The article compiles with two passes of XeLaTeX on paper.tex using Times New Roman and TeX Gyre Termes Math. No TeX installation is needed to run the numerical work.

## From records to results

All amount columns are in millions of dollars. A transition is dated by its two operation dates. CSV files are UTF-8 with LF line endings.

* [source.py](code/source.py) reconciles dates, award sizes, rates, maturity links, participants and accepted versus settled totals. The shortfall of 3,600 on January 5, 2023 is included in the reconciliation. The rank computation and the exact check of all group sums are independent of the precision of the least-squares proposal.
* [engine.py](code/engine.py) constructs minimum paths, evaluates intervals and computes cyclic and retrospective calendars. [network.py](code/network.py) solves the active-list problems, rounds the proposed primal and dual to integers and checks both signs and costs by the lower bound in equation (6). Equal objectives and all feasibility checks are required. The solver chooses among tied positions internally. Published quantities depend on objective values alone.
* [checks.py](code/checks.py) enumerates small paths, anonymous assignments and calendars. [run.py](code/run.py) produces all tables and the reconciliation summary.

## Reading the original tables

1. [flows.csv](results/flows.csv) gives the first three rows and the total row of Table 1. The row three_totals treats each group as a single position. For a three-year total, sum the transition amounts without weighting by time to maturity.
2. [changes.csv](results/changes.csv) supplies the date examples and the three October-to-September comparisons. For each period select by the to field. For the 18 small changes filter the absolute difference between settled_to and settled_from to at most 1,000.
3. [intervals.csv](results/intervals.csv) gives the two ingredients of the snapshot bound and its value for all 144 intervals across the four scopes. The positive_net column sums daily positive changes in the relevant total.
4. [network.csv](results/network.csv) gives the dimensions and exactly matched objective per interval under two cap schedules. Subtract positive_net from primal_equals_dual. Sum the last column within a cap schedule and scope. For grouped totals add the across column in changes.csv once to the three within-group minima. The residual freeze uses the observed bank_pd offset in place of its minimum.
5. [calendars.csv](results/calendars.csv) stores the fixed base and incremental bounds separately. Add fixed_base to each score. For the cyclic mean first divide cyclic_sum_increments by cyclic_starts.
6. [designs.csv](results/designs.csv) records successive endpoints for each fixed or optimized design.
7. [cyclic.csv](results/cyclic.csv) includes all starts. Indices begin at 1 for the first interior date, with 0 reserved for the opening date.
8. [summary.json](results/summary.json) includes the spelling and settlement sensitivities, test counts and central totals. Dollar values in the paper's tables are divided by 1,000 for billions. Percentage denominators for Table 2 use the observed 22,957,739.

## Checking daily counts and schedules

9. [counts.csv](results/counts.csv) records the 36 monthly intervals in each of four panels. Add the split, activity and excess columns. For the grouped series add the across-group offset once. [counts.py](code/counts.py) computes the lower bound directly from the endpoints, daily participation counts and totals. It reads a candidate binary mask for interior dates, inserts the public endpoints, checks the counts and solves a separate flow problem to construct amounts. The observed endpoint balances, daily totals, mask, caps and offset are all checked.
10. [windows.csv](results/windows.csv) contains the sharp cumulative endpoints for all common horizons through twenty. The final row uses the actual spells. [windows.py](code/windows.py) implements the pairing rules, checks released counts and evaluates the price bounds. At one date use rank matching. At two dates use the pair formula. Equality of maxima at 10 and 12 gives 11 by nesting. Equality with the two full-spell assignments at 20 and 16 gives all remaining horizons. A row describes two separately attainable values.
11. [window_checks.csv](results/window_checks.csv) verifies the adjacent cutoffs against the complete histories, also after merging three spelling pairs or omitting the settlement exception. The omitted-date experiment joins the neighboring operations.
12. [critical.csv](results/critical.csv) compares adding one count with adding every other count at the same length, conditional on all shorter ones. The alternative column gives the omitted count in a feasible assignment. Both experiments use the same positive sizes on every date.
13. [schedules.csv](results/schedules.csv) encodes the common required windows, the two minimal closed schedules and the least schedule valid for all size lists on these histories. Each cell after the start date gives the last included end date. Include all intermediate ends in operation order. Exclude the start itself when counting entries. The last sample date has no later end. Summing row lengths gives 2,742, 2,744, 2,744 and 234,212 entries.
14. [deviations.csv](results/deviations.csv) gives a strict endpoint change in millions for each of the 217 individually required longer windows. The final row combines two windows, with a vertical bar between their respective start and end dates. That deviation raises the maximum by 13 when both four-operation counts are missing. [schedule.py](code/schedule.py) reconstructs each complete alternative panel. It independently checks its entire count table against the benchmark and tests that every changed count contains one of the indicated windows. Every adjacent pair has both a continuing label and an unused label, which supplies the remaining obstructions.

## Numeric certificates

The five spell and schedule archives and the count archive in [certificates](certificates/) contain integer or Boolean NumPy arrays. All use zero-based positions. The reader loads them with pickle disabled. The proposed assignments are hypothetical. The verification does not depend on a solver reporting optimality.

* In the main, merged and omitted archives, lower prices are stored by date and descending positive rank. Equal amounts receive equal prices. The two rows of upper prices are the positive and negative sign-change prices. The program computes the inequalities in the paper by running a shortest-path recursion or a two-state recursion on each spell. The calendar archive handles the two individual-window experiments.
* For each rank witness, sort spells by start and end. Assign each spell the first anonymous column free since at least one operation before that start. Read ranks in date order, then increasing column order among occupied columns. Check every permutation, restore the amounts, and compute the offset from the smaller of total increases and total decreases.
* In the schedule archive, each row of the intervals array records the start, end, endpoint indicator (0 for a minimum and 1 for a maximum), and two fixed segment boundaries. The sample may be padded with one zero row on either side. Permute column tails at the window end. Reassign ranks only between the fixed boundaries. The three choice arrays encode the analogous two permutations and the interior ranks of the five-operation example. The remaining arrays give one lower price vector on the common schedule and two upper price pairs, one for each minimal schedule.
* The count archive contains candidate support masks in the panel order produced by source.py. Snapshot rows are blank. The checker takes them from the reconstructed panel.

## Finding and verifying the bounds

The numerical search can be separated from verification. The main run evaluates the supplied finite certificates against the freshly reconciled inputs. It does not search again for a particular solution among tied optima. Other optimizers can construct equivalent certificates as follows.

For the minimum, work on the canonical system of spells. For each date, spell and distinct positive amount threshold, introduce a variable in the unit interval for membership above or at that threshold. Fix membership when the containment rank bounds force it. Sum memberships to the observed number above or at each threshold. Impose nesting within each spell and date. Integrate positive membership changes against the successive gaps in the union of adjacent thresholds, including entry from zero. Linearize each positive change with a nonnegative variable. Cumulative sums of the dual prices on the daily rank equations give candidate amount prices. To construct an assignment, try retaining integral entries and solving for the remaining binary memberships. Local repairs can fix both boundary rows of a segment and solve just the interior. A separate full-spell assignment is needed at each saturation endpoint.

For the maximum, use a binary state on each edge of a spell, fixed at one on entry and zero on exit. For consecutive states introduce positive and negative change indicators. Their difference equals the first state less the next. Bound the positive indicator by the first state and by one minus the next state. Link the daily positive and negative counts to selectors on the daily size list. Maximize selected positive amounts less selected negative amounts. Dual values on the daily linking equations supply candidate prices. Given the states, assign the largest sizes to positive signs and the smallest to negative signs.

To search for small schedules, start with a full-spell optimizing assignment. On the common interior of two spells try ordering amounts in the same direction for the lower endpoint and in alternating directions for the upper endpoint. Also try permuting tails among all spells active on an interior and reoptimizing a segment around it. A strict improvement forces the enclosing window if all changes to counts occur on its superintervals. Close the resulting collection under subintervals and recompute the price bounds. Residual gaps identify locations to search for more deviations. The last obstruction links two windows. Once the lower prices work on the common collection and upper prices work on both extensions, the necessity and sufficiency checks cover every closed schedule.

The separate [small-panel test](code/test_windows.py) enumerates all 16,807 histories with three labels and five nonempty dates, and optimizes directly by permutations. The 14 closed schedules containing all adjacent pairs give 23,710 distinct cases. It verifies the matching rules and the criterion for uniqueness of the spell multiset. Run it separately with `python -B code/test_windows.py`.
