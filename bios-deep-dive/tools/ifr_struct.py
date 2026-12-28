"""Dump IFR opcode/scope structure of a Setup table HII form package."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent

NAMES = {
    0x01: 'FORM', 0x02: 'SUBTITLE', 0x03: 'TEXT', 0x04: 'IMAGE', 0x05: 'ONE_OF', 0x06: 'CHECKBOX',
    0x07: 'NUMERIC', 0x08: 'PASSWORD', 0x09: 'ONE_OF_OPTION', 0x0A: 'SUPPRESS_IF', 0x0B: 'LOCKED',
    0x0C: 'ACTION', 0x0D: 'RESET_BUTTON', 0x0E: 'FORM_SET', 0x0F: 'REF', 0x10: 'NO_SUBMIT_IF',
    0x11: 'INCONSISTENT_IF', 0x12: 'EQ_ID_VAL', 0x13: 'EQ_ID_ID', 0x14: 'EQ_ID_VAL_LIST',
    0x15: 'AND', 0x16: 'OR', 0x17: 'NOT', 0x18: 'INHIBIT_IF', 0x19: 'GRAY_OUT_IF', 0x1A: 'MATCH',
    0x1B: 'GET', 0x1C: 'SET', 0x1D: 'READ', 0x1E: 'WRITE', 0x1F: 'EQUAL', 0x20: 'GREATER_THAN',
    0x21: 'GREATER_EQUAL', 0x22: 'LESS_THAN', 0x23: 'LESS_EQUAL', 0x24: 'BITWISE_AND', 0x25: 'BITWISE_OR',
    0x26: 'BITWISE_NOT', 0x27: 'SHIFT_LEFT', 0x28: 'SHIFT_RIGHT', 0x29: 'END', 0x2A: 'MATCH2',
    0x2B: 'QUESTION_REF1', 0x2C: 'QUESTION_REF2', 0x2D: 'QUESTION_REF3', 0x2E: 'QUESTION_REF4',
    0x2F: 'RULE_REF', 0x30: 'SECURITY', 0x3B: 'WARNING_IF', 0x46: 'OP46',
}


def parse(data):
    """Parse all packages in an IFR blob (starting at first form package)."""
    pkgs = []
    i = 0
    while i + 4 <= len(data):
        n = int.from_bytes(data[i:i+3], 'little')
        if n < 4 or i + n > len(data):
            break
        t = data[i+3]
        pkgs.append((i, n, t))
        i += n
    return pkgs


def walk(ifr):
    """Yield opcode records for the whole IFR blob: (off, op, len, scope, depth, fid)."""
    pkgs = parse(ifr)
    out = []
    for (base, n, t) in pkgs:
        if t != 2:
            continue
        p = base + 4
        end = base + n
        stack = []
        fid = None
        while p < end:
            op = ifr[p]
            ln = ifr[p+1] & 0x7f
            if ln < 2 or p + ln > end:
                out.append(dict(off=p, op=op, ln=ln, bad=True, depth=len(stack), fid=fid))
                break
            r = ifr[p:p+ln]
            if op == 1:
                fid = int.from_bytes(r[2:4], 'little')
            rec = dict(off=p, op=op, ln=ln, scope=bool(r[1] & 0x80), depth=len(stack), fid=fid, raw=r)
            out.append(rec)
            if op == 0x29:
                if stack:
                    stack.pop()
                else:
                    rec['underflow'] = True
            elif r[1] & 0x80:
                stack.append((op, p))
            p += ln
        out.append(dict(off=end, op=-1, ln=0, depth=len(stack), fid=fid, pkgend=True))
    return out


def fmt(rec, ifr):
    if rec['op'] == -1:
        return f"  -- package end depth={rec['depth']} fid={rec['fid']}"
    op = rec['op']
    name = NAMES.get(op, f'OP{op:02x}')
    extra = ''
    r = rec.get('raw', b'')
    if op in (0x01,):
        extra = f' fid={rec["fid"]}'
    if op in (0x03, 0x02):
        sid = int.from_bytes(r[2:4], 'little')
        extra = f' sid={sid}'
    if op in (0x05, 0x06, 0x07, 0x08, 0x0C, 0x0F):
        qid = int.from_bytes(r[2:4], 'little')
        extra = f' qid=0x{qid:04x}'
    return f"{rec['off']:#07x} d={rec['depth']:2d} op={op:#04x} {name:<14} ln={rec['ln']:3d}{' S' if rec.get('scope') else '  '}{extra}  {r[:24].hex()}{' UNDERFLOW' if rec.get('underflow') else ''}"


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'orig'
    lo = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0
    hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else 1 << 30
    data = (HERE / f'_ifr_{which}.bin').read_bytes()
    recs = walk(data)
    print('packages', [(hex(a), n, t) for a, n, t in parse(data)])
    # depth / form summary
    from collections import Counter
    print('records', len(recs), 'underflows', sum(1 for r in recs if r.get('underflow')), 'bad', sum(1 for r in recs if r.get('bad')))
    for r in recs:
        if lo <= r['off'] <= hi:
            print(fmt(r, data))
