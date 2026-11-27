"""BIDS writers for the added modalities.

- write_eeg: mne_bids.write_raw_bids into a scratch BIDS root, then only the recording's own files are moved into the
  output tree (scans.tsv, participants.*, dataset_description.json and README of the scratch root are dropped: the
  deposit keeps its own). EDF/BrainVision sources are copied by mne-bids (format 'auto'), every other source is written
  as BrainVision (pybv, float32, microvolts). Headers are anonymised afterwards (anon.py) following the deposit's
  date policy, and the sidecar gets the dataset's documented fields (PowerLineFrequency, EEGReference, Manufacturer...).
- write_physio: *_physio.tsv.gz (no header, gzip without name/mtime) + *_physio.json (SamplingFrequency, StartTime,
  Columns, per-column Units/Description).
- write_motion: BIDS motion datatype (*_tracksys-<label>_motion.tsv + json + channels.tsv).
"""
from __future__ import annotations

import gzip
import io
import json
import os
import shutil

from . import anon

ROOT_FILES_DROP = ('participants.tsv', 'participants.json', 'dataset_description.json', 'README', 'README.md',
                   'CHANGES', '.bidsignore')


def entities(sub, task, ses=None, run=None, acq=None, **extra):
    """BIDS file-name stem in the canonical entity order used here (sub, ses, task, acq, run, recording/tracksys)."""
    s = f'sub-{sub}'
    if ses:
        s += f'_ses-{ses}'
    s += f'_task-{task}'
    if extra.get('tracksys'):
        s += f"_tracksys-{extra['tracksys']}"
    if acq:
        s += f'_acq-{acq}'
    if run not in (None, ''):
        s += f'_run-{run}'
    if extra.get('recording'):
        s += f"_recording-{extra['recording']}"
    return s


def subdir(root, sub, ses, datatype):
    d = os.path.join(root, f'sub-{sub}', *( [f'ses-{ses}'] if ses else []), datatype)
    os.makedirs(d, exist_ok=True)
    return d


def write_eeg(raw, scratch, out_root, sub, task, ses=None, run=None, acq=None, policy='unknown', sidecar=None,
              events=None, event_id=None, fmt='auto', channels_extra=None):
    """Write one EEG recording. Returns (list of output paths relative to out_root, edits report)."""
    import mne_bids
    bp = mne_bids.BIDSPath(subject=sub, session=ses, task=task, run=run, acquisition=acq, datatype='eeg',
                           suffix='eeg', root=scratch)
    kw = dict(overwrite=True, verbose=False)
    if raw.preload or fmt != 'auto':
        kw.update(allow_preload=True, format='BrainVision' if fmt in ('auto', 'BrainVision') else fmt)
    if events is not None:
        kw.update(events=events, event_id=event_id)
    mne_bids.write_raw_bids(raw, bp, **kw)
    src_dir = os.path.join(scratch, f'sub-{sub}', *([f'ses-{ses}'] if ses else []), 'eeg')
    stem = entities(sub, task, ses, run, acq)
    edits = []
    dst_dir = subdir(out_root, sub, ses, 'eeg')
    written = []
    for fn in sorted(os.listdir(src_dir)):
        if not fn.startswith(stem + '_'):
            continue
        p = os.path.join(src_dir, fn)
        if fn.endswith(('.edf', '.bdf')):
            edits.append(anon.anonymise_edf(p, policy))
        elif fn.endswith('.vmrk'):
            edits.append(anon.anonymise_vmrk(p, policy))
        elif fn.endswith('.vhdr'):
            edits.append(anon.redact_text_dates(p))
        elif fn.endswith('_eeg.json'):
            d = json.load(open(p))
            for k, v in (sidecar or {}).items():
                if v is None:
                    d.pop(k, None)
                else:
                    d[k] = v
            json.dump(d, open(p, 'w'), indent=4, ensure_ascii=False)
            open(p, 'a').write('\n')
        elif fn.endswith('_channels.tsv') and channels_extra:
            _channels_patch(p, channels_extra)
        dst = os.path.join(dst_dir, fn)
        if os.path.exists(dst):
            os.remove(dst)
        shutil.move(p, dst)
        written.append(os.path.relpath(dst, out_root))
    if not any(w.endswith(('_eeg.edf', '_eeg.vhdr', '_eeg.bdf', '_eeg.set')) for w in written):
        raise RuntimeError(f'no EEG data file written for {stem}')
    return written, edits


def _channels_patch(path, extra):
    """extra: {channel name: {column: value}} (e.g. type ECG / description); unknown channels are an error."""
    lines = open(path, encoding='utf-8').read().rstrip('\n').split('\n')
    hdr = lines[0].split('\t')
    rows = [l.split('\t') for l in lines[1:]]
    names = [r[0] for r in rows]
    for ch in extra:
        if ch not in names:
            raise KeyError(f'channel {ch} not in {os.path.basename(path)}')
    for col in sorted({c for v in extra.values() for c in v}):
        if col not in hdr:
            hdr.append(col)
            for r in rows:
                r.append('n/a')
    for r in rows:
        for col, val in extra.get(r[0], {}).items():
            r[hdr.index(col)] = str(val)
    open(path, 'w', encoding='utf-8').write('\n'.join(['\t'.join(hdr)] + ['\t'.join(r) for r in rows]) + '\n')


def _fmt(v):
    if isinstance(v, str):
        return v
    if v != v:  # NaN
        return 'n/a'
    if float(v).is_integer() and abs(v) < 1e15:
        return str(int(v))
    return repr(float(v))


def _tsv_gz_bytes(rows):
    buf = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buf, mtime=0) as gz:
        for r in rows:
            gz.write(('\t'.join(_fmt(v) for v in r) + '\n').encode('utf-8'))
    return buf.getvalue()


def write_physio(out_root, sub, task, datatype, recording, rows, columns, sfreq, start_time=0.0, ses=None, run=None,
                 acq=None, column_meta=None, extra=None):
    """rows: iterable of sequences (one per sample; strings are written verbatim, numbers losslessly via repr).
    Returns the two relative paths."""
    if not columns:
        raise ValueError('physio needs column names')
    d = subdir(out_root, sub, ses, datatype)
    stem = entities(sub, task, ses, run, acq, recording=recording)
    data = _tsv_gz_bytes(rows)
    n = 0
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz:
        for line in gz:
            if len(line.rstrip(b'\n').split(b'\t')) != len(columns):
                raise ValueError(f'{stem}: row {n} has the wrong number of columns')
            n += 1
    if n == 0:
        raise ValueError(f'{stem}: no samples')
    open(os.path.join(d, stem + '_physio.tsv.gz'), 'wb').write(data)
    side = {'SamplingFrequency': sfreq, 'StartTime': start_time, 'Columns': list(columns)}
    for c, m in (column_meta or {}).items():
        if c not in columns:
            raise KeyError(c)
        side[c] = m
    side.update(extra or {})
    with open(os.path.join(d, stem + '_physio.json'), 'w', encoding='utf-8') as fh:
        json.dump(side, fh, indent=4, ensure_ascii=False)
        fh.write('\n')
    rel = os.path.relpath(os.path.join(d, stem), out_root)
    return [rel + '_physio.tsv.gz', rel + '_physio.json'], n


MOTION_TYPES = {'ACCEL', 'ANGACCEL', 'GYRO', 'JNTANG', 'LATENCY', 'MAGN', 'MISC', 'ORNT', 'POS', 'VEL'}


def write_motion(out_root, sub, task, tracksys, rows, channels, sfreq, ses=None, run=None, acq=None, sidecar=None):
    """channels: list of dicts with name, component, type, tracked_point, units (+ optional columns).
    Returns relative paths."""
    req = ('name', 'component', 'type', 'tracked_point', 'units')
    for c in channels:
        for k in req:
            if k not in c:
                raise KeyError(f'channel lacks {k}: {c}')
        if c['type'] not in MOTION_TYPES:
            raise ValueError(f"motion channel type {c['type']}")
    d = subdir(out_root, sub, ses, 'motion')
    stem = entities(sub, task, ses, run, acq, tracksys=tracksys)
    n = 0
    with open(os.path.join(d, stem + '_motion.tsv'), 'w', encoding='utf-8') as fh:
        for r in rows:
            if len(r) != len(channels):
                raise ValueError(f'{stem}: row {n} has {len(r)} values for {len(channels)} channels')
            fh.write('\t'.join(_fmt(v) for v in r) + '\n')
            n += 1
    if n == 0:
        raise ValueError(f'{stem}: no samples')
    cols = list(req) + sorted({k for c in channels for k in c if k not in req})
    with open(os.path.join(d, stem + '_channels.tsv'), 'w', encoding='utf-8') as fh:
        fh.write('\t'.join(cols) + '\n')
        for c in channels:
            fh.write('\t'.join(str(c.get(k, 'n/a')) for k in cols) + '\n')
    side = {'TaskName': task, 'SamplingFrequency': sfreq}
    counts = {}
    for c in channels:
        counts[c['type']] = counts.get(c['type'], 0) + 1
    for t, k in counts.items():
        side[f'{t}ChannelCount'] = k
    side['MotionChannelCount'] = len(channels)
    side['TrackedPointsCount'] = len({c['tracked_point'] for c in channels})
    side.update(sidecar or {})
    with open(os.path.join(d, stem + '_motion.json'), 'w', encoding='utf-8') as fh:
        json.dump(side, fh, indent=4, ensure_ascii=False)
        fh.write('\n')
    rel = os.path.relpath(os.path.join(d, stem), out_root)
    return [rel + '_motion.tsv', rel + '_motion.json', rel + '_channels.tsv'], n
