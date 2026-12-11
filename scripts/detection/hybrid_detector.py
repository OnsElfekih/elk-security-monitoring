import pandas as pd

from live_features import (
    build_live_features,
    KEYS
)

from ml_inference import MLInference

from kan59_rules import (
    detect_brute_force,
    detect_password_spraying
)


def apply_business_rules(events):

    events = events.copy()

    events["window_start"] = (
        events["timestamp"].dt.floor("5min")
    )

    r01_ids = set()
    r02_ids = set()

    for source, group in events.groupby("source"):

        records = []

        for row in group.to_dict("records"):

            records.append({
                "event_id": row["event_id"],
                "@timestamp": row["timestamp"].isoformat(),
                "source_ip": row["source_ip"],
                "username": row["username"],
                "service": row["service"],
                "status": row["status"]
            })

        r01_ids.update(
            (source, event_id)
            for event_id in detect_brute_force(records)
        )

        r02_ids.update(
            (source, event_id)
            for event_id in detect_password_spraying(records)
        )

    events["r01"] = [
        int((source, event_id) in r01_ids)
        for source, event_id in zip(
            events["source"],
            events["event_id"]
        )
    ]

    events["r02"] = [
        int((source, event_id) in r02_ids)
        for source, event_id in zip(
            events["source"],
            events["event_id"]
        )
    ]

    return (
        events.groupby(KEYS)[["r01", "r02"]]
        .max()
        .reset_index()
    )


def detect(events, engine):

    features = build_live_features(events)

    if features.empty:

        return features.assign(
            r01=pd.Series(dtype=int),
            r02=pd.Series(dtype=int),
            rules_prediction=pd.Series(dtype=int),
            ml_score=pd.Series(dtype=float),
            ml_prediction=pd.Series(dtype=int),
            hybrid_prediction=pd.Series(dtype=int),
            detection_origin=pd.Series(dtype=str),
            detected_rules=pd.Series(dtype=object)
        )

    rules = apply_business_rules(events)

    result = features.merge(
        rules,
        on=KEYS,
        how="left",
        validate="one_to_one"
    )

    assert not result[
        ["r01", "r02"]
    ].isna().any().any()

    predictions = engine.predict(result)

    result = result.join(predictions)

    result["rules_prediction"] = (
        (result["r01"] == 1)
        | (result["r02"] == 1)
    ).astype(int)

    result["hybrid_prediction"] = (
        (result["rules_prediction"] == 1)
        | (result["ml_prediction"] == 1)
    ).astype(int)

    origins = {
        (0, 0): "none",
        (1, 0): "rules",
        (0, 1): "ml",
        (1, 1): "hybrid"
    }

    result["detection_origin"] = [
        origins[(rule, ml)]
        for rule, ml in zip(
            result["rules_prediction"],
            result["ml_prediction"]
        )
    ]

    result["detected_rules"] = [

        [
            name
            for name, detected in [
                ("R01", r01),
                ("R02", r02),
                ("ML", ml)
            ]
            if detected == 1
        ]

        for r01, r02, ml in zip(
            result["r01"],
            result["r02"],
            result["ml_prediction"]
        )
    ]

    return result


def main():

    from es_reader import ElasticsearchReader

    reader = ElasticsearchReader()

    try:
        events, statistics = reader.read_all()
    finally:
        reader.close()

    engine = MLInference()

    result = detect(events, engine)

    alerts = result[
        result["hybrid_prediction"] == 1
    ].copy()

    print("===== MOTEUR HYBRIDE =====")

    print("Evenements :", len(events))
    print("Fenetres :", len(result))

    print("\n===== DETECTIONS =====")

    print("R01 :", result["r01"].sum())
    print("R02 :", result["r02"].sum())

    print(
        "Regles metier :",
        result["rules_prediction"].sum()
    )

    print(
        "Machine Learning :",
        result["ml_prediction"].sum()
    )

    print("Total hybride :", len(alerts))

    print(
        "Normales :",
        len(result) - len(alerts)
    )

    print("\n===== ORIGINE DES ALERTES =====")

    print(
        alerts["detection_origin"].value_counts()
    )

    print("\n===== ALERTES PAR SOURCE =====")

    print(
        alerts.groupby(
            ["source", "detection_origin"]
        ).size()
    )

    print("\n===== APERCU DES ALERTES =====")

    columns = [
        "source",
        "source_ip",
        "window_start",
        "failed_attempts",
        "detected_rules",
        "ml_score",
        "detection_origin"
    ]

    print(
        alerts[columns]
        .head(15)
        .to_string(index=False)
    )

    print("\nDetection hybride terminee")
    print("Aucune ecriture Elasticsearch")
    print("Aucune ecriture MongoDB")


if __name__ == "__main__":
    main()
