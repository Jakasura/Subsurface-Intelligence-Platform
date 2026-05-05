from sklearn.base import BaseEstimator, TransformerMixin
import pandas as pd

class InterpolationTransformer(BaseEstimator, TransformerMixin):

    def __init__(self, max_gap=10, method="linear"):
        self.max_gap = max_gap
        self.method = method

    def fit(self, X, y=None):
        return self

    def transform(self, X):

        if not isinstance(X, pd.DataFrame):
            X = pd.DataFrame(X)

        X = X.copy()

        try:
            X = X.interpolate(
                method=self.method,
                limit=self.max_gap,
                limit_direction="both"
            )

        except Exception:
            # fallback aman
            X = X.interpolate(
                method="linear",
                limit=self.max_gap,
                limit_direction="both"
            )

        return X