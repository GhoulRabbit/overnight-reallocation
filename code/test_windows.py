"""Exhaustive small-support tests using explicit assignments of amounts."""
from functools import lru_cache
from itertools import product, permutations
from windows import check, extreme


@lru_cache(None)
def rows(mask, values, m):
    active = [i for i in range(m) if mask >> i & 1]
    items = []
    for vs in set(permutations(values)):
        row = [0]*m
        for i, v in zip(active, vs):
            row[i] = v
        items.append(tuple(row))
    return items


@lru_cache(None)
def costs(last, this):
    return [[min(sum(max(y-x, 0) for x, y in zip(r, s)),
                 sum(max(x-y, 0) for x, y in zip(r, s)))
             for r in last] for s in this]


def direct(a, m, values):
    old = tuple(rows(a[0], values[0], m))
    lo = [0]*len(old)
    hi = lo
    for mask, amounts in zip(a[1:], values[1:]):
        new = tuple(rows(mask, amounts, m))
        c = costs(old, new)
        lo = [min(v+w for v, w in zip(lo, r)) for r in c]
        hi = [max(v+w for v, w in zip(hi, r)) for r in c]
        old = new
    return min(lo), max(hi)


def signature(a, m):
    intervals = []
    for i in range(m):
        s = None
        for t, group in enumerate((*a, 0)):
            if group >> i & 1:
                if s is None:
                    s = t
            elif s is not None:
                intervals.append((s, t-1))
                s = None
    return tuple(sorted(intervals))


def audit_calendars(bounds, T):
    """Check every closed schedule containing the pairs on these dates."""
    from schedule import pair_ends, robust
    all_right = [r for r in product(*(range(min(i+1, T-1), T) for i in range(T)))
                 if tuple(sorted(r)) == r]
    families = {r: {} for r in all_right}
    for runs, (lo, hi) in bounds.items():
        c = [[sum(a <= s and t <= b for a, b in runs) for t in range(s, T)]
             for s in range(T)]
        wanted = robust(T, runs)
        for r in all_right:
            code = tuple(v for s in range(T) for v in c[s][:r[s]-s+1])
            g = families[r].setdefault(code, [lo, hi, runs, 0, True])
            g[0] = min(lo, g[0])
            g[1] = max(hi, g[1])
            g[3] += 1
            criterion = all(a <= b for a, b in zip(wanted, r))
            if g[3] > 1:
                check(not g[4] and not criterion, 'multiple matchings')
            g[4] = criterion
    cases = 0
    for right, cases_by_code in families.items():
        for lo, hi, runs, count, criterion in cases_by_code.values():
            first = tuple(pair_ends(runs, right, False))
            last = tuple(pair_ends(runs, right, True))
            check(bounds[first][0] == lo and bounds[last][1] == hi, 'closed schedule')
            check(criterion == (count == 1), 'order of the robust frontier')
            cases += 1
    return len(all_right), cases


def audit_windows():
    m, T = 3, 5
    bounds = {}
    groups = {}
    partial = {}
    count = 0
    for a in product(range(1, 2**m), repeat=T):
        n = [j.bit_count() for j in a]
        values = [tuple(1+((5*t + 3*k + t*k) % 9) for k in range(z))
                  for t, z in enumerate(n)]
        E = signature(a, m)
        lo, hi = direct(a, m, values)
        check(bounds.setdefault(E, (lo, hi)) == (lo, hi), 'spell invariance')
        counts = list(n)
        for L in range(2, T+1):
            for t in range(T-L+1):
                common = a[t]
                for r in a[t+1:t+L]:
                    common &= r
                counts.append(common.bit_count())
            g = groups.setdefault((L, tuple(counts)), [lo, hi, E])
            g[0] = min(lo, g[0])
            g[1] = max(hi, g[1])
        for L in (2, 3, 4):
            cut = sum(T-j+1 for j in range(1, L+1))
            extra = counts[cut:cut+T-L]
            for i, c in enumerate(extra):
                h = partial.setdefault((L, tuple(counts[:cut]), i, c), [lo, hi, E])
                h[0] = min(lo, h[0])
                h[1] = max(hi, h[1])
        count += 1
    for (L, d), (lo, hi, E) in groups.items():
        left = tuple(extreme(E, L, False))
        right = tuple(extreme(E, L, True))
        check(bounds[left][0] == lo and bounds[right][1] == hi, ('extreme', L, E))
        if L == 2:
            n = d[:T]
            v = [sorted((1+((5*t+3*k+t*k) % 9) for k in range(z)), reverse=True)
                 for t, z in enumerate(n)]
            p = q = 0
            for a, b, c in zip(v, v[1:], d[T:]):
                base = min(sum(a), sum(b))
                p += base - sum(min(x, y) for x, y in zip(a[:c], b[:c]))
                q += base - sum(sorted(a+b)[:c])
            check(p == lo and q == hi, 'pair formula')
    for (L, d, i, c), (lo, hi, E) in partial.items():
        left = tuple(extreme(E, L, False, {i}))
        right = tuple(extreme(E, L, True, {i}))
        check(bounds[left][0] == lo and bounds[right][1] == hi, ('selected', L, i))
    tiny = [(3,), (3, 2, 2), (3, 3, 1), (3, 2)]
    check(direct([1, 7, 7, 6], 3, tiny)[0] == 2, 'threshold incompatibility')
    families, cases = audit_calendars(bounds, T)
    return dict(histories=count, spells=len(bounds), releases=len(groups),
                selected=len(partial), calendars=families, comparisons=cases)


if __name__ == '__main__':
    print(audit_windows())

