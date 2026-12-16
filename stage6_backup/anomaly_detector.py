
import numpy as np
from sklearn.ensemble import IsolationForest


def detect_anomalies(response_times: list[float]):
    if len(response_times) < 20:
        raise ValueError(
            "At least 20 metric records are required."
        )

    data = np.array(response_times).reshape(-1, 1)

    model = IsolationForest(
        n_estimators=100,
        contamination=0.10,
        random_state=42
    )

    predictions = model.fit_predict(data)

    return [
        prediction == -1
        for prediction in predictions
    ]
