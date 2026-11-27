"""Helpers shared by the dataset modules: one EEG item = write + source numbers + units + copy check + sync."""
from __future__ import annotations

import csv
import hashlib
import json
import os

from .. import sync, writers
from ..verify import fingerprint


VOLT_TYPES = ('eeg', 'eog', 'ecg', 'emg', 'bio')   # channel types held in volts by MNE; others (misc, stim) have no MNE unit


def units_check(raw, seconds=60.0):
    """Per channel type over the first `seconds`, in microvolts (MNE holds volts): median |x|, 5-95 % of x, and two
    offset-free numbers (median |x - channel median| and median |first difference|), which separate DC offsets of
    DC-coupled amplifiers from the EEG fluctuation itself."""
    import numpy as np
    stop = min(raw.n_times, int(round(seconds * raw.info['sfreq'])))
    types = raw.get_channel_types()
    volt = [t for t in sorted(set(types)) if t in VOLT_TYPES]
    x = raw.get_data(picks=[i for i, k in enumerate(types) if k in VOLT_TYPES], start=0, stop=stop) if volt else None
    types = [k for k in types if k in VOLT_TYPES]
    out = {}
    for t in volt:
        v = x[[i for i, k in enumerate(types) if k == t]]
        fin = v[np.isfinite(v)]
        if not fin.size:
            continue
        dev = np.abs(v - np.nanmedian(v, axis=1, keepdims=True))
        dif = np.abs(np.diff(v, axis=1))
        out[t] = {'median_abs_uV': round(float(np.median(np.abs(fin))) * 1e6, 3),
                  'p5_uV': round(float(np.percentile(fin, 5)) * 1e6, 3),
                  'p95_uV': round(float(np.percentile(fin, 95)) * 1e6, 3),
                  'median_abs_dev_uV': round(float(np.nanmedian(dev)) * 1e6, 3),
                  'median_abs_diff_uV': round(float(np.nanmedian(dif)) * 1e6, 3)}
    return out


def line_noise(raw, seconds=120.0):
    """Mains frequency from the data: power in 49.5-50.5 Hz vs 59.5-60.5 Hz relative to the neighbouring 2-Hz bands, on
    the EEG channels of the first `seconds`. Returns (50|60|None, numbers). None when neither stands out 3x."""
    import numpy as np
    sf = raw.info['sfreq']
    if sf < 130:
        return None, {'reason': 'sampling rate below 130 Hz'}
    picks = [i for i, t in enumerate(raw.get_channel_types()) if t == 'eeg'] or list(range(len(raw.ch_names)))
    stop = min(raw.n_times, int(seconds * sf))
    x = raw.get_data(picks=picks, start=0, stop=stop)
    x = np.nan_to_num(x - x.mean(axis=1, keepdims=True))
    n = x.shape[1]
    if n < sf * 4:
        return None, {'reason': 'too short'}
    seg = int(sf * 4)
    k = n // seg
    p = np.zeros(seg // 2 + 1)
    for i in range(k):
        p += (np.abs(np.fft.rfft(x[:, i * seg:(i + 1) * seg] * np.hanning(seg), axis=1)) ** 2).sum(axis=0)
    f = np.fft.rfftfreq(seg, 1 / sf)

    def ratio(f0):
        pk = p[(f >= f0 - 0.5) & (f <= f0 + 0.5)].mean()
        nb = p[((f >= f0 - 3) & (f < f0 - 1)) | ((f > f0 + 1) & (f <= f0 + 3))].mean()
        return float(pk / nb) if nb > 0 else float('nan')
    r50, r60 = ratio(50.0), ratio(60.0)
    num = {'ratio_50': round(r50, 2), 'ratio_60': round(r60, 2)}
    if r50 >= 3 and r50 >= 3 * r60:
        return 50, num
    if r60 >= 3 and r60 >= 3 * r50:
        return 60, num
    return None, num


def decide_line(results):
    """results: [(50|60|None, numbers)]. 50 (or 60) when it is detected at least twice and the other value never."""
    v = [r for r, _ in results]
    for a, b in ((50, 60), (60, 50)):
        if v.count(a) >= 2 and v.count(b) == 0:
            return a
    return None


def sha256(path, skip=0):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        fh.seek(skip)
        while True:
            b = fh.read(16 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def edf_header_bytes(path):
    return int(open(path, 'rb').read(256)[184:192].decode('ascii').strip())


BIDS_SIDE = ('_eeg.json', '_channels.tsv', '_events.tsv', '_events.json')


def copy_bids_eeg(ctx, src_dir, src_stem, sub, ses, task, run=None, coord_files=()):
    """Copy one recording of a BIDS source (data file + its sidecars) into ctx.tree under the deposit's labels.
    EDF/BDF headers and BrainVision markers are anonymised by the deposit's date policy; date strings in the copied
    JSON/TSV text are not touched here (the campaign scans check them). coord_files: (src name, dst name) pairs
    (electrodes.tsv / coordsystem.json). Returns (relative paths, header edits, path of the source data file)."""
    import shutil
    from .. import anon
    from ..writers import entities, subdir
    dst_dir = subdir(ctx.tree, sub, ses, 'eeg')
    stem = entities(sub, task, ses, run)
    files, edits, data_src = [], [], None
    for ext in ('_eeg.edf', '_eeg.bdf', '_eeg.vhdr', '_eeg.set'):
        if os.path.exists(os.path.join(src_dir, src_stem + ext)):
            data_src = os.path.join(src_dir, src_stem + ext)
            break
    if data_src is None:
        raise FileNotFoundError(f'no EEG data file for {src_stem} in {src_dir}')
    pairs = [(src_stem + s, stem + s) for s in BIDS_SIDE + (data_src[len(os.path.join(src_dir, src_stem)):],)]
    if data_src.endswith('.vhdr'):
        raise NotImplementedError('BrainVision BIDS copies go through writers.write_eeg (file names inside)')
    if data_src.endswith('.set') and os.path.exists(data_src[:-4] + '.fdt'):
        pairs.append((src_stem + '_eeg.fdt', stem + '_eeg.fdt'))
    for a, b in list(pairs) + list(coord_files):
        p = os.path.join(src_dir, a)
        if not os.path.exists(p):
            continue
        q = os.path.join(dst_dir, b)
        shutil.copyfile(p, q)
        if q.endswith(('.edf', '.bdf')):
            edits.append(anon.anonymise_edf(q, ctx.policy))
        elif q.endswith(('.tsv', '.json')):
            raw = open(q, 'rb').read()
            if raw.startswith(b'\xef\xbb\xbf'):   # UTF-8 byte-order mark: BIDS text files are plain UTF-8
                open(q, 'wb').write(raw[3:])
                edits.append({'file': os.path.basename(q), 'utf8_bom_removed': True})
        files.append(os.path.relpath(q, ctx.tree))
    return files, edits, data_src


def eeg_item(ctx, raw, sub, task, ses=None, run=None, source=None, sidecar=None, fmt='auto', sync_filter=None,
             nirs_trial_types=None, tol=0.1, events=None, event_id=None, copy_of=None, channels_extra=None,
             prewritten=None, nirs_required=True, nirs_run=None):
    """Write one EEG recording for the deposit's run (sub, ses, task, run) and record everything the check needs.
    copy_of: path of the source data file when the file is copied (EDF: data records after the header must be identical;
    BrainVision .eeg: whole file identical). prewritten: (files, edits) of a recording already copied by copy_bids_eeg.
    nirs_required=False: the EEG has no fNIRS run with the same entities (nirs_run=(sub, ses, run, task) names the fNIRS
    run of the same subject used for the sync check, if any)."""
    r = _nirs_run(ctx, *(nirs_run or (sub, ses, run, task)), required=nirs_required)
    stats = {'sfreq': float(raw.info['sfreq']), 'n_times': int(raw.n_times), 'ch_names': list(raw.ch_names),
             'fingerprint': fingerprint(raw), 'types': {t: raw.get_channel_types().count(t)
                                                        for t in sorted(set(raw.get_channel_types()))}}
    units = units_check(raw)
    lf, lfnum = line_noise(raw)
    units['line_noise'] = {'detected_hz': lf, **lfnum}
    if prewritten is not None:
        files, edits = prewritten
    else:
        files, edits = writers.write_eeg(raw, ctx.scratch, ctx.tree, sub, task, ses=ses, run=run, policy=ctx.policy,
                                         sidecar=sidecar, fmt=fmt, events=events, event_id=event_id,
                                         channels_extra=channels_extra)
    copy = None
    if copy_of:
        data = [f for f in files if f.endswith(('_eeg.edf', '_eeg.bdf', '_eeg.eeg'))][0]
        out = os.path.join(ctx.tree, data)
        if data.endswith(('.edf', '.bdf')):
            a, b = sha256(copy_of, edf_header_bytes(copy_of)), sha256(out, edf_header_bytes(out))
        else:
            a, b = sha256(copy_of), sha256(out)
        copy = {'data_bytes_equal': a == b}
        if a != b:
            raise RuntimeError(f'{data}: copied data differ from the source')
    ev = [f for f in files if f.endswith('_events.tsv')]
    n_ev, eeg_on = 0, []
    if ev:
        with open(os.path.join(ctx.tree, ev[0]), encoding='utf-8') as fh:
            for row in csv.DictReader(fh, delimiter='\t'):
                if row.get('onset') in ('n/a', ''):
                    continue
                n_ev += 1
                if sync_filter is None or sync_filter(row.get('trial_type', '')):
                    eeg_on.append(float(row['onset']))
    nirs_on = ctx.nirs_onsets(r, nirs_trial_types) if r else []
    tol = max(tol, 1.5 / nirs_rate(ctx, r)) if r and nirs_rate(ctx, r) else tol   # fNIRS onsets are quantised to its samples
    s = sync.align(eeg_on, nirs_on, tol=tol)
    if r is None or (r and not r.get('events')):
        s['reason'] = 'no fNIRS run with these entities' if r is None else 'the fNIRS run has no events.tsv'
    item = {'kind': 'EEG', 'sub': sub, 'ses': ses, 'task': task, 'run': run, 'source': source, 'files': files,
            'source_stats': stats, 'units': units, 'n_events': n_ev, 'sync': s, 'header_edits': edits,
            'copy_check': copy, 'nirs': r['snirf'] if r else None,
            'duration_s': round(stats['n_times'] / stats['sfreq'], 3)}
    ctx.report['items'].append(item)
    return item


def nirs_rate(ctx, r):
    """SamplingFrequency of the deposit's fNIRS run (its _nirs.json), or None."""
    try:
        p = os.path.join(ctx.base, r['snirf'][:-len('_nirs.snirf')] + '_nirs.json')
        v = json.load(open(p)).get('SamplingFrequency')
        return float(v) if isinstance(v, (int, float)) and v > 0 else None
    except (OSError, ValueError, TypeError, KeyError):
        return None


def _nirs_run(ctx, sub, ses, run, task, required=True):
    try:
        return ctx.run_of(sub, ses, run, task)
    except LookupError:
        if required:
            raise
        return None


def physio_item(ctx, sub, task, datatype, recording, rows, columns, sfreq, start_time=0.0, ses=None, run=None,
                column_meta=None, extra=None, source=None, sync_result=None, nirs_required=True, note=None):
    """Write one *_physio.tsv.gz + json (writers.write_physio) and record it in the report.
    rows: sequences of values; pass the source's text tokens to keep the values exactly as released.
    column_meta: {column: {'Units': ..., 'Description': ...}}. sync_result: sync.align(...) output or
    {'verdict': 'same clock as <file>'} / {'verdict': 'none', 'reason': ...}."""
    r = _nirs_run(ctx, sub, ses, run, task, nirs_required)
    files, n = writers.write_physio(ctx.tree, sub, task, datatype, recording, rows, columns, sfreq, start_time,
                                    ses=ses, run=run, column_meta=column_meta, extra=extra)
    item = {'kind': 'Physiology', 'sub': sub, 'ses': ses, 'task': task, 'run': run, 'source': source, 'files': files,
            'n_samples': n, 'sfreq': sfreq, 'recording': recording, 'columns': list(columns),
            'channel_types': {c: (column_meta or {}).get(c, {}).get('Units', 'n/a') for c in columns},
            'sync': sync_result or {'verdict': 'n/a'}, 'nirs': r['snirf'] if r else None,
            'duration_s': round(n / sfreq, 3) if sfreq else None, 'note': note}
    ctx.report['items'].append(item)
    return item


def motion_item(ctx, sub, task, tracksys, rows, channels, sfreq, ses=None, run=None, sidecar=None, source=None,
                sync_result=None, nirs_required=True, note=None):
    """Write one BIDS motion recording (writers.write_motion) and record it in the report."""
    r = _nirs_run(ctx, sub, ses, run, task, nirs_required)
    files, n = writers.write_motion(ctx.tree, sub, task, tracksys, rows, channels, sfreq, ses=ses, run=run,
                                    sidecar=sidecar)
    item = {'kind': 'Motion', 'sub': sub, 'ses': ses, 'task': task, 'run': run, 'source': source, 'files': files,
            'n_samples': n, 'sfreq': sfreq, 'tracksys': tracksys,
            'channel_types': {c['name']: f"{c['type']} ({c['units']})" for c in channels},
            'sync': sync_result or {'verdict': 'n/a'}, 'nirs': r['snirf'] if r else None,
            'duration_s': round(n / sfreq, 3) if sfreq else None, 'note': note}
    ctx.report['items'].append(item)
    return item


def summarise_kind(ctx, kind):
    """Counts for Physiology / Motion items (EEG: summarise())."""
    items = [i for i in ctx.report['items'] if i['kind'] == kind]
    v = {}
    for i in items:
        v[i['sync']['verdict']] = v.get(i['sync']['verdict'], 0) + 1
    return {'n': len(items), 'subjects': len({i['sub'] for i in items}), 'sync': v,
            'hours': round(sum(i['duration_s'] or 0 for i in items) / 3600, 3),
            'sfreqs': sorted({i['sfreq'] for i in items}), 'files': sum(len(i['files']) for i in items)}


def summarise(ctx):
    items = [i for i in ctx.report['items'] if i['kind'] == 'EEG']
    v = {}
    for i in items:
        v[i['sync']['verdict']] = v.get(i['sync']['verdict'], 0) + 1
    types = {}
    for i in items:
        for t, n in i['source_stats']['types'].items():
            types[t] = types.get(t, 0) + n

    def rng(key):
        m = sorted(i['units'].get('eeg', {}).get(key, float('nan')) for i in items)
        return (m[0], m[-1]) if m else (None, None)
    return {'n': len(items), 'subjects': len({i['sub'] for i in items}), 'sync': v, 'types': types,
            'hours': round(sum(i['duration_s'] for i in items) / 3600, 3),
            'eeg_median_abs_uV_range': rng('median_abs_uV'), 'eeg_median_abs_dev_uV_range': rng('median_abs_dev_uV'),
            'eeg_median_abs_diff_uV_range': rng('median_abs_diff_uV'),
            'copies_equal': sum(1 for i in items if (i.get('copy_check') or {}).get('data_bytes_equal')),
            'sfreqs': sorted({i['source_stats']['sfreq'] for i in items})}


def sync_sentence(s):
    order = ('shared', 'partial', 'none')
    return ', '.join(f"{s['sync'].get(k, 0)} {k}" for k in order if s['sync'].get(k))


def _rec_label(i):
    lab = f"sub-{i['sub']}"
    if i.get('ses'):
        lab += f" ses-{i['ses']}"
    if i.get('task'):
        lab += f" task-{i['task']}"
    if i.get('run'):
        lab += f" run-{i['run']}"
    return lab


def sync_details(ctx, kind='EEG'):
    """One sentence naming the recordings whose sync verdict is not 'shared', with the reason."""
    out = []
    for i in ctx.report['items']:
        if i['kind'] != kind or i['sync'].get('verdict') in ('shared', 'n/a') or 'same clock' in str(i['sync'].get('verdict')):
            continue
        why = i['sync'].get('reason') or (
            f"{i['sync'].get('matched', 0)} of {min(i['sync'].get('n_a', 0), i['sync'].get('n_b', 0))} events matched"
            if i['sync'].get('n_a') else 'no trigger events in the added recording')
        out.append(f"{_rec_label(i)} ({i['sync']['verdict']}: {why})")
    return ('Not shared: ' + '; '.join(out) + '.') if out else ''


def units_sentence(s, unit_source):
    """README sentence on EEG units with the numbers; flags DC offsets when the raw level dwarfs the fluctuation."""
    a, b = s['eeg_median_abs_uV_range'], s['eeg_median_abs_dev_uV_range']
    c = s.get('eeg_median_abs_diff_uV_range') or (None, None)
    txt = (f"Units: microvolts as stated in {unit_source} (MNE reads volts). Median absolute EEG value per recording "
           f"{a[0]}-{a[1]} microvolts; median absolute deviation from the channel median {b[0]}-{b[1]} microvolts; median "
           f"sample-to-sample change {c[0]}-{c[1]} microvolts (first 60 s).")
    if a[1] is not None and b[1] is not None and a[1] > 1000 and a[1] > 5 * b[1]:
        txt += (" The raw level is dominated by electrode offsets (DC-coupled recording or no hardware high-pass in the "
                "data); high-pass filter before analysis.")
    return txt


def write_deposit_report(ctx, modality, extra=None):
    """code/modalities/<modality>_report.json: per-run numbers without checksums or dates (the deposit's text scans);
    source file names only when the deposit keeps source codes (no forbidden tokens)."""
    from ..text import scan_dates
    tok = f'{ctx.W}/conv/forbidden_tokens.txt'
    withhold = os.path.exists(tok) and any(line.strip() for line in open(tok))

    def src_name(v):
        if withhold:
            return 'withheld (pseudonymised source codes)'
        if isinstance(v, str) and scan_dates(v):
            return 'withheld (the source name holds a date)'
        return v
    items = []
    for i in ctx.report['items']:
        if i['kind'] != modality:
            continue
        d = {k: i.get(k) for k in ('sub', 'ses', 'task', 'run', 'n_events', 'duration_s', 'units', 'sync', 'recording',
                                   'tracksys', 'columns', 'note') if k in i}
        d['files'] = [os.path.basename(f) for f in i['files']]
        d['source'] = src_name(i.get('source'))
        d['sampling_frequency'] = i['source_stats']['sfreq'] if 'source_stats' in i else i.get('sfreq')
        d['n_samples'] = i['source_stats']['n_times'] if 'source_stats' in i else i.get('n_samples')
        d['channel_types'] = i['source_stats']['types'] if 'source_stats' in i else i.get('channel_types')
        d['copy_data_bytes_equal'] = (i.get('copy_check') or {}).get('data_bytes_equal')
        items.append(d)
    skipped = [{'reason': x['reason'], **({'source': src_name(x['source'])} if 'source' in x and not withhold else {})}
               for x in ctx.report.get('skipped', [])]
    summ = ctx.report.get('summary') if modality == 'EEG' else summarise_kind(ctx, modality)
    rep = {'modality': modality, 'date_policy': ctx.report.get('date_policy', {}).get('policy'),
           'line_noise_decision': ctx.report.get('line_noise_decision') if modality == 'EEG' else None,
           'skipped': skipped, 'summary': summ, 'items': items}
    rep.update(extra or {})
    d = os.path.join(ctx.tree, 'code', 'modalities')
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f'{modality.lower()}_report.json')
    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(rep, fh, indent=1, ensure_ascii=False, default=str)
        fh.write('\n')
    return os.path.relpath(p, ctx.tree)
