"""nm000764 / zenodo_4501987 (Chaudhary et al. 2021, ALS patients in CLIS): BrainVision EEG in the patient archives
P<nn>.zip. The fNIRS conversion took subject <nn> from 'P<nn>/', session from '/BCI/D<d>/' and run from '/NIRS/S<s>/'
(scripts/fnirs_bids/configs/zenodo_4501987.json). The EEG of the same BCI block is 'P<nn>/BCI/D<d>/EEG/S<s>/' and is added
as task BCI, session <d>, run <s> when the deposit has that fNIRS run. EEG-only recordings (BCI blocks without fNIRS,
AEP, SEP, sleep and rest recordings) are not added; they are listed as skipped.
Files are copied by mne-bids (BrainVision); 'New Segment' timestamps follow the deposit's date policy.
"""
from __future__ import annotations

import os
import re
import zipfile

from .common import eeg_item, line_noise, summarise, sync_details, sync_sentence, units_sentence, write_deposit_report

RX = re.compile(r'^P(\d+)/BCI/D(\d+)/EEG/S(\d+)/(P\d+_BCI_D\d+_S\d+)\.vhdr$')


def _fix_refs(vhdr, stem):
    for p in (vhdr, vhdr[:-5] + '.vmrk'):
        t = open(p, 'rb').read().decode('latin-1')
        t2 = re.sub(r'(?m)^DataFile=.*?(\r?)$', lambda m: f'DataFile={stem}.eeg{m.group(1)}', t)
        if p == vhdr:
            t2 = re.sub(r'(?m)^MarkerFile=.*?(\r?)$', lambda m: f'MarkerFile={stem}.vmrk{m.group(1)}', t2)
        if t2 != t:
            open(p, 'wb').write(t2.encode('latin-1'))


def convert(ctx):
    import mne
    mne.set_log_level('ERROR')
    xdir = os.path.join(ctx.scratch, 'x')
    os.makedirs(xdir, exist_ok=True)
    n_src = 0
    for zname in sorted(f for f in os.listdir(ctx.release) if re.fullmatch(r'P\d+\.zip', f)):
        zf = zipfile.ZipFile(os.path.join(ctx.release, zname))
        names = [i.filename for i in zf.infolist() if not i.is_dir() and '__MACOSX' not in i.filename]
        for n in sorted(names):
            if not n.endswith('.vhdr'):
                continue
            n_src += 1
            m = RX.match(n)
            if not m:
                ctx.report['skipped'].append({'source': f'{zname}!{n}', 'reason': 'EEG-only recording (AEP, SEP, sleep or '
                                              'rest): no fNIRS recording of this task in the deposit'})
                continue
            code, d, s, stem = m.groups()
            sub = ctx.submap.get(code)
            if sub is None or not any(r['sub'] == sub and r['ses'] == d and r['run'] == s and r['task'] == 'BCI'
                                      for r in ctx.runs):
                ctx.report['skipped'].append({'source': f'{zname}!{n}', 'reason': 'BCI EEG block without an fNIRS '
                                              'recording of the same day/block in the deposit'})
                continue
            base = n[:-5]
            for ext in ('.vhdr', '.vmrk', '.eeg'):
                with zf.open(base + ext) as src, open(os.path.join(xdir, stem + ext), 'wb') as dst:
                    while True:
                        b = src.read(16 << 20)
                        if not b:
                            break
                        dst.write(b)
            vh = os.path.join(xdir, stem + '.vhdr')
            _fix_refs(vh, stem)
            raw = mne.io.read_raw_brainvision(vh, preload=False, verbose=False)
            raw.set_channel_types({c: ('eog' if c.upper().startswith('EOG') else 'emg' if c.upper().startswith('EMG')
                                       else 'misc') for c in raw.ch_names
                                   if c.upper().startswith(('EOG', 'EMG')) or c.upper() in ('NA', 'N/A')})
            lf = line_noise(raw)[0]
            eeg_item(ctx, raw, sub, 'BCI', ses=d, run=s, source=f'{zname}!{n}', copy_of=os.path.join(xdir, stem + '.eeg'),
                     sidecar={'PowerLineFrequency': lf if lf else 'n/a', 'EEGReference': 'n/a'},
                     sync_filter=lambda tt: tt.startswith('Stimulus'))
            for ext in ('.vhdr', '.vmrk', '.eeg'):
                os.remove(os.path.join(xdir, stem + ext))
    ctx.report['source_files'] = n_src
    s = summarise(ctx)
    ctx.report['summary'] = s
    lines = {}
    for i in ctx.report['items']:
        v = i['units']['line_noise']['detected_hz']
        lines[str(v)] = lines.get(str(v), 0) + 1
    ctx.report['line_noise_decision'] = {'per_recording_detected': lines}
    write_deposit_report(ctx, 'EEG')
    nskip = len(ctx.report['skipped'])
    section = f"""## EEG (added to this copy)

- The patient archives (P01, P04, P09, P17) hold BrainVision EEG recorded with the fNIRS during the BCI sessions (folder BCI/D<day>/EEG/S<block>, next to BCI/D<day>/NIRS/S<block>). The {s['n']} EEG recordings of the BCI blocks that have an fNIRS recording in this copy ({s['subjects']} subjects) were added under sub-*/ses-*/eeg/ as task BCI with the session and run of the fNIRS file (day = session, block = run, as in the fNIRS conversion). Total duration {s['hours']} h; sampling rate {', '.join(str(x) for x in s['sfreqs'])} Hz.
- Not added ({nskip} recordings): EEG-only recordings of the archives (auditory and somatosensory evoked potentials, sleep, rest) and BCI blocks without an fNIRS recording in this copy. They stay in the source release.
- The .eeg signal files are the release's bytes (checked for all {s['copies_equal']} files); header and marker files were rewritten only for the BIDS file names and the 'New Segment' timestamps (the convention of this copy).
- Channels (counts over all recordings): {s['types']}; channels labelled EOG* and EMG* are typed EOG and EMG, a channel labelled NA is MISC, all others EEG. {units_sentence(s, 'the BrainVision headers')}
- Events: the BrainVision markers of each recording (events.tsv). Sync with the fNIRS events of the same block ('Stimulus' markers against the fNIRS events.tsv onsets, one constant offset per run, tolerance 0.1 s or 1.5 fNIRS samples, whichever is larger): {sync_sentence(s)}. {sync_details(ctx)} Per-run numbers are in code/modalities/eeg_report.json.
- PowerLineFrequency: from the EEG spectrum of each recording (50 vs 60 Hz peak; n/a where neither stands out; numbers in code/modalities/eeg_report.json); EEGReference: not stated in the release (n/a).
"""
    replace = [('- EEG and other modalities in the patient archives are outside this fNIRS conversion.',
                "- The EEG of the BCI blocks with fNIRS is included (section 'EEG (added to this copy)'); the other modalities "
                'and EEG-only recordings in the patient archives are outside this conversion.')]
    changes = (f"- Added EEG: {s['n']} BrainVision recordings of the BCI blocks that have fNIRS ({s['subjects']} subjects) under "
               "sub-*/ses-*/eeg/, copied from the patient archives with marker timestamps by this copy's convention; events "
               "from the BrainVision markers; code/modalities/ (converter and per-run report); README section 'EEG (added to "
               "this copy)'; dataset_description GeneratedBy entry for the conversion.")
    return {'modalities': ['EEG'], 'readme_section': section, 'readme_replace': replace, 'changes': changes,
            'proposed_name': None}   # the deposit name already says fNIRS and EEG
