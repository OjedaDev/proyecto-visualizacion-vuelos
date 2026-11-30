"""Lector mínimo de archivos .rda (serialización XDR de R) -> pandas.DataFrame."""
import lzma, struct, sys
import numpy as np, pandas as pd

NILVALUE, REFSXP = 254, 255
R_NA_INT = -2147483648

class Reader:
    def __init__(self, b):
        self.b, self.p, self.refs = b, 0, []
    def i(self):
        v = struct.unpack_from('>i', self.b, self.p)[0]; self.p += 4; return v
    def raw(self, n):
        v = self.b[self.p:self.p+n]; self.p += n; return v
    def item(self):
        flags = self.i()
        t = flags & 0xFF
        has_attr = bool(flags & (1 << 9)); has_tag = bool(flags & (1 << 10))
        if t == NILVALUE or t in (242, 251, 253):  # nil / emptyenv / globalenv
            return None
        if t == REFSXP:
            return self.refs[(flags >> 8) - 1]
        if t == 1:  # SYMSXP
            s = self.item(); self.refs.append(s); return s
        if t == 9:  # CHARSXP
            n = self.i()
            return None if n == -1 else self.raw(n).decode('utf-8', 'replace')
        if t in (2, 6):  # LISTSXP pairlist
            out = {}
            attr = self.item() if has_attr else None
            tag = self.item() if has_tag else None
            car = self.item(); cdr = self.item()
            out[tag] = car
            if isinstance(cdr, dict): out.update(cdr)
            return out
        if t in (10, 13, 14, 16, 19):
            n = self.i()
            if t == 10 or t == 13:
                v = np.frombuffer(self.raw(4*n), '>i4').astype('float64')
                v[v == R_NA_INT] = np.nan
            elif t == 14:
                v = np.frombuffer(self.raw(8*n), '>f8').astype('float64')
            elif t == 16:
                v = np.array([self.item() for _ in range(n)], dtype=object)
            else:
                v = [self.item() for _ in range(n)]
            attr = self.item() if has_attr else None
            return {'__v': v, '__a': attr or {}, '__t': t}
        raise ValueError(f'tipo no soportado {t}')

def load(path):
    b = lzma.decompress(open(path, 'rb').read())
    assert b[:5] in (b'RDX2\n', b'RDX3\n')
    r = Reader(b[5:]); r.raw(2)  # 'X\n'
    ver = r.i(); r.i(); r.i()
    if ver == 3:
        n = r.i(); r.raw(n)
    top = r.item()
    out = {}
    for name, obj in top.items():
        names = obj['__a']['names']['__v']
        cols = {}
        for nm, col in zip(names, obj['__v']):
            v = col['__v']
            cls = col['__a'].get('class')
            if cls is not None and 'POSIXct' in list(cls['__v']):
                v = pd.to_datetime(v, unit='s', utc=True)
            cols[nm] = v
        out[name] = pd.DataFrame(cols)
    return out

if __name__ == '__main__':
    for k, df in load(sys.argv[1]).items():
        print(k, df.shape); print(df.head()); print(df.dtypes)
