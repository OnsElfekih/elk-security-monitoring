from datetime import datetime, timezone


DETECTION_FIELDS = [
    "id",
    "source",
    "source_ip",
    "timestamp",
    "window_end",
    "username",
    "usernames",
    "rule",
    "detected_rules",
    "detection_origin",
    "score",
    "threshold",
    "algorithm",
    "model_version",
    "r01",
    "r02",
    "ml_detected",
    "features",
    "event_ids",
    "event_count"
]


class AlertRepository:

    def __init__(self, collection):

        self.collection = collection

    def create_indexes(self):

        self.collection.create_index(
            [("timestamp", -1)]
        )

        self.collection.create_index(
            [("status", 1), ("timestamp", -1)]
        )

        self.collection.create_index("source_ip")

        self.collection.create_index("detected_rules")

        self.collection.create_index("source")

    def save_alerts(self, alerts):

        alerts = list(alerts)

        ids = [alert["id"] for alert in alerts]

        if len(ids) != len(set(ids)):
            raise ValueError("Alertes dupliquees")

        now = datetime.now(timezone.utc)

        documents = [
            {
                field: alert[field]
                for field in DETECTION_FIELDS
            }
            for alert in alerts
        ]

        statistics = {
            "processed": len(alerts),
            "inserted": 0,
            "existing": 0
        }

        for document in documents:

            result = self.collection.update_one(

                {"_id": document["id"]},

                {
                    "$set": {
                        **document,
                        "last_seen_at": now
                    },

                    "$setOnInsert": {
                        "status": "open",
                        "created_at": now,
                        "comments": [],
                        "acknowledged_at": None,
                        "resolved_at": None
                    }
                },

                upsert=True
            )

            if result.upserted_id is not None:

                statistics["inserted"] += 1

            else:

                statistics["existing"] += 1

        return statistics
