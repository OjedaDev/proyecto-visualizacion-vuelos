"""TreeSHAP exacto (path-dependent, Lundberg et al. 2018, Algoritmo 2) para
HistGradientBoostingClassifier de scikit-learn. Explica la salida en log-odds.
Se verifica la propiedad de aditividad: base + sum(SHAP) == decision_function."""
import numpy as np


def _tree_arrays(pred):
    n = pred.nodes
    return dict(feat=n['feature_idx'].astype(int), thr=n['num_threshold'].astype(float),
                left=n['left'].astype(int), right=n['right'].astype(int),
                leaf=n['is_leaf'].astype(bool), value=n['value'].astype(float),
                cover=n['count'].astype(float), miss_left=n['missing_go_to_left'].astype(bool))


def _expected(t, node=0):
    if t['leaf'][node]:
        return t['value'][node]
    l, r = t['left'][node], t['right'][node]
    c = t['cover'][node]
    return (t['cover'][l] * _expected(t, l) + t['cover'][r] * _expected(t, r)) / c


def _tree_shap(t, x, phi):
    feat, thr, left, right, leaf, value, cover, ml = (t[k] for k in
        ('feat', 'thr', 'left', 'right', 'leaf', 'value', 'cover', 'miss_left'))

    def extend(m, pz, po, pi):
        l = len(m)
        m.append([pi, pz, po, 1.0 if l == 0 else 0.0])
        for i in range(l - 1, -1, -1):
            m[i + 1][3] += po * m[i][3] * (i + 1) / (l + 1)
            m[i][3] = pz * m[i][3] * (l - i) / (l + 1)

    def unwind(m, i):
        l = len(m) - 1
        n = m[l][3]
        po, pz = m[i][2], m[i][1]
        for j in range(l - 1, -1, -1):
            if po != 0:
                tmp = m[j][3]
                m[j][3] = n * (l + 1) / ((j + 1) * po)
                n = tmp - m[j][3] * pz * (l - j) / (l + 1)
            else:
                m[j][3] = (m[j][3] * (l + 1)) / (pz * (l - j))
        for j in range(i, l):
            m[j][0], m[j][1], m[j][2] = m[j + 1][0], m[j + 1][1], m[j + 1][2]
        m.pop()

    def unwound_sum(m, i):
        l = len(m) - 1
        po, pz = m[i][2], m[i][1]
        total, n = 0.0, m[l][3]
        for j in range(l - 1, -1, -1):
            if po != 0:
                tmp = n * (l + 1) / ((j + 1) * po)
                total += tmp
                n = m[j][3] - tmp * pz * ((l - j) / (l + 1))
            else:
                total += (m[j][3] / pz) / ((l - j) / (l + 1))
        return total

    def recurse(j, m, pz, po, pi):
        m = [row[:] for row in m]
        extend(m, pz, po, pi)
        if leaf[j]:
            for i in range(1, len(m)):
                w = unwound_sum(m, i)
                phi[m[i][0]] += w * (m[i][2] - m[i][1]) * value[j]
            return
        f = feat[j]
        xv = x[f]
        go_left = ml[j] if np.isnan(xv) else xv <= thr[j]
        hot, cold = (left[j], right[j]) if go_left else (right[j], left[j])
        iz, io = 1.0, 1.0
        k = next((k for k in range(1, len(m)) if m[k][0] == f), None)
        if k is not None:
            iz, io = m[k][1], m[k][2]
            unwind(m, k)
        recurse(hot, m, iz * cover[hot] / cover[j], io, f)
        recurse(cold, m, iz * cover[cold] / cover[j], 0.0, f)

    recurse(0, [], 1.0, 1.0, -1)


class HGBExplainer:
    def __init__(self, clf):
        self.trees = [_tree_arrays(p[0]) for p in clf._predictors]
        self.base0 = float(np.ravel(clf._baseline_prediction)[0])
        self.expected_value = self.base0 + sum(_expected(t) for t in self.trees)

    def shap_values(self, X):
        X = np.asarray(X, dtype=float)
        out = np.zeros_like(X)
        for r in range(X.shape[0]):
            phi = np.zeros(X.shape[1])
            for t in self.trees:
                _tree_shap(t, X[r], phi)
            out[r] = phi
        return out
