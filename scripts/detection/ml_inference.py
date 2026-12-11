from pathlib import Path

import joblib
import numpy as np
import pandas as pd


MODEL_PATH = Path(
    "models/ml/one_class_svm_v2.joblib"
)

FEATURES = [
    "total_attempts",
    "failed_attempts",
    "successful_attempts",
    "failure_ratio",
    "unique_users",
    "failed_users",
    "max_failures_per_user"
]


class MLInference:

    def __init__(self, model_path=MODEL_PATH):

        self.model_path = Path(model_path)

        if not self.model_path.is_file():
            raise FileNotFoundError(self.model_path)

        artifact = joblib.load(self.model_path)

        self.model = artifact["model"]
        self.algorithm = artifact["model_name"]
        self.version = artifact["version"]
        self.threshold = float(artifact["threshold"])
        self.features = artifact["features"]

        if self.features != FEATURES:
            raise ValueError("Features incompatibles")

        if self.algorithm != "one_class_svm":
            raise ValueError("Algorithme incompatible")

        if self.version != "v2":
            raise ValueError("Version incompatible")

        if not np.isfinite(self.threshold):
            raise ValueError("Seuil invalide")

    def predict(self, observations):

        missing = [
            feature for feature in self.features
            if feature not in observations.columns
        ]

        if missing:
            raise ValueError(
                f"Features manquantes : {missing}"
            )

        X = observations[self.features].apply(
            pd.to_numeric,
            errors="raise"
        )

        if not np.isfinite(X.to_numpy()).all():
            raise ValueError(
                "Valeurs manquantes ou non finies"
            )

        if X.empty:
            return pd.DataFrame(
                columns=["ml_score", "ml_prediction"],
                index=X.index
            )

        scores = -self.model.score_samples(X)

        if not np.isfinite(scores).all():
            raise ValueError("Scores invalides")

        predictions = (
            scores >= self.threshold
        ).astype(int)

        return pd.DataFrame({
            "ml_score": scores,
            "ml_prediction": predictions
        }, index=observations.index)

    def get_metadata(self):

        return {
            "algorithm": self.algorithm,
            "model_version": self.version,
            "threshold": self.threshold,
            "features": self.features,
            "trained": True,
            "model_size_kb": round(
                self.model_path.stat().st_size / 1024,
                2
            )
        }
