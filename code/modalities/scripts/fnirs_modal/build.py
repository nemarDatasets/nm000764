"""Build, assemble and check a complemented deposit tree.

  python -m fnirs_modal.build convert  --work-id ID --addon DIR --scratch DIR [--rev REV]
      materialise the deposit at REV into DIR/base, run datasets/<ID>.py, write DIR/tree/** (new files only),
      DIR/README_SECTION.md, DIR/readme_replace.json, DIR/CHANGES.txt, DIR/generatedby.json, DIR/report.json
  python -m fnirs_modal.build assemble --work-id ID --addon DIR --out N [--rev REV]
      N = deposit tree at REV (basetree) + DIR/tree/** + README section + GeneratedBy entry; N is the input of
      R6/l9/bin/correct_deposit.sh
  python -m fnirs_modal.build check    --work-id ID --tree N --addon DIR --out JSON
      read every added file back (EEG with mne_bids.read_raw_bids, physio/motion by parsing), compare with the source
      numbers recorded at conversion, run the campaign's text scans on the added text files

REV defaults to origin/main of R6/work/<ID>/bids (the caller fetches first). Nothing here pushes or uploads.
"""
from __future__ import annotations

import argparse
import csv
import glob
import importlib
import json
import os
import re
import shutil
import subprocess
import sys

from . import anon, basetree, text
from .paths import R6
ENT_RX = re.compile(r'(sub|ses|task|acq|run)-([A-Za-z0-9]+)')


def plan_row(work_id):
    with open(f'{R6}/plan/plan.tsv') as fh:
        for r in csv.DictReader(fh, delimiter='\t'):
            if r['id'] == work_id:
                return r
    raise KeyError(work_id)


def git_show(T, rev, path):
    p = subprocess.run(['git', '-C', T, 'show', f'{rev}:{path}'], capture_output=True)
    return p.stdout.decode('utf-8') if p.returncode == 0 else None


def subject_map(T, rev, work_id):
    """source code -> BIDS label, from the deposit's own sourcedata/subject_map.tsv (else conv/subject_map.tsv)."""
    txt = git_show(T, rev, 'sourcedata/subject_map.tsv')
    where = 'sourcedata/subject_map.tsv'
    if txt is None:
        p = f'{R6}/work/{work_id}/conv/subject_map.tsv'
        txt = open(p).read()
        where = 'conv/subject_map.tsv'
    rows = list(csv.DictReader(txt.splitlines(), delimiter='\t'))
    if not rows or 'bids_label' not in rows[0]:
        raise ValueError(f'subject map without bids_label column ({where})')
    src = [k for k in rows[0] if k != 'bids_label'][0]
    m = {r[src]: r['bids_label'] for r in rows}
    if len(set(m.values())) != len(m):
        raise ValueError('subject map is not one-to-one')
    return m, where


def nirs_runs(base):
    out = []
    for p in sorted(glob.glob(os.path.join(base, 'sub-*', '**', '*_nirs.snirf'), recursive=True)):
        e = dict(ENT_RX.findall(os.path.basename(p)))
        ev = p[:-len('_nirs.snirf')] + '_events.tsv'
        out.append({'sub': e.get('sub'), 'ses': e.get('ses'), 'task': e.get('task'), 'acq': e.get('acq'),
                    'run': e.get('run'), 'snirf': os.path.relpath(p, base),
                    'events': os.path.relpath(ev, base) if os.path.exists(ev) else None})
    return out


class Ctx:
    def __init__(self, work_id, addon, scratch=None, rev='origin/main'):
        self.work_id = work_id
        self.W = f'{R6}/work/{work_id}'
        self.T = f'{self.W}/bids'
        self.nm = open(f'{self.W}/NEMAR_ID').read().strip()
        self.rev = subprocess.run(['git', '-C', self.T, 'rev-parse', rev], check=True, capture_output=True,
                                  text=True).stdout.strip()
        self.release = plan_row(work_id)['local_path']
        self.addon = addon
        self.tree = os.path.join(addon, 'tree')
        self.base = os.path.join(addon, 'base')
        self.scratch = scratch or os.path.join(addon, 'scratch')
        self.report = {'work_id': work_id, 'nm': self.nm, 'base_rev': self.rev, 'items': [], 'skipped': []}

    def prepare(self):
        for d in (self.tree, self.base, self.scratch):
            if os.path.exists(d) and os.listdir(d):
                raise FileExistsError(f'{d} not empty')
        st = basetree.materialise(self.T, self.rev, self.base)
        self.report['base'] = {k: v for k, v in st.items() if k != 'keys'}
        self.policy, ev = anon.deposit_date_policy(self.base)
        self.report['date_policy'] = {'policy': self.policy, **ev}
        self.submap, where = subject_map(self.T, self.rev, self.work_id)
        self.report['subject_map'] = {'from': where, 'n': len(self.submap)}
        self.runs = nirs_runs(self.base)
        self.report['nirs_runs'] = len(self.runs)
        os.makedirs(self.tree, exist_ok=True)
        os.makedirs(self.scratch, exist_ok=True)

    def run_of(self, sub, ses=None, run=None, task=None):
        c = [r for r in self.runs if r['sub'] == sub and r['ses'] == ses and r['run'] == run and
             (task is None or r['task'] == task)]
        if len(c) != 1:
            raise LookupError(f'{len(c)} NIRS runs for sub={sub} ses={ses} run={run} task={task}')
        return c[0]

    def nirs_onsets(self, r, trial_types=None):
        from .sync import read_onsets
        return read_onsets(os.path.join(self.base, r['events']), trial_types) if r.get('events') else []


CODE_README = """# code/modalities

Converter used to add the {mods} recordings of the original release to this copy (lane modal1108,
ieeg-discovery-agent commit {commit10}, scripts/fnirs_modal). <modality>_report.json holds the per-recording numbers:
sampling rate and samples, channel types, units check (median absolute value and offset-free amplitudes in microvolts),
mains frequency from the spectrum, events, the shared-trigger check against the fNIRS events of the same run, and the
data-copy check. scripts/fnirs_modal is the converter; datasets/<source id>.py maps the release files to this copy's own
subject/session/run labels. The campaign paths module (paths.py) and the test suite are not included.
"""


def copy_code(ctx, mods, commit):
    src = os.path.dirname(os.path.abspath(__file__))
    dst = os.path.join(ctx.tree, 'code', 'modalities', 'scripts', 'fnirs_modal')
    for dp, dns, fns in os.walk(src):
        dns[:] = [d for d in dns if d != '__pycache__']
        for f in fns:
            if not f.endswith('.py') or f == 'paths.py':
                continue
            if os.path.basename(dp) == 'datasets' and f not in ('__init__.py', 'common.py', ctx.work_id + '.py'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), src)
            os.makedirs(os.path.dirname(os.path.join(dst, rel)), exist_ok=True)
            shutil.copyfile(os.path.join(dp, f), os.path.join(dst, rel))
    with open(os.path.join(ctx.tree, 'code', 'modalities', 'README.md'), 'w', encoding='utf-8') as fh:
        fh.write(CODE_README.format(mods=', '.join(mods), commit10=commit[:10]))


def cmd_convert(a):
    ctx = Ctx(a.work_id, a.addon, a.scratch, a.rev)
    ctx.prepare()
    mod = importlib.import_module(f'fnirs_modal.datasets.{a.work_id}')
    out = mod.convert(ctx)
    commit = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'COMMIT_FULL')).read().strip() \
        if os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'COMMIT_FULL')) else a.commit
    if not commit:
        raise SystemExit('converter commit unknown (snapshot COMMIT_FULL or --commit)')
    gb = text.generated_by(commit, out['modalities'])
    copy_code(ctx, out['modalities'], commit)
    files = sorted(os.path.relpath(os.path.join(dp, f), ctx.tree) for dp, _, fs in os.walk(ctx.tree) for f in fs)
    ctx.report.update(modalities=out['modalities'], files_added=len(files),
                      bytes_added=sum(os.path.getsize(os.path.join(ctx.tree, f)) for f in files),
                      subjects=sorted({f.split('/')[0] for f in files if f.startswith('sub-')}),
                      generated_by=gb, proposed_name=out.get('proposed_name'))
    for name, content in (('README_SECTION.md', out['readme_section']), ('CHANGES.txt', out['changes'])):
        if text.scan_dates(content):
            raise SystemExit(f'{name} holds a date-like string; rewrite it')
        open(os.path.join(a.addon, name), 'w', encoding='utf-8').write(content.rstrip('\n') + '\n')
    json.dump(out.get('readme_replace', []), open(os.path.join(a.addon, 'readme_replace.json'), 'w'), indent=1)
    json.dump(gb, open(os.path.join(a.addon, 'generatedby.json'), 'w'), indent=1)
    json.dump(ctx.report, open(os.path.join(a.addon, 'report.json'), 'w'), indent=1, default=str)
    shutil.rmtree(ctx.scratch, ignore_errors=True)
    print('MODAL_CONVERT_OK', json.dumps({k: ctx.report[k] for k in ('work_id', 'nm', 'base_rev', 'files_added',
                                                                      'bytes_added', 'modalities')}))


def cmd_assemble(a):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from fnirs_bids.enrich import annex_ext
    T = f'{R6}/work/{a.work_id}/bids'
    rev = subprocess.run(['git', '-C', T, 'rev-parse', a.rev], check=True, capture_output=True, text=True).stdout.strip()
    st = basetree.materialise(T, rev, a.out)
    bad = basetree.check_keys_reproducible(a.out, st['keys'], annex_ext)
    if bad:
        raise SystemExit(f'base keys not reproducible by corr_commit.py: {bad[:5]}')
    base_paths = {r[3] for r in basetree.ls_tree(T, rev) if r[1] == 'blob'}
    add = os.path.join(a.addon, 'tree')
    n = 0
    for dp, _, fs in os.walk(add):
        for f in fs:
            rel = os.path.relpath(os.path.join(dp, f), add)
            dst = os.path.join(a.out, rel)
            if os.path.exists(dst) or rel in base_paths:
                raise SystemExit(f'added path already in the base tree: {rel}')
            if any(part.startswith('.') for part in rel.split('/')):
                raise SystemExit(f'dot path in the addon (corr_commit.py would drop it): {rel}')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.link(os.path.join(dp, f), dst)
            n += 1
    rd = open(os.path.join(a.out, 'README'), encoding='utf-8').read()
    sec = open(os.path.join(a.addon, 'README_SECTION.md'), encoding='utf-8').read()
    rep = [tuple(x) for x in json.load(open(os.path.join(a.addon, 'readme_replace.json')))]
    rd = text.apply_readme(rd, sec, rep)
    os.remove(os.path.join(a.out, 'README'))
    open(os.path.join(a.out, 'README'), 'w', encoding='utf-8').write(rd)
    ddp = os.path.join(a.out, 'dataset_description.json')
    dd = json.load(open(ddp))
    dd = text.add_generated_by(dd, json.load(open(os.path.join(a.addon, 'generatedby.json'))))
    os.remove(ddp)
    open(ddp, 'w', encoding='utf-8').write(text.dumps(dd))
    # frozen checks: README and dataset_description change only as intended; corr_commit.py removes nothing
    text.verify_readme(basetree.cut_readme(git_show(T, rev, 'README') or ''), rd, sec, rep)
    text.verify_dd(json.loads(git_show(T, rev, 'dataset_description.json')), json.load(open(ddp)))
    nset = set()
    for dp, _, fs in os.walk(a.out):
        for f in fs:
            if not f.startswith('.'):
                nset.add(os.path.relpath(os.path.join(dp, f), a.out))
    removed = sorted(p for p in base_paths if p not in nset and not p.startswith(('sourcedata/', '.nemar/', '.github/'))
                     and p not in ('.bidsignore', '.gitignore', '.gitattributes', 'CHANGES')
                     and not (p.startswith('code/') and not p.startswith('code/summary')))
    if removed:
        raise SystemExit(f'corr_commit.py would remove {len(removed)} base paths, e.g. {removed[:3]}')
    res = {'work_id': a.work_id, 'base_rev': rev, 'added': n, 'base_linked': st['linked_annexed'],
           'base_blobs': st['written_blobs'], 'readme_cut': st['readme_cut'],
           'skipped_code_without_object': len(st['skipped_code_without_object']), 'frozen_checks': 'OK',
           'would_remove': 0}
    json.dump(res, open(os.path.join(os.path.dirname(a.out.rstrip('/')), os.path.basename(a.out.rstrip('/')) + '.assemble.json'), 'w'), indent=1)
    print('MODAL_ASSEMBLE_OK', json.dumps(res))


def cmd_check(a):
    from . import verify
    res = verify.check_tree(a.tree, json.load(open(os.path.join(a.addon, 'report.json'))))
    json.dump(res, open(a.out, 'w'), indent=1, default=str)
    print('MODAL_CHECK', res['verdict'], json.dumps({k: res[k] for k in res if k not in ('files',)}, default=str)[:1500])
    return 0 if res['verdict'] == 'OK' else 3


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    c = sp.add_parser('convert')
    c.add_argument('--work-id', required=True)
    c.add_argument('--addon', required=True)
    c.add_argument('--scratch')
    c.add_argument('--rev', default='origin/main')
    c.add_argument('--commit')
    s = sp.add_parser('assemble')
    s.add_argument('--work-id', required=True)
    s.add_argument('--addon', required=True)
    s.add_argument('--out', required=True)
    s.add_argument('--rev', default='origin/main')
    k = sp.add_parser('check')
    k.add_argument('--work-id', required=True)
    k.add_argument('--tree', required=True)
    k.add_argument('--addon', required=True)
    k.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    return {'convert': cmd_convert, 'assemble': cmd_assemble, 'check': cmd_check}[a.cmd](a) or 0


if __name__ == '__main__':
    sys.exit(main())
