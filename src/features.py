import numpy as np, pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

NUM = ['sched_hour', 'dow', 'distance', 'vuelos_hora_origen', 'vuelos_dia_origen',
       'tasa_retraso_previa_origen', 'tasa_retraso_previa_nyc',
       'wind_speed', 'visib', 'precip', 'temp', 'humid', 'pressure', 'plane_age', 'seats']
CAT = ['carrier', 'origin', 'dest']           # -> tasa histórica (target encoding) ajustada SOLO en train
FEATS = NUM + CAT

class TargetRate(BaseEstimator, TransformerMixin):
    """Reemplaza cada categoría por su tasa de retraso en TRAIN (suavizada hacia la media global)."""
    def __init__(self, cols, m=200): self.cols, self.m = cols, m
    def fit(self, X, y):
        y = np.asarray(y); self.g_ = y.mean(); self.maps_ = {}
        for c in self.cols:
            s = pd.DataFrame({'c': X[c].values, 'y': y}).groupby('c')['y'].agg(['sum', 'count'])
            self.maps_[c] = ((s['sum'] + self.m * self.g_) / (s['count'] + self.m)).to_dict()
        return self
    def transform(self, X):
        X = X.copy()
        for c in self.cols:
            X[c] = X[c].map(self.maps_[c]).astype(float).fillna(self.g_)
        return X[FEATS].astype(float)

