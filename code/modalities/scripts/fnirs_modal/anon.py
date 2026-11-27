"""Header anonymisation of copied EEG files, following the deposit's own date convention.

Date policy of a deposit (read from its SNIRF files, see deposit_date_policy):
- 'unknown': the converted SNIRF files say MeasurementDate 'unknown'  -> no date at all in the new files
  (EDF startdate 01.01.85 00.00.00, the EDF 'unknown date' value; BrainVision 'New Segment' without its timestamp);
- 'month':   sanitized SNIRF copies keep YYYY-MM-01                    -> the same in the new files
  (EDF startdate 01.MM.YY 00.00.00; BrainVision 'New Segment' timestamp YYYYMM01000000000000).
EDF/BDF patient field -> 'X X X X', recording field -> 'Startdate X X X X' (EDF+ conventions for unknown values).
Matched values are never printed or returned; functions return counts and field names only.
"""
from __future__ import annotations

import glob
import os
import re

DATE_RX = re.compile(r'^\s*(\d{4})-(\d{2})-(\d{2})')
MON = '(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*'
# date patterns of R6/bin/fnirs_datescan.py (dep1024b_datescrub) and fnirs_bids.privacy, used to redact free-text comments
TEXT_DATES = [
    re.compile(r'\b(\d{1,2})[ -]' + MON + r'[ -](\d{2,4})\b', re.I),
    re.compile(r'\b' + MON + r' +(\d{1,2}),? +(\d{4})\b', re.I),
    re.compile(r'(?<!\d)(\d{4})[-_/.](\d{2})[-_/.](\d{2})(?!\d)'),
    re.compile(r'(?<!\d)(\d{1,2})[./_-](\d{1,2})[./_-]((?:19|20)\d\d)(?!\d)'),
    re.compile(r'(?<![\d.])(\d{2})\.(\d{2})\.(\d{2})(?![\d.])'),
    re.compile(r'(?<!\d)((?:19|20)\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)'),
]


def deposit_date_policy(tree: str):
    """('unknown'|'month', evidence) from the MeasurementDate tags of the deposit's SNIRF files (first 5)."""
    import h5py
    seen = {}
    for p in sorted(glob.glob(os.path.join(tree, 'sub-*', '**', '*_nirs.snirf'), recursive=True))[:5]:
        try:
            with h5py.File(p, 'r') as f:
                g = sorted(k for k in f.keys() if k.startswith('nirs'))[0]
                v = f[g + '/metaDataTags/MeasurementDate'][()]
                if hasattr(v, 'shape') and getattr(v, 'shape', ()):
                    v = v.ravel()[0]
                v = v.decode() if isinstance(v, bytes) else str(v)
        except Exception:  # noqa: BLE001
            v = 'unreadable'
        m = DATE_RX.match(v)
        k = 'month' if (m and m.group(3) == '01') else ('date' if m else 'unknown')
        seen[k] = seen.get(k, 0) + 1
    if seen.get('date'):
        raise ValueError(f'deposit SNIRF files hold full dates: {seen}')
    pol = 'month' if seen.get('month') else 'unknown'
    return pol, {'snirf_measurementdate_kinds': seen}


def _edf_month(field: bytes):
    m = re.match(rb'^(\d{2})\.(\d{2})\.(\d{2})$', field)
    return (m.group(2).decode(), m.group(3).decode()) if m else None


def anonymise_edf(path: str, policy: str) -> dict:
    """Rewrite the 256-byte main header of an EDF/EDF+/BDF file in place (signals untouched)."""
    if policy not in ('unknown', 'month'):
        raise ValueError(policy)
    with open(path, 'r+b') as f:
        h = bytearray(f.read(256))
        if len(h) < 256:
            raise ValueError(f'short EDF header: {path}')
        before = bytes(h)
        h[8:88] = b'X X X X'.ljust(80)
        h[88:168] = b'Startdate X X X X'.ljust(80)
        mon = _edf_month(bytes(h[168:176]))
        if policy == 'month' and mon:
            h[168:176] = f'01.{mon[0]}.{mon[1]}'.encode()
        else:
            h[168:176] = b'01.01.85'
        h[176:184] = b'00.00.00'
        f.seek(0)
        f.write(h)
    return {'file': os.path.basename(path), 'fields_changed': [n for n, (a, b) in
            {'patient': (8, 88), 'recording': (88, 168), 'startdate': (168, 176), 'starttime': (176, 184)}.items()
            if before[a:b] != bytes(h[a:b])]}


def edf_header_ok(path: str) -> bool:
    """Same acceptance rule as R6/bin/fnirs_datescan.py."""
    h = open(path, 'rb').read(256).decode('latin-1')
    pat, rec, sd = h[8:88].strip(), h[88:168].strip(), h[168:176]
    ok_pat = pat == '' or pat.split()[0:4] == ['X', 'X', 'X', 'X'] or set(pat.replace(' ', '')) <= {'X'}
    ok_rec = rec == '' or rec.startswith('Startdate X') or set(rec.replace(' ', '')) <= {'X'}
    return ok_pat and ok_rec and sd.startswith('01.')


def anonymise_vmrk(path: str, policy: str) -> dict:
    """BrainVision marker file: 'New Segment' timestamps follow the policy; every other byte is kept."""
    raw = open(path, 'rb').read()
    txt = raw.decode('latin-1')
    n = 0
    out = []
    for line in txt.split('\n'):
        if 'New Segment' in line and line.lstrip().startswith('Mk'):
            cr = line.endswith('\r')
            body = line[:-1] if cr else line
            f = body.split(',')
            if len(f) >= 6 and re.fullmatch(r'\s*\d{14,20}\s*', f[5]):
                ts = f[5].strip()
                if policy == 'month':
                    f[5] = ts[:6] + '01' + '0' * (len(ts) - 8)
                else:
                    f = f[:5]
                n += 1
                body = ','.join(f)
            line = body + ('\r' if cr else '')
        out.append(line)
    new = '\n'.join(out)
    if new != txt:
        open(path, 'wb').write(new.encode('latin-1'))
    return {'file': os.path.basename(path), 'new_segment_timestamps': n}


def redact_text_dates(path: str, sections=('[Comment]',)) -> dict:
    """Replace date strings in the given INI sections of a text header (BrainVision .vhdr comments) by 'XX'.
    Only free-text comment sections are touched; the common/channel/binary sections stay byte-identical."""
    raw = open(path, 'rb').read()
    txt = raw.decode('latin-1')
    out, cur, n = [], None, 0
    for line in txt.split('\n'):
        s = line.strip()
        if s.startswith('[') and s.endswith(']'):
            cur = s
        elif cur in sections:
            for rx in TEXT_DATES:
                line, k = rx.subn('XX', line)
                n += k
        out.append(line)
    if n:
        open(path, 'wb').write('\n'.join(out).encode('latin-1'))
    return {'file': os.path.basename(path), 'redacted_dates': n}
