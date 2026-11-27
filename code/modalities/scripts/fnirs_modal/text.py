"""README section, README sentence replacements, GeneratedBy entry and CHANGES text for an added modality.

No dates and no checksums are written into any text of the tree: the campaign's pre-gates (R6/bin/fnirs_datescan.py and
fnirs_bids.privacy) count every date-like string whose day is not 01, and long hex strings can contain such digit runs.
"""
from __future__ import annotations

import json
import re

SECTION_RX = re.compile(r'^## (Added modalities|EEG|Physiology|Motion)\b', re.M)
CODE_URL = 'https://github.com/eegdash/ieeg-discovery-agent/tree/fnirs-modal-1108/scripts/fnirs_modal'


def generated_by(commit: str, modalities) -> dict:
    return {
        'Name': 'fnirs_modal modality complement (ieeg-discovery-agent, scripts/fnirs_modal)',
        'Version': commit[:10],
        'CodeURL': CODE_URL,
        'Description': ('Adds the ' + ', '.join(modalities) + ' recordings of the same public release to this private '
                        'NEMAR copy (BIDS 1.10 datatypes; fNIRS files unchanged).'),
    }


def add_generated_by(dd: dict, entry: dict) -> dict:
    gb = list(dd.get('GeneratedBy') or [])
    if not any(g.get('Name') == entry['Name'] and g.get('Version') == entry['Version'] for g in gb):
        gb.append(entry)
    dd['GeneratedBy'] = gb
    return dd


def apply_readme(readme: str, section: str, replace=()) -> str:
    """readme: the base README already cut before the enrich section. Sentences in `replace` must exist exactly once."""
    if SECTION_RX.search(readme) and section.strip() and section.split('\n', 1)[0] in readme:
        raise ValueError('README already holds this added-modality section')
    for old, new in replace:
        k = readme.count(old)
        if k != 1:
            raise ValueError(f'README replacement target found {k} times: {old[:60]!r}')
        readme = readme.replace(old, new)
    return readme.rstrip('\n') + '\n\n' + section.strip('\n') + '\n'


# The two campaign scans this text must pass, reproduced exactly:
# (a) R6/bin/fnirs_datescan.py = dep1024b_datescrub PATS (a hit unless it starts/ends with 01 ...) + dd.mm.yy(yy) with a
#     day 02-31 and a month 01-12; (b) fnirs_bids.privacy date patterns (a hit unless the day group is 1).
_MON = "(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
_PATS = [re.compile(r"\b(\d{1,2}) " + _MON + r" (\d{4})\b"),
         re.compile(r"\b" + _MON + r" +(\d{1,2})(,?) (\d{4})\b"),
         re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)"),
         re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b"),
         re.compile(r"(?<!\d)((?:19|20)\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)")]
_DOT = re.compile(r"(?<![\d.])(\d{2})\.(\d{2})\.(\d{2}|\d{4})(?![\d.])")
_DOI = re.compile(r"\b10\.\d{4,9}/[^\s\"'<>]+")


def scan_dates(text: str) -> int:
    """Date-like strings counted by the campaign scans (datescan + fnirs privacy); must be 0 for every text we write."""
    try:
        from .paths import ALLOW_LITERALS
    except ImportError:   # the copy in a deposit's code/modalities has no campaign paths module
        ALLOW_LITERALS = ()
    for lit in ALLOW_LITERALS:
        text = text.replace(lit, ' ')
    t = _DOI.sub(' ', text)
    n = 0
    for pat in _PATS:
        for m in pat.finditer(t):
            s = m.group(0)
            if not (s.endswith("01") or s.startswith("01") or " 01" in s or "-01" in s or "/01/" in s[:6]):
                n += 1
    for m in _DOT.finditer(t):
        dd, mm = int(m.group(1)), int(m.group(2))
        if 1 <= mm <= 12 and 2 <= dd <= 31:
            n += 1
    try:
        import os
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from fnirs_bids.privacy import DATES
        for kind, rx in DATES:
            for m in rx.finditer(t):
                if kind == 'compact_date' or int(m.group(1)) != 1:
                    n += 1
    except ImportError:
        pass
    return n


def verify_readme(base_cut: str, new: str, section: str, replace=()) -> None:
    """Frozen-text check: `new` must be exactly the base README (cut before the enrich section) with the given sentence
    replacements and the appended section, i.e. apply_readme(base_cut, section, replace). Raises ValueError otherwise."""
    expected = apply_readme(base_cut, section, replace)
    if new != expected:
        raise ValueError('README differs from the base README outside the added section and the listed replacements')


def verify_dd(base: dict, new: dict) -> None:
    """Frozen-field check of dataset_description.json: identical except one GeneratedBy entry appended."""
    if set(base) | {'GeneratedBy'} != set(new) | {'GeneratedBy'}:
        raise ValueError(f'dataset_description keys differ: {sorted(set(base) ^ set(new))}')
    for k in base:
        if k != 'GeneratedBy' and base[k] != new[k]:
            raise ValueError(f'dataset_description field changed: {k}')
    old, gb = list(base.get('GeneratedBy') or []), list(new.get('GeneratedBy') or [])
    if gb[:len(old)] != old or len(gb) != len(old) + 1:
        raise ValueError('GeneratedBy must keep every entry and append exactly one')


def dumps(d) -> str:
    return json.dumps(d, indent=2, ensure_ascii=False) + '\n'
