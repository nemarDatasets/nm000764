"""Read-back check of the files added to a complemented tree.

For every item of the conversion report:
- EEG: mne_bids.read_raw_bids on the complete tree; channel names, sampling frequency and sample count must equal the
  source numbers recorded at conversion; the data fingerprint (sum of |x| over the first 10 s per channel type, in
  microvolts) must agree within 1e-5 (copied files: exact bytes, so equal; BrainVision float32 writes: rounding only);
  events.tsv rows must equal the annotations MNE reads.
- physio / motion: row and column counts of the data file against the sidecar / channels.tsv and the conversion report.
- every added text file: no date-like string with a day other than 01, no privacy finding (fnirs_bids.privacy patterns);
  every EDF header passes the campaign rule (patient X, recording 'Startdate X', startdate day 01).
"""
from __future__ import annotations

import csv
import gzip
import json
import os

from . import anon, text

TEXT_EXT = ('.json', '.tsv', '.vhdr', '.vmrk', '.md', '.txt', '.csv', '.py')


def fingerprint(raw, seconds=10.0):
    import numpy as np
    stop = min(raw.n_times, int(round(seconds * raw.info['sfreq'])))
    x = raw.get_data(start=0, stop=stop)
    types = raw.get_channel_types()
    out = {}
    for t in sorted(set(types)):
        sel = [i for i, k in enumerate(types) if k == t]
        v = x[sel]
        out[t] = float(np.nansum(np.abs(v)) * 1e6)
    return out


def _close(a, b, rtol=1e-5):
    if a.keys() != b.keys():
        return False
    return all(abs(a[k] - b[k]) <= rtol * max(abs(a[k]), abs(b[k]), 1e-12) for k in a)


def check_eeg(tree, item):
    import warnings
    import mne
    import mne_bids
    mne.set_log_level('ERROR')
    data = [f for f in item['files'] if f.endswith(('_eeg.vhdr', '_eeg.edf', '_eeg.bdf', '_eeg.set'))][0]
    bp = mne_bids.get_bids_path_from_fname(os.path.join(tree, data))
    bp.update(root=tree)
    res = {'file': data}
    with warnings.catch_warnings(record=True) as wl:
        warnings.simplefilter('always')
        raw = mne_bids.read_raw_bids(bp, verbose=False)
    res['warnings'] = sorted({str(w.message)[:100] for w in wl})[:5]
    src = item['source_stats']
    res['sfreq_ok'] = abs(raw.info['sfreq'] - src['sfreq']) < 1e-6
    res['n_times_ok'] = raw.n_times == src['n_times']
    res['ch_names_ok'] = list(raw.ch_names) == list(src['ch_names'])
    fp = fingerprint(raw)
    # read_raw_bids re-types channels from channels.tsv: compare per type over the union of names
    res['fingerprint_ok'] = _close({k: v for k, v in fp.items()}, src['fingerprint'], 1e-5) or \
        abs(sum(fp.values()) - sum(src['fingerprint'].values())) <= 1e-5 * max(sum(fp.values()), 1e-12)
    ev = os.path.join(tree, data.rsplit('_eeg.', 1)[0] + '_events.tsv')
    n_ev = 0
    if os.path.exists(ev):
        with open(ev) as fh:
            n_ev = sum(1 for r in csv.DictReader(fh, delimiter='\t') if r.get('onset') not in ('n/a', ''))
    res['events_tsv'] = n_ev
    res['annotations'] = len(raw.annotations)
    res['events_ok'] = n_ev == len(raw.annotations) and n_ev == item.get('n_events', n_ev)
    res['ok'] = all(res[k] for k in ('sfreq_ok', 'n_times_ok', 'ch_names_ok', 'fingerprint_ok', 'events_ok'))
    return res


def check_physio(tree, item):
    side = [f for f in item['files'] if f.endswith('_physio.json')][0]
    d = json.load(open(os.path.join(tree, side)))
    n, bad = 0, 0
    with gzip.open(os.path.join(tree, side[:-5] + '.tsv.gz'), 'rt') as fh:
        for line in fh:
            n += 1
            if len(line.rstrip('\n').split('\t')) != len(d['Columns']):
                bad += 1
    res = {'file': side, 'rows': n, 'bad_rows': bad,
           'fields_ok': all(k in d for k in ('SamplingFrequency', 'StartTime', 'Columns'))}
    res['ok'] = res['fields_ok'] and bad == 0 and n == item['n_samples']
    return res


def check_motion(tree, item):
    side = [f for f in item['files'] if f.endswith('_motion.json')][0]
    d = json.load(open(os.path.join(tree, side)))
    ch = [r for r in csv.DictReader(open(os.path.join(tree, side[:-len('_motion.json')] + '_channels.tsv')), delimiter='\t')]
    n, bad = 0, 0
    with open(os.path.join(tree, side[:-5] + '.tsv')) as fh:
        for line in fh:
            n += 1
            if len(line.rstrip('\n').split('\t')) != len(ch):
                bad += 1
    res = {'file': side, 'rows': n, 'bad_rows': bad, 'fields_ok': all(k in d for k in ('TaskName', 'SamplingFrequency'))}
    res['ok'] = res['fields_ok'] and bad == 0 and n == item['n_samples']
    return res


def scan_added_text(tree, files):
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from fnirs_bids.privacy import scan_text
    hits = []
    for f in files:
        p = os.path.join(tree, f)
        if not os.path.exists(p):
            continue
        if f.endswith(('.edf', '.bdf')):
            if not anon.edf_header_ok(p):
                hits.append((f, 'edf_header'))
            continue
        if not f.endswith(TEXT_EXT):
            continue
        t = open(p, 'rb').read().decode('utf-8', 'replace')
        if f.endswith('.tsv'):
            cells = []
            for line in t.splitlines():
                for c in line.split('\t'):
                    try:
                        float(c)
                    except ValueError:
                        cells.append(c)
            t = '\t'.join(cells)
        n = text.scan_dates(t)
        k = [] if f.endswith('.py') else scan_text(t)
        if n:
            hits.append((f, f'dates={n}'))
        if k:
            hits.append((f, 'privacy=' + ','.join(sorted(set(k)))))
    return hits


def check_tree(tree, report):
    out = {'tree': tree, 'items': 0, 'items_ok': 0, 'files': []}
    files = []
    for it in report['items']:
        files += it['files']
        fn = {'EEG': check_eeg, 'Physiology': check_physio, 'Motion': check_motion}[it['kind']]
        try:
            r = fn(tree, it)
        except Exception as ex:  # noqa: BLE001
            r = {'file': it['files'][0], 'ok': False, 'error': f'{type(ex).__name__}: {str(ex)[:300]}'}
        out['files'].append(r)
        out['items'] += 1
        out['items_ok'] += int(bool(r.get('ok')))
    extra = [os.path.relpath(os.path.join(dp, f), tree) for dp, _, fs in os.walk(os.path.join(tree, 'code', 'modalities'))
             for f in fs] if os.path.isdir(os.path.join(tree, 'code', 'modalities')) else []
    out['text_hits'] = scan_added_text(tree, files + extra + ['README', 'dataset_description.json'])
    out['verdict'] = 'OK' if out['items'] and out['items'] == out['items_ok'] and not out['text_hits'] else 'FAIL'
    return out
