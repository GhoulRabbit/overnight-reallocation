"""Check the monthly count-only experiment with binary support witnesses."""
from pathlib import Path
import csv
import numpy as np

from network import solve
from source import U, check
from windows import offset


def count_floor(x):
    n = (x > 0).sum(axis=1)
    q = x.sum(axis=1)
    r = q - n
    d = np.diff(r)
    drops = np.maximum(-d, 0)
    gains = np.maximum(d, 0)
    changes = int(np.maximum(np.diff(n), 0).sum())
    base = int(changes + gains.sum() - np.maximum(np.diff(q), 0).sum())
    openings = int(np.count_nonzero((x[0] == 0) & (x[-1] > 0)))
    activity = max(0, openings - changes)
    first, last = np.maximum(x[[0, -1]] - 1, 0)
    a, b = np.sort(first)[::-1], np.sort(last)[::-1]
    left = [max(0, int(a[k:].sum() - drops[:t].sum())) for t, k in enumerate(n)]
    right = [max(0, int(b[k:].sum() - gains[t:].sum())) for t, k in enumerate(n)]
    excess = max(int(np.maximum(last-first, 0).sum() - gains.sum()),
                 max(left[t] + right[j] for t in range(len(x)) for j in range(t, len(x))))
    return base, activity, excess


def check_counts(out, dates, data, ts, group_codes):
    path = Path(__file__).resolve().parents[1] / 'certificates/counts.npz'
    with np.load(path, allow_pickle=False) as proposals, (out / 'counts.csv').open(
            'w', encoding='utf8', newline='') as fp:
        writer = csv.writer(fp, lineterminator='\n')
        writer.writerow('panel left right split activity excess sharp_min'.split())
        for key, X in zip(group_codes, data):
            bits = proposals[key]
            check(bits.shape == X.shape and bits.dtype == bool, 'support format')
            check(not bits[ts].any(), 'no endpoint data in support proposal')
            bits[ts] = X[ts] > 0
            check(np.array_equal(bits.sum(1), (X > 0).sum(1)), 'daily counts')
            total = 0
            for a, b in zip(ts, ts[1:]):
                x = X[a:b+1]
                active = bits[a:b+1]
                # The network solver reads intermediate supports and totals.
                # A placeholder with those margins is enough for its input.
                example = active.astype('int64')
                for t, row in enumerate(example):
                    ids = np.flatnonzero(row)
                    if len(ids):
                        amount, rem = divmod(int(x[t].sum()), len(ids))
                        row[ids] = amount
                        row[ids[:rem]] += 1
                example[[0, -1]] = x[[0, -1]]
                fit, cert = solve(example)
                check(np.array_equal(fit[[0, -1]], x[[0, -1]])
                      and np.array_equal(fit.sum(1), x.sum(1))
                      and np.array_equal(fit > 0, active)
                      and int(fit.min()) >= 0 and int(fit.max()) <= U, 'count witness')
                terms = count_floor(x)
                val = sum(terms)
                check(val == offset(fit) == cert[-1], ('count bound', key, a, b))
                total += val
                writer.writerow([key, dates[a], dates[b], *terms, val])
            print(key, 'verified count-only minimum', total, flush=True)

