import json
import os
import sys
from datetime import datetime, timezone
from uuid import uuid4

from pymongo import MongoClient

from alert_repository import AlertRepository


def load_alerts():

    with open(
        "/tmp/elk_alerts_snapshot.json",
        encoding="utf-8"
    ) as file:

        alerts = json.load(file)

    for alert in alerts:

        for field in ["timestamp", "window_end"]:

            alert[field] = datetime.fromisoformat(
                alert[field]
            )

    return alerts


def run_tests(db, alerts):

    assert len(alerts) >= 2

    collection_name = (
        "alerts_test_" + uuid4().hex
    )

    collection = db.create_collection(
        collection_name
    )

    try:

        repository = AlertRepository(collection)

        repository.create_indexes()

        first = repository.save_alerts(alerts)

        assert first["inserted"] == len(alerts)
        print("TEST 01 - Premiere insertion : OK")

        assert collection.count_documents({}) == len(alerts)
        print("TEST 02 - Nombre de documents : OK")

        assert collection.count_documents(
            {"status": "open"}
        ) == len(alerts)

        print("TEST 03 - Statut initial : OK")

        second = repository.save_alerts(alerts)

        assert second["inserted"] == 0
        assert second["existing"] == len(alerts)

        print("TEST 04 - Deuxieme execution : OK")

        assert collection.count_documents({}) == len(alerts)

        print("TEST 05 - Aucun doublon : OK")

        first_id = alerts[0]["id"]
        second_id = alerts[1]["id"]

        original = collection.find_one(
            {"_id": first_id}
        )

        assert original["id"] == first_id

        print("TEST 06 - Identifiant MongoDB : OK")

        collection.update_one(
            {"_id": first_id},
            {"$set": {
                "status": "acknowledged",
                "comments": ["Test acquittement"],
                "acknowledged_at": datetime.now(timezone.utc)
            }}
        )

        collection.update_one(
            {"_id": second_id},
            {"$set": {
                "status": "resolved",
                "resolved_at": datetime.now(timezone.utc)
            }}
        )

        third = repository.save_alerts(alerts)

        acknowledged = collection.find_one(
            {"_id": first_id}
        )

        resolved = collection.find_one(
            {"_id": second_id}
        )

        assert acknowledged["status"] == "acknowledged"
        print("TEST 07 - Conservation acquittement : OK")

        assert resolved["status"] == "resolved"
        print("TEST 08 - Conservation resolution : OK")

        assert acknowledged["comments"] == [
            "Test acquittement"
        ]

        print("TEST 09 - Conservation commentaires : OK")

        assert (
            acknowledged["created_at"]
            == original["created_at"]
        )

        print("TEST 10 - Conservation date creation : OK")

        assert acknowledged["acknowledged_at"] is not None
        assert resolved["resolved_at"] is not None

        print("TEST 11 - Conservation dates workflow : OK")

        assert third["inserted"] == 0
        assert collection.count_documents({}) == len(alerts)

        print("TEST 12 - Deduplication finale : OK")

        empty = repository.save_alerts([])

        assert empty["processed"] == 0
        assert empty["inserted"] == 0

        print("TEST 13 - Liste vide : OK")

        print("\n13/13 tests reussis")

        print("\nPremiere execution :", first)
        print("Deuxieme execution :", second)
        print("Troisieme execution :", third)

    finally:

        # Supprimer uniquement la collection temporaire
        collection.drop()

        print("Collection de test supprimee")


def main():

    client = MongoClient(
        os.environ["MONGO_URI"],
        serverSelectionTimeoutMS=5000,
        tz_aware=True
    )

    try:

        client.admin.command("ping")

        db = client.get_default_database()

        alerts = load_alerts()

        print("Base MongoDB :", db.name)
        print("Alertes chargees :", len(alerts))

        if "--persist" in sys.argv:

            repository = AlertRepository(
                db["alerts"]
            )

            repository.create_indexes()

            statistics = repository.save_alerts(alerts)

            print("\n===== STOCKAGE MONGODB =====")
            print(statistics)

            print(
                "Total collection alerts :",
                db["alerts"].count_documents({})
            )

        else:

            run_tests(db, alerts)

    finally:

        client.close()


if __name__ == "__main__":
    main()
