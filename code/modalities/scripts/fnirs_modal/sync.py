"""Shared-trigger check between the events of an added modality and the deposit's fNIRS events of the same run.

align(a, b) finds the constant offset d that maps the most onsets of a (added modality, seconds from its start) onto
onsets of b (fNIRS events.tsv onsets) within a tolerance, then fits b = a*scale + offset on the matched pairs (clock drift).
verdict(): 'shared' when at least 90 % of the smaller event list is matched (and >= 3 events), 'partial' for >= 50 %,
otherwise 'none'. Nothing here changes any data; the result documents the sync in the README and the report.
"""
from __future__ import annotations

import csv


def read_onsets(events_tsv: str, trial_types=None):
    out = []
    with open(events_tsv, encoding='utf-8') as fh:
        for r in csv.DictReader(fh, delimiter='\t'):
            if r.get('onset') in (None, '', 'n/a'):
                continue
            if trial_types is not None and r.get('trial_type') not in trial_types:
                continue
            out.append(float(r['onset']))
    return sorted(out)


def _count(a, b, d, tol):
    import numpy as np
    if not len(b):
        return 0, []
    x = a + d
    j = np.clip(np.searchsorted(b, x), 1, len(b) - 1) if len(b) > 1 else np.zeros(len(x), int)
    if len(b) > 1:
        left, right = b[j - 1], b[j]
        near = np.where(np.abs(x - left) <= np.abs(x - right), j - 1, j)
    else:
        near = j
    ok = np.abs(x - b[near]) <= tol
    used, pairs = set(), []
    for i in np.flatnonzero(ok):
        k = int(near[i])
        if k in used:
            continue
        used.add(k)
        pairs.append((float(a[i]), float(b[k])))
    return len(pairs), pairs


def align(a, b, tol=0.1, max_diffs=4_000_000):
    import numpy as np
    a = np.asarray(sorted(a), float)
    b = np.asarray(sorted(b), float)
    res = {'n_a': int(len(a)), 'n_b': int(len(b)), 'tol_s': tol}
    if len(a) < 1 or len(b) < 1:
        res.update(matched=0, verdict='none')
        return res
    aa = a if len(a) * len(b) <= max_diffs else a[np.linspace(0, len(a) - 1, max(1, max_diffs // len(b))).astype(int)]
    diffs = (b[None, :] - aa[:, None]).ravel()
    bins = np.round(diffs / tol).astype(np.int64)
    vals, counts = np.unique(bins, return_counts=True)
    best = (-1, 0.0, [])
    for v in vals[np.argsort(counts)[-8:]]:
        d0 = float(v) * tol
        n, pairs = _count(a, b, d0, tol)
        if pairs:   # refine with the median residual
            d1 = d0 + float(np.median([q - (p + d0) for p, q in pairs]))
            n1, pairs1 = _count(a, b, d1, tol)
            if n1 >= n:
                n, pairs, d0 = n1, pairs1, d1
        if n > best[0]:
            best = (n, d0, pairs)
    n, d, pairs = best
    res.update(matched=int(n), offset_s=round(d, 4))
    if n >= 3:
        p = np.array(pairs)
        A = np.vstack([p[:, 0], np.ones(len(p))]).T
        (scale, off), *_ = np.linalg.lstsq(A, p[:, 1], rcond=None)
        resid = p[:, 1] - (p[:, 0] * scale + off)
        res.update(drift_ppm=round((scale - 1) * 1e6, 1), fit_offset_s=round(float(off), 4),
                   resid_ms_median=round(float(np.median(np.abs(resid))) * 1000, 2),
                   resid_ms_max=round(float(np.max(np.abs(resid))) * 1000, 2))
    res['verdict'] = verdict(n, len(a), len(b))
    return res


def verdict(n, na, nb):
    m = min(na, nb)
    if m == 0 or n < 3:
        return 'none'
    if n >= 0.9 * m:
        return 'shared'
    if n >= 0.5 * m:
        return 'partial'
    return 'none'
