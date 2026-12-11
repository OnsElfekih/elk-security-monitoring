import argparse
import logging
import os
import time

from datetime import datetime, timezone

import pandas as pd

from pymongo import MongoClient

from es_reader import ElasticsearchReader
from ml_inference import MLInference
from hybrid_detector import detect
from alert_builder import build_alerts
from alert_repository import AlertRepository


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("detection-worker")

STATE_ID = "hybrid-worker"


def utc_now():
    return datetime.now(timezone.utc)


def run_detection(db, engine, mode, interval):

    started = time.perf_counter()

    state = db["detection_state"]

    state.update_one(
        {"_id": STATE_ID},
        {"$set": {
            "status": "running",
            "mode": mode,
            "interval_seconds": interval,
            "last_attempt_at": utc_now()
        }},
        upsert=True
    )

    try:

        reader = ElasticsearchReader()

        try:
            events, statistics = reader.read_all()
        finally:
            reader.close()

        # Exclure les fenetres encore ouvertes
        cutoff = (
            pd.Timestamp.now(tz="UTC")
            - pd.Timedelta(seconds=60)
        ).floor("5min")

        pending = int(
            (events["timestamp"] >= cutoff).sum()
        )

        events = events[
            events["timestamp"] < cutoff
        ].copy()

        detections = detect(events, engine)

        alerts = build_alerts(
            events, detections, engine
        )

        repository = AlertRepository(
            db["alerts"]
        )

        repository.create_indexes()

        storage = repository.save_alerts(alerts)

        summary = {
            "documents_read": sum(
                s["documents"] for s in statistics
            ),
            "events_rejected": sum(
                s["rejected"] for s in statistics
            ),
            "events_pending": pending,
            "events_analyzed": len(events),
            "windows_analyzed": len(detections),
            "r01_count": int(detections["r01"].sum()),
            "r02_count": int(detections["r02"].sum()),
            "ml_anomalies": int(
                detections["ml_prediction"].sum()
            ),
            "hybrid_alerts": len(alerts),
            "inserted": storage["inserted"],
            "existing": storage["existing"],
            "duration_seconds": round(
                time.perf_counter() - started, 3
            )
        }

        state.update_one(
            {"_id": STATE_ID},
            {"$set": {
                "status": "success",
                "last_success_at": utc_now(),
                "window_cutoff": cutoff.to_pydatetime(),
                "model": engine.get_metadata(),
                "summary": summary,
                "last_error": None
            }},
            upsert=True
        )

        logger.info("Detection terminee")

        for key, value in summary.items():
            logger.info("%s : %s", key, value)

        return summary

    except Exception as error:

        try:
            state.update_one(
                {"_id": STATE_ID},
                {"$set": {
                    "status": "error",
                    "last_error_at": utc_now(),
                    "last_error": str(error)[:500]
                }},
                upsert=True
            )
        except Exception:
            logger.exception(
                "Impossible d'enregistrer l'erreur"
            )

        raise


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--once",
        action="store_true"
    )

    parser.add_argument(
        "--interval",
        type=int,
        default=120
    )

    args = parser.parse_args()

    if args.interval < 30:
        parser.error("Intervalle minimum : 30 secondes")

    client = MongoClient(
        os.environ["MONGO_URI"],
        serverSelectionTimeoutMS=5000,
        tz_aware=True
    )

    try:

        client.admin.command("ping")

        db = client.get_default_database()

        engine = MLInference()

        logger.info(
            "Modele charge : %s",
            engine.get_metadata()
        )

        while True:

            try:
                run_detection(
                    db,
                    engine,
                    mode="once" if args.once else "periodic",
                    interval=args.interval
                )

            except Exception:

                logger.exception("Echec de detection")

                if args.once:
                    raise

            if args.once:
                break

            logger.info(
                "Prochaine execution dans %s secondes",
                args.interval
            )

            time.sleep(args.interval)

    finally:

        client.close()


if __name__ == "__main__":
    main()
