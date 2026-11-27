"""Materialise the committed tree of a deposit (e.g. origin/main) as plain files: the base of a complemented tree.

corr_commit.py (lane 9) writes EVERY file of the new tree and removes base paths that the new tree lacks, so the new tree must
hold the whole deposit. This module rebuilds it from git without a checkout:
- annexed files (git-annex pointer files or annex symlinks) become hardlinks to the deposit's local annex object
  (inode and size checked), so no data is copied and corr_commit.py finds the same SHA256E key again;
- plain blobs are written byte for byte;
- paths corr_commit.py keeps from the base anyway are skipped: sourcedata/**, .nemar/**, .github/** and code/** except
  code/summary* (corr_commit.py removes code/summary* when the new tree lacks it, so those are written). The enrich lane's
  code/ (conversion code, review reports) passed its own gates; leaving it out of the new tree keeps the correction
  pre-gates (deno, datescan, fnirs privacy) on the BIDS content and on the files this lane adds;
- the README is cut before the enrich section ('## Source data, code and quality checks ...'), which corr_commit.py
  re-appends from the base README (otherwise it would appear twice).
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess

ENRICH_RX = re.compile(r'^## Source data, code and quality checks', re.M)
SKIP_PREFIX = ('sourcedata/', '.nemar/', '.github/')
HD = '0123456789zqjxkmvwgpfZQJXKMVWGPF'


class MissingObject(RuntimeError):
    pass


def hashdirmixed(key: str) -> str:
    """git-annex hashDirMixed (same algorithm as fnirs_bids.enrich.hashdirmixed)."""
    d = hashlib.md5(key.encode()).digest()
    out = ''
    for i in range(0, 16, 4):
        w = d[i] | (d[i + 1] << 8) | (d[i + 2] << 16) | (d[i + 3] << 24)
        cs = [HD[(w >> (6 * x)) & 31] for x in range(8)]
        out += ''.join(cs[j + 1] + cs[j] for j in range(0, 8, 2))[:6]
    return out[:2] + '/' + out[2:4]


def object_path(tree: str, key: str) -> str:
    return os.path.join(tree, '.git', 'annex', 'objects', hashdirmixed(key), key, key)


def ls_tree(tree: str, rev: str):
    out = subprocess.run(['git', '-C', tree, 'ls-tree', '-r', '-z', rev], check=True, capture_output=True).stdout
    rows = []
    for ent in out.decode('utf-8', 'surrogateescape').split('\0'):
        if not ent:
            continue
        meta, path = ent.split('\t', 1)
        mode, typ, sha = meta.split()
        rows.append((mode, typ, sha, path))
    return rows


def cat_blobs(tree: str, shas):
    """Read many blobs with one `git cat-file --batch`; returns {sha: bytes}."""
    shas = list(dict.fromkeys(shas))
    if not shas:
        return {}
    p = subprocess.run(['git', '-C', tree, 'cat-file', '--batch'], input=''.join(s + '\n' for s in shas).encode(),
                       check=True, capture_output=True).stdout
    res, i = {}, 0
    for s in shas:
        j = p.index(b'\n', i)
        hdr = p[i:j].split()
        if len(hdr) != 3:
            raise RuntimeError(f'cat-file: unexpected header for {s}: {hdr!r}')
        size = int(hdr[2])
        res[s] = p[j + 1:j + 1 + size]
        i = j + 1 + size + 1
    return res


def annex_key_of(mode: str, body: bytes):
    if mode == '120000':
        t = body.decode('utf-8', 'surrogateescape')
        return os.path.basename(t) if '/annex/objects/' in t else None
    if body.startswith(b'/annex/objects/') and len(body) < 1024:
        return body.decode().strip().split('/')[-1]
    return None


def cut_readme(text: str) -> str:
    m = ENRICH_RX.search(text)
    return (text[:m.start()].rstrip('\n') + '\n') if m else text


def skipped(path: str, skip_prefix=SKIP_PREFIX, keep_code=False) -> bool:
    if path.startswith(skip_prefix):
        return True
    return (not keep_code) and path.startswith('code/') and not path.startswith('code/summary')


def materialise(tree: str, rev: str, out: str, skip_prefix=SKIP_PREFIX, keep_code=False) -> dict:
    """Write the tree of <rev> into the new directory <out>. Returns statistics and the base keys of annexed paths."""
    if os.path.exists(out) and os.listdir(out):
        raise FileExistsError(f'{out} exists and is not empty')
    os.makedirs(out, exist_ok=True)
    rows = [r for r in ls_tree(tree, rev) if r[1] == 'blob']
    blobs = cat_blobs(tree, [r[2] for r in rows])
    st = {'rev': rev, 'paths': len(rows), 'written_blobs': 0, 'linked_annexed': 0, 'skipped_prefix': 0,
          'skipped_code_without_object': [], 'readme_cut': False, 'keys': {}}
    for mode, _, sha, path in rows:
        if skipped(path, skip_prefix, keep_code):
            st['skipped_prefix'] += 1
            continue
        body = blobs[sha]
        key = annex_key_of(mode, body)
        dst = os.path.join(out, path)
        os.makedirs(os.path.dirname(dst) or out, exist_ok=True)
        if key:
            obj = object_path(tree, key)
            if not os.path.exists(obj):
                if path.startswith('code/') and not path.startswith('code/summary'):
                    st['skipped_code_without_object'].append(path)
                    continue
                raise MissingObject(f'no local annex object for {path}')
            os.link(obj, dst)
            a, b = os.stat(obj), os.stat(dst)
            if (a.st_ino, a.st_size) != (b.st_ino, b.st_size):
                raise RuntimeError(f'hardlink check failed for {path}')
            m = re.match(r'^[A-Z0-9]+-s(\d+)--', key)
            if m and int(m.group(1)) != b.st_size:
                raise RuntimeError(f'size in key differs from object size for {path}')
            st['keys'][path] = key
            st['linked_annexed'] += 1
        else:
            if path == 'README':
                txt = body.decode('utf-8')
                cut = cut_readme(txt)
                st['readme_cut'] = cut != txt
                body = cut.encode('utf-8')
            with open(dst, 'wb') as fh:
                fh.write(body)
            st['written_blobs'] += 1
    return st


def check_keys_reproducible(out: str, keys: dict, annex_ext) -> list:
    """Paths whose base key would not be recomputed by corr_commit.py (extension or size differ). Must be empty."""
    bad = []
    for path, key in keys.items():
        m = re.match(r'^SHA256E-s(\d+)--[0-9a-f]{64}(.*)$', key)
        if not m:
            bad.append((path, 'not a SHA256E key'))
            continue
        if m.group(2) != annex_ext(path):
            bad.append((path, 'extension'))
        elif int(m.group(1)) != os.path.getsize(os.path.join(out, path)):
            bad.append((path, 'size'))
    return bad
