"""Check the two minimal subinterval-closed schedules, with no optimizer.

Indices in the certificates are zero-based. CSV output uses operation dates.
Only the benchmark spell multiset and the daily sorted amounts enter here.
"""
from collections import deque
from pathlib import Path
import csv
import numpy as np

from windows import (bounded, check, lanes, lower_bound, offset, spells,
                     upper_bound)

FILES = Path(__file__).resolve().parents[1] / 'certificates'


def closure(n, intervals):
    """Rightmost reported end at each start. Include all adjacent pairs."""
    right = list(range(1, n)) + [n-1]
    for a, b in intervals:
        check(0 <= a < b < n, 'invalid interval')
        right[a] = max(right[a], b)
    for a in range(1, n):
        right[a] = max(right[a], right[a-1])
    return tuple(right)


def borders(right):
    return [(a, b) for a, b in enumerate(right)
            if a < b and (a == 0 or b > right[a-1])]


def size(right):
    return sum(b-a for a, b in enumerate(right))


def robust(n, runs):
    """Find the windows that fix the matching for every list of amounts."""
    needed = []
    for i, (a, b) in enumerate(runs):
        last = a
        for c, d in runs[:i]:
            if c < a <= d and b != d:
                last = max(last, min(b, d)+1)
        if last > a:
            needed.append((a-1, last))
    return closure(n, needed)


def pair_ends(runs, right, upper):
    """Remove known interiors and match the remaining end dates."""
    first = (0,) + tuple(right[:-1])
    keep, starts, ends = [], [], []
    for a, b in runs:
        if b < first[a]:
            keep.append((a, b))
        else:
            starts.append(a)
            ends.append(b)
    starts.sort(reverse=True)
    pool = (deque(), deque())
    for b in sorted(ends):
        while starts and first[starts[-1]] <= b:
            a = starts.pop()
            pool[a % 2].append(a)
        same, other = pool[b % 2], pool[1-b % 2]
        check(same or other, 'infeasible end date')
        if upper:
            a = same.pop() if same else other.popleft()
        elif not other or (same and same[-1] > other[-1]):
            a = same.pop()
        else:
            a = other.pop()
        keep.append((a, b))
    check(not starts and not any(pool), 'unmatched starts')
    return sorted(keep)


def counts(mask):
    """For a <= b the (a,b) entry counts all spells covering [a,b]."""
    n = len(mask)
    z = np.zeros((n, n), dtype=np.int32)
    a, b = np.asarray(spells(mask)).T
    np.add.at(z, (a, b), 1)
    z = np.cumsum(z, axis=0, dtype=np.int32)
    return np.cumsum(z[:, ::-1], axis=1, dtype=np.int32)[:, ::-1]


def fill(values, mask, ranks):
    """Use each positive rank once on its date, in anonymous column order."""
    y = np.zeros_like(values)
    t, i = np.nonzero(mask)
    check(ranks.shape == t.shape, 'number of ranks')
    check(np.all((ranks >= 0) & (ranks < values.shape[1])), 'rank range')
    hit = np.zeros_like(mask)
    hit[t, ranks] = True
    check(np.array_equal(hit, values > 0), 'rank permutation')
    y[t, i] = values[t, ranks]
    return y


def deviation(benchmark, table, lists, tests, orders, l, r, ranks, upper):
    """Verify a full alternative panel, including every unreported window."""
    n, m = benchmark.shape
    y = np.pad(benchmark, ((1, 1), (0, 0)))
    check(-1 <= l and r <= n and l+1 < r, 'segment endpoints')
    check(len(tests) == len(orders), 'splice count')
    for (a, b), p in zip(tests, orders):
        check(l <= a < b <= r and 0 <= a < b < n, 'splice interval')
        check(np.array_equal(np.sort(p), np.arange(m)), 'invalid permutation')
        moved = p != np.arange(m)
        check(np.all(y[a+2:b+1, moved] > 0), 'interior continuity')
        y[b+1:] = y[b+1:, p]
    # l and r are fixed, possibly the zero rows outside the sample.
    mask = y[l+2:r+1] > 0
    end = int(mask.sum())
    y[l+2:r+1] = fill(lists[l+1:r], mask, ranks[:end])
    y = y[1:-1]
    check(np.array_equal(-np.sort(-y), lists), 'amount lists')
    changed = np.triu(counts(y > 0) != table)
    a, b = np.nonzero(changed)
    permitted = np.zeros(len(a), dtype=bool)
    for first, last in tests:
        permitted |= (a <= first) & (last <= b)
    check(len(a) and permitted.all(), 'changed an unrelated count')
    delta = offset(y) - offset(benchmark)
    check(delta > 0 if upper else delta < 0, 'missing strict improvement')
    return end, delta


def verify(out, x, dates):
    n, m = x.shape
    q = -np.sort(-x)
    runs = spells(x > 0)
    active = lanes(runs, x.shape)
    table = counts(active)
    pairs = np.sum(active[1:] & active[:-1], axis=1)
    spare = np.sum(~(active[1:] | active[:-1]), axis=1)
    check(pairs.min() >= 1 and spare.min() >= 1, 'split at any adjacent pair')
    with np.load(FILES / 'main.npz', allow_pickle=False) as z:
        benchmarks = [fill(q, active, bounded(z[k])) for k in ('min_all', 'max_all')]
    endpoints = [offset(y) for y in benchmarks]
    with np.load(FILES / 'schedule.npz', allow_pickle=False) as z:
        data = {k: bounded(z[k]) for k in z.files}
    rows = data['intervals']
    check(rows.shape[1] == 5, 'schedule header')
    core = closure(n, rows[:, :2])
    check([(a, b) for a, b in borders(core) if b > a+1] ==
          [tuple(row[:2]) for row in rows], 'core antichain')
    check(data['permutations'].shape == (len(rows), m), 'order dimensions')
    proofs = []
    tail = data['ranks']
    for (a, b, upper, l, r), order in zip(rows, data['permutations']):
        check(upper in (0, 1), 'endpoint index')
        used, change = deviation(benchmarks[upper], table, q, [(a, b)],
                                 [order], l, r, tail, upper)
        tail = tail[used:]
        proofs.append([dates[a], dates[b], 'upper' if upper else 'lower', change])
    check(not len(tail), 'unused ranks')
    # One more deviation rules out every schedule that misses both windows.
    options = data['choice']
    check(options.shape == (2, 2), 'two windows')
    used, delta = deviation(benchmarks[1], table, q, options, data['choice_order'],
                            int(options.min()), int(options.max()),
                            data['choice_ranks'], True)
    check(used == len(data['choice_ranks']), 'choice ranks')
    plans = [closure(n, borders(core) + [(a, b)]) for a, b in options]
    check(plans[0] != plans[1] and size(plans[0]) == size(plans[1]) > size(core),
          'distinct minimal schedules')
    families = [core, *plans]
    for j, right in enumerate(families):
        H = lanes(pair_ends(runs, right, bool(j)), x.shape)
        info = np.triu(np.arange(n) <= np.asarray(right)[:, None])
        check(np.array_equal(counts(H)[info], table[info]), 'published counts')
        if j == 0:
            price = np.zeros_like(q)
            price[q > 0] = data['lower']
            check(lower_bound(q, H, price) == endpoints[0], 'core lower price')
        else:
            check(upper_bound(q, H, data['upper'][j-1]) == endpoints[1],
                  'schedule upper price')
    complete = robust(n, runs)
    check(pair_ends(runs, complete, False) == runs, 'fixed spell multiset')
    check(all(a <= b for plan in plans for a, b in zip(plan, complete)),
          'uniform schedule contains both choices')
    with (out / 'schedules.csv').open('w', encoding='utf8', newline='') as h:
        writer = csv.writer(h, lineterminator='\n')
        writer.writerow(['start', 'core_end', 'first_end', 'second_end', 'uniform_end'])
        for t in range(n-1):
            writer.writerow([dates[t]] + [dates[d[t]] for d in (*families, complete)])
    with (out / 'deviations.csv').open('w', encoding='utf8', newline='') as h:
        writer = csv.writer(h, lineterminator='\n')
        writer.writerow(['start', 'end', 'endpoint', 'signed_change'])
        writer.writerows(proofs)
        writer.writerow(['|'.join(dates[a] for a, b in options),
                         '|'.join(dates[b] for a, b in options), 'upper', delta])
    print('Checked schedules', [int(size(r)) for r in (*families, complete)],
          'adjacent minima', int(pairs.min()), int(spare.min()),
          'deviations', len(proofs)+1, 'choice gain', delta, flush=True)

