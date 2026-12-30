"""Exact checks for the survival disclosures. Dates are indexed from zero.
The verifier needs NumPy. It never invokes an optimizer. See REPLICATION.md.
"""
from collections import deque
from pathlib import Path
import csv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def check(ok, item):
    if not ok:
        raise ValueError(item)


def offset(x):
    diff = x[1:] - x[:-1]
    up = np.maximum(0, diff).sum(axis=1)
    down = np.maximum(0, -diff).sum(axis=1)
    return int(np.minimum(up, down).sum())


def baseline(q):
    return int(q[0].sum() + np.maximum(0, np.diff(q.sum(axis=1))).sum())


def duration_indices(active):
    """First date of the spell containing each active cell."""
    dates = np.arange(len(active), dtype=np.int32)
    return np.maximum.accumulate(np.where(active, 0, dates[:, None] + 1), axis=0)


def spells(active):
    left = duration_indices(active)
    ends = active & ~np.vstack((active[1:], np.zeros_like(active[:1])))
    dates, names = np.nonzero(ends)
    return sorted((int(left[t, i]), int(t)) for t, i in zip(dates, names))


def survival(active, length):
    """All counts up to length. A single missing operation breaks continuity."""
    current = active.copy()
    out = []
    for _ in range(length):
        out.append(current.sum(1))
        current = current[:-1] & current[1:]
    return out


def extreme(E, L, upper, extra=frozenset()):
    """Construct a canonical system of spells from the released statistics."""
    check(L >= 2, 'use rank matching for a horizon of one')
    short, starts, ends = [], [], []
    for a, b in E:
        if b - a + 1 < L - 1 + int(a - 1 in extra):
            short.append((a, b))
        else:
            starts.append(a)
            ends.append(b)
    starts.sort(reverse=True)
    available = [deque(), deque()]
    for b in sorted(ends):
        while starts and b - starts[-1] + 1 >= L - 1 + int(starts[-1] - 1 in extra):
            a = starts.pop()
            available[a % 2].append(a)
        same, other = available[b % 2], available[1 - b % 2]
        if upper:
            a = same.pop() if same else other.popleft()
        elif not other or (same and same[-1] > other[-1]):
            a = same.pop()
        else:
            a = other.pop()
        short.append((a, b))
    check(not starts and not any(available), 'unmatched spells')
    return sorted(short)


def lanes(E, shape):
    """Temporary anonymous columns with a zero between consecutive spells."""
    busy = [-1] * shape[1]
    out = np.zeros(shape, dtype=bool)
    for a, b in sorted(E):
        i = next(j for j, end in enumerate(busy) if end < a)
        out[a:b+1, i] = True
        busy[i] = b + 1
    check(spells(out) == sorted(E), 'spell reconstruction')
    return out


def price_ranges(A):
    """Inclusive zero-based rank intervals after sorting contained pairs."""
    T, m = A.shape
    left = duration_indices(A)
    right = T - 1 - duration_indices(A[::-1])[::-1]
    lo = np.zeros_like(left)
    hi = np.zeros_like(right)
    for t in range(T):
        live = np.flatnonzero(A[t])
        ix = live[np.lexsort((live, -right[t, live], left[t, live]))]
        end = right[t, ix]
        outer = np.triu(end[:, None] >= end[None, :], k=1)
        lo[t, ix] = outer.sum(axis=0)
        hi[t, ix] = len(ix) - 1 - outer.sum(axis=1)
    return lo, hi


def lower_bound(q, A, price):
    """Lagrangian price bound, by a shortest path for each active spell."""
    check(price.shape == q.shape, 'price shape')
    check(np.all(price[q == 0] == 0), 'positive ranks only')
    check(np.all(price[:, 1:][q[:, 1:] == q[:, :-1]] ==
                 price[:, :-1][q[:, 1:] == q[:, :-1]]), 'tie prices')
    lo, hi = price_ranges(A)
    value = int(price.sum()) - baseline(q)
    current = {}
    for t in range(len(q)):
        old, current = current, {}
        for i in np.flatnonzero(A[t]):
            r = slice(lo[t, i], hi[t, i] + 1)
            v = q[t, r]
            if i in old:
                u, D = old[i]
                step = D[:, None] + np.maximum(v[None, :] - u[:, None], 0)
                cost = step.min(axis=0)
            else:
                cost = v
            current[i] = v, cost - price[t, r]
        for i in old.keys() - current.keys():
            value += int(old[i][1].min())
    return value + sum(int(D.min()) for _, D in current.values())


def upper_bound(q, A, prices):
    """Upper bound from two prices per date and two sign states per spell."""
    T = len(q)
    check(prices.shape == (2, T), 'upper prices')
    a, b = prices
    slack = np.maximum(0, q - a[:, None]) + np.maximum(0, b[:, None] - q)
    value = int(slack[q > 0].sum()) - baseline(q)
    for start, end in spells(A):
        # The first edge enters with sign one. At a single-date spell it
        # immediately exits with sign zero. Entries are Python integers.
        f0, f1 = int(a[start]), 0
        for t in range(start + 1, end + 1):
            f0, f1 = max(f0, f1 + int(a[t])), max(f1, f0 - int(b[t]))
        value += f0
    return value


def pair(q, A):
    """For each edge retain the c largest possible minima or the c smallest."""
    lo = hi = 0
    for t in range(1, len(q)):
        c = int((A[t - 1] & A[t]).sum())
        u, v = q[t - 1], q[t]
        base = int(min(u.sum(), v.sum()))
        lo += base - int(np.minimum(u[:c], v[:c]).sum())
        hi += base - int(np.sort(np.r_[u[u > 0], v[v > 0]])[:c].sum())
    return lo, hi

def bounded(f):
    y = np.asarray(f)
    check(y.dtype.kind in 'iu' and y.size and int(y.max()) <= 1_000_000
          and int(y.min()) >= -1_000_000, 'integer certificate range')
    return y.astype(np.int64)


def decode(ranks, A, q):
    """Each row lists a permutation of today's ranks on anonymous lanes."""
    ranks = bounded(ranks)
    check(ranks.ndim == 1 and len(ranks) == int(A.sum()), 'rank length')
    row, col = np.nonzero(A)
    check(int(ranks.min()) >= 0 and int(ranks.max()) < q.shape[1], 'rank range')
    mask = np.zeros_like(A)
    mask[row, ranks] = True
    check(np.array_equal(mask, q > 0), 'rank permutation')
    y = np.zeros_like(q)
    y[row, col] = q[row, ranks]
    check(np.array_equal(y > 0, A) and np.array_equal(-np.sort(-y), q),
          'invalid assignment')
    return offset(y)


def disclosure_case(x, path, full=True):
    """Return sharp bounds. Verification is entirely in integer arithmetic."""
    T, m = x.shape
    check(20 <= T <= 1000 and m <= 200 and x.dtype == np.int64
          and x.min() >= 0 and x.max() <= 160000, 'replication panel')
    q = -np.sort(-x)
    A = x > 0
    E = spells(A)
    target = survival(A, 20)
    def system(L, upper):
        H = lanes(extreme(E, L, upper), A.shape)
        check(all(np.array_equal(a, b) for a, b in zip(target, survival(H, L))),
              ('continuity mismatch', L, upper))
        return H
    alternate = q.copy()
    alternate[1::2] = alternate[1::2, ::-1].copy()
    low = {1: offset(q)}
    high = {1: offset(alternate)}
    low[2], high[2] = pair(q, A)
    with np.load(path, allow_pickle=False) as witness:
        for L in (range(3, 21) if full else (19, 20)):
            H = system(L, False)
            price = np.zeros_like(q)
            price[q > 0] = bounded(witness['price' + str(L)])
            low[L] = lower_bound(q, H, price)
            if L < 20:
                proposal = decode(witness['min' + str(L)], H, q)
                check(low[L] == proposal, ('lower endpoint', L, low[L], proposal))
        for L in (range(3, 17) if full else (15, 16)):
            if L == 11 and full:
                continue
            H = system(L, True)
            high[L] = upper_bound(q, H, bounded(witness['prices' + str(L)]))
            if L < 16:
                proposal = decode(witness['max' + str(L)], H, q)
                check(high[L] == proposal, ('upper endpoint', L, high[L], proposal))
        if full:
            check(high[10] == high[12], 'sandwich at eleven')
            high[11] = high[10]
        # The final two assignments use the actual spell multiset. Map
        # each spell back to a reported name with the same two endpoints.
        H = lanes(E, A.shape)
        low[T] = decode(witness['min_all'], H, q)
        high[T] = decode(witness['max_all'], H, q)
    check(low[19] < low[20] == low[T] <= offset(x) <= high[T]
          == high[16] < high[15], 'saturation or threshold mismatch')
    check([low[j] for j in sorted(low)] == sorted(low.values())
          and [high[j] for j in sorted(high)] == sorted(high.values(), reverse=True),
          'nesting')
    return low, high


def save_tables(out, primary, merged, dropped):
    with (out/'window_checks.csv').open('w', encoding='utf8', newline='') as fp:
        writer = csv.writer(fp, lineterminator='\n')
        writer.writerow('panel operations labels spells actual min19 min20 min_full max15 max16 max_full'.split())
        for key, x in [('main', primary), ('merged', merged), ('omitted', dropped)]:
            lo, hi = disclosure_case(x, ROOT/'certificates'/(key+'.npz'), key == 'main')
            T = len(x)
            writer.writerow([key, T, x.shape[1], len(spells(x > 0)), offset(x),
                             lo[19], lo[20], lo[T], hi[15], hi[16], hi[T]])
            print(key, 'verified named endpoints', lo[T], hi[T], flush=True)
            if key == 'main':
                with (out/'windows.csv').open('w', encoding='utf8', newline='') as h:
                    table = csv.writer(h, lineterminator='\n')
                    table.writerow(['horizon', 'minimum', 'maximum'])
                    for j in range(1, 21):
                        table.writerow([j, lo[j], hi[min(16, j)]])
                    table.writerow([T, lo[T], hi[T]])


def one_count(x, dates, out):
    """Certify both directions of the two particular calendar experiments."""
    T, m = x.shape
    q = -np.sort(-x)
    A = x > 0
    spells_observed = spells(A)
    target = survival(A, 20)
    root = ROOT / 'certificates'
    with np.load(root/'calendar.npz', allow_pickle=False) as w, np.load(
            root/'main.npz', allow_pickle=False) as complete, (out/'critical.csv').open(
            'w', encoding='utf8', newline='') as fp:
        wr = csv.writer(fp, lineterminator='\n')
        wr.writerow('endpoint horizon first last through_count alternative only_this all_but_this'.split())
        for L, s, upper in [(19, 42, False), (15, 684, True)]:
            kind = 'upper' if upper else 'lower'
            new = set(range(T - L))
            only = lanes(extreme(spells_observed, L, upper, {s}), x.shape)
            without = lanes(extreme(spells_observed, L, upper, new - {s}), x.shape)
            for mask in (only, without):
                b = survival(mask, L + 1)
                check(all(np.array_equal(v, r) for v, r in zip(target[:L], b[:L])),
                      (kind, 'short windows'))
                if mask is only:
                    check(b[L][s] == target[L][s], (kind, 'included window'))
                else:
                    check(np.array_equal(np.flatnonzero(b[L] != target[L]), [s]),
                          (kind, 'missing window'))
                    alt = int(b[L][s])
            if upper:
                p = bounded(complete['prices16'])
                bound = upper_bound(q, only, p)
                expected = decode(complete['max_all'], lanes(spells_observed, x.shape), q)
                base = upper_bound(q, system_for(A, L, upper), bounded(complete['prices15']))
            else:
                p = np.zeros_like(q)
                p[q > 0] = bounded(w['price42'])
                bound = lower_bound(q, only, p)
                expected = decode(complete['min_all'], lanes(spells_observed, x.shape), q)
                p[q > 0] = bounded(complete['price19'])
                base = lower_bound(q, system_for(A, L, upper), p)
            outside = decode(w[kind], without, q)
            check(bound == expected and outside == base and outside != expected, kind)
            wr.writerow([kind, L+1, dates[s], dates[s+L], target[L][s], alt, bound, outside])
            print(kind, dates[s], dates[s+L], bound, outside, flush=True)


def system_for(A, L, upper):
    return lanes(extreme(spells(A), L, upper), A.shape)

