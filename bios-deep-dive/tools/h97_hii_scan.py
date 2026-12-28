#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only H97/UEFI HII topology scanner.

Works on a user-supplied raw 8 MiB firmware image. It never flashes or writes the image.
Only locates the AMI Aptio IV Setup FFS and reports HII packages/languages/IFR/forms plus
whether the optional ReBAR prototype records are present. This is a research/summary tool,
not a complete IFR semantics validator and not a hardware compatibility test.

Python 3.10+, standard library only.
"""
from __future__ import annotations
import argparse, hashlib, lzma, struct, sys
from pathlib import Path
from ifr_struct import walk, parse

MAIN_BASE, MAIN_SIZE = 0x220000, 0x3e0000
SETUP_PREFIX = 'd7079489'


def volumes(d):
    """Enumerate FFS files in valid '_FVH' firmware volumes (simplified generic parser)."""
    for m in __import__('re').finditer(b'_FVH', d):
        a = m.start() - 40
        if a < 0 or a + 56 > len(d):
            continue
        size, = struct.unpack_from('<Q', d, a + 32)
        h, = struct.unpack_from('<H', d, a + 48)
        if not 56 <= h <= size <= len(d) - a or h % 2 or sum(struct.unpack_from('<%dH' % (h // 2), d, a)) % 65536:
            continue
        i = a + ((h + 7) & ~7)
        while i + 24 <= a + size:
            s = int.from_bytes(d[i + 20:i + 23], 'little')
            if s < 24 or i + s > a + size:
                break
            yield i, d[i:i + s]
            i += (s + 7) & ~7


def sections(f):
    i = 24
    while i + 4 <= len(f):
        s = int.from_bytes(f[i:i + 3], 'little'); t = f[i + 3]
        if s < 4 or i + s > len(f):
            break
        yield t, f[i + 4:i + s]
        i += (s + 3) & ~3


def decompress_ffs(f):
    assert len(f) >= 24 and (sum(f[:23]) - f[17]) % 256 == 0 and (sum(f[24:]) + f[17]) % 256 == 0, 'bad FFS checksum'
    c, = [d for t, d in sections(f) if t == 1]  # single LZMA compression section used by Setup
    assert c[4] == 2, 'expected LZMA compression'
    raw = lzma.decompress(c[5:], format=lzma.FORMAT_ALONE)
    assert len(raw) == int.from_bytes(c[:4], 'little')
    return raw


def inner_sections(raw):
    """v20.decompress returns canonical section stream without per-section 4-byte headers."""
    out = []; i = 0
    while i + 4 <= len(raw):
        s = int.from_bytes(raw[i:i + 3], 'little'); t = raw[i + 3]
        if s < 4 or i + s > len(raw):
            break
        out.append((i, t, s, raw[i + 4:i + s])); i += s
    return out


def hii_packages(payload, start=20):
    out = []; i = start
    while i + 4 <= len(payload):
        s = int.from_bytes(payload[i:i + 3], 'little'); t = payload[i + 3]
        if s < 4 or i + s > len(payload):
            break
        out.append((i, t, s, payload[i:i + s])); i += s
    return out, i


def decode_language(h):
    lang = h[46:].split(b'\0', 1)[0]; out = [None]; q = 46 + len(lang) + 1
    while q < len(h) - 1:
        op = h[q]
        if op == 33:
            out.extend([None] * int.from_bytes(h[q + 1:q + 3], 'little')); q += 3; continue
        if op != 20:
            return None, lang
        q += 1; st = q
        while q < len(h) and h[q:q + 2] != b'\0\0':
            q += 2
        try:
            out.append(h[st:q].decode('utf-16le'))
        except UnicodeDecodeError:
            return None, lang
        q += 2
    return out, lang


def scan(path):
    data = Path(path).read_bytes()
    print('input bytes:', len(data)); print('input sha256:', hashlib.sha256(data).hexdigest())
    if len(data) != 0x800000:
        print('NOTE: expected raw 8 MiB image; a CAP/zip wrapper will not parse as raw here.'); return 2
    main = data[MAIN_BASE:MAIN_BASE + MAIN_SIZE]
    files = list(volumes(main)); print('main FV FFS/files:', len(files))
    setup_off, setup = next(((MAIN_BASE + i, f) for i, f in files if f[:4].hex() == SETUP_PREFIX), (None, None))
    if setup is None:
        print('Setup FFS prefix d7079489 not found in expected main FV.'); return 3
    print('Setup raw offset:', hex(setup_off), 'FFS length:', len(setup))
    raw = decompress_ffs(setup); inn = inner_sections(raw)
    print('Setup decompressed sections:', [(hex(o), hex(t), s) for o, t, s, b in inn])
    tab = next(b for o, t, s, b in inn if t == 0x18)
    pk, end = hii_packages(tab)
    print('HII payload length:', len(tab), 'parsed end:', end, 'packages:', len(pk), 'types:', {hex(t): sum(1 for _, tt, _, _ in pk if tt == t) for t in sorted(set(tt for _, tt, _, _ in pk))})
    langs = {}; forms = []
    for off, typ, sz, body in pk:
        if typ == 4:
            arr, lang = decode_language(body)
            if arr is not None:
                langs[lang] = arr
        elif typ == 2:
            forms.append(body)
    print('languages:', [(k.decode('ascii', 'replace'), len(v)) for k, v in langs.items()])
    ifr = b''.join(forms); recs = walk(ifr)
    print('IFR bytes:', len(ifr), 'packages:', len(parse(ifr)), 'raw walk records:', len(recs))
    print('malformed:', sum(bool(r.get('bad') or r.get('underflow')) for r in recs), 'forms:', sum(r['op'] == 1 for r in recs))
    ops = {}
    for r in recs:
        if r['op'] in (0x24, 0x26, 0x05, 0x06, 0x07, 0x09):
            ops[r['op']] = ops.get(r['op'], 0) + 1
    print('selected record counts: VARSTORE(0x24)=%d VARSTORE_EFI(0x26)=%d ONE_OF(0x05)=%d CHECKBOX(0x06)=%d NUMERIC(0x07)=%d OPTIONS(0x09)=%d' % tuple(ops.get(k, 0) for k in (0x24,0x26,0x05,0x06,0x07,0x09)))
    # Report only recognizable form titles, using chs fallback en-US.
    chs = langs.get(b'chs', []); en = langs.get(b'en-US', [])
    def text(sid):
        for arr in (chs, en):
            if sid < len(arr) and arr[sid]: return arr[sid]
        return ''
    wanted = {1030, 1039, 1040, 1063, 1108, 1113}
    for r in recs:
        if r['op'] == 1:
            fid = int.from_bytes(r['raw'][2:4], 'little'); sid = int.from_bytes(r['raw'][4:6], 'little')
            if fid in wanted or (1030 <= fid <= 1038): print('form', fid, 'titleSID', sid, repr(text(sid)))
    # Optional rev1 prototype signature.
    probe = [r for r in recs if r['op'] == 0x05 and len(r['raw']) >= 38 and int.from_bytes(r['raw'][2:4], 'little') == 4100]
    if probe:
        r = probe[0]; qid, vid, off = struct.unpack_from('<HHH', r['raw'], 6)
        print('OPT rev1 probe: ONE_OF promptSID4100 form', r['fid'], 'QID', hex(qid), 'VarStoreId', vid, 'offset', off)
        vs = [v for v in recs if v['op'] == 0x26 and len(v['raw']) >= 26]
        for v in vs:
            print(' VARSTORE_EFI vid', int.from_bytes(v['raw'][2:4], 'little'), 'GUIDbytes_le', v['raw'][4:20].hex(), 'attrs', hex(int.from_bytes(v['raw'][20:24], 'little')), 'size', int.from_bytes(v['raw'][24:26], 'little'), 'name', v['raw'][26:].split(b'\0',1)[0].decode('ascii','replace'))
        choices = [r for r in recs if r['op'] == 0x09 and 4102 <= int.from_bytes(r['raw'][2:4], 'little') <= 4108]
        for c in choices:
            sid = int.from_bytes(c['raw'][2:4], 'little'); print(' option SID', sid, 'value', int.from_bytes(c['raw'][6:14], 'little'), 'label', text(sid))
    else:
        print('No rev1 prototype question (prompt SID4100) found.')
    print('READ-ONLY summary only; HII definition presence does not prove runtime rendering or hardware behavior.')
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('firmware', help='path to a raw 8 MiB firmware image you are authorized to inspect')
    a = ap.parse_args(); sys.exit(scan(a.firmware))

if __name__ == '__main__':
    main()
