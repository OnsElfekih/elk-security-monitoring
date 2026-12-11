import os

import pandas as pd

from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan

from live_features import (
    normalize_events,
    build_live_features
)


ES_URL = os.getenv(
    "ELASTICSEARCH_URL",
    "http://localhost:19200"
)

INDICES = {
    "security-auth-json": "json",
    "security-auth-txt": "txt"
}

SOURCE_FIELDS = [
    "event_id",
    "@timestamp",
    "source_ip",
    "username",
    "service",
    "status"
]


class ElasticsearchReader:

    def __init__(self, url=ES_URL):

        self.client = Elasticsearch(
            url,
            request_timeout=60
        )

        if not self.client.ping():
            raise ConnectionError(
                "Elasticsearch indisponible"
            )

    def read_index(self, index):

        if index not in INDICES:
            raise ValueError("Index non autorise")

        records = []

        for hit in scan(
            self.client,
            index=index,
            query={
                "query": {
                    "match_all": {}
                },
                "_source": SOURCE_FIELDS
            },
            size=1000
        ):

            records.append(
                hit["_source"]
            )

        normalized, rejected = normalize_events(
            records,
            INDICES[index]
        )

        statistics = {
            "index": index,
            "source": INDICES[index],
            "documents": len(records),
            "accepted": len(normalized),
            "rejected": sum(rejected.values()),
            "rejection_reasons": rejected
        }

        assert (
            statistics["documents"]
            == statistics["accepted"]
            + statistics["rejected"]
        )

        return normalized, statistics

    def read_all(self):

        batches = []
        statistics = []

        for index in INDICES:

            events, stats = self.read_index(index)

            batches.append(events)
            statistics.append(stats)

        events = pd.concat(
            batches,
            ignore_index=True
        )

        events = events.sort_values(
            "timestamp"
        ).reset_index(drop=True)

        return events, statistics

    def close(self):

        self.client.close()


def main():

    reader = ElasticsearchReader()

    try:

        events, statistics = reader.read_all()

    finally:

        reader.close()

    print("===== EXTRACTION ELASTICSEARCH =====")

    for stats in statistics:

        print("\nIndex :", stats["index"])
        print("Documents :", stats["documents"])
        print("Acceptes :", stats["accepted"])
        print("Rejetes :", stats["rejected"])
        print("Motifs :", stats["rejection_reasons"])

    features = build_live_features(events)

    print("\n===== BILAN =====")

    print(
        "Documents lus :",
        sum(s["documents"] for s in statistics)
    )

    print("Evenements valides :", len(events))

    print(
        "Evenements rejetes :",
        sum(s["rejected"] for s in statistics)
    )

    print("Fenetres :", len(features))
    print("Dimensions :", features.shape)

    if not events.empty:

        print(
            "Date minimum :",
            events["timestamp"].min()
        )

        print(
            "Date maximum :",
            events["timestamp"].max()
        )

        print("\n===== DISTRIBUTION PAR SOURCE =====")
        print(events["source"].value_counts())

        print("\n===== DISTRIBUTION PAR STATUS =====")
        print(events["status"].value_counts())

    print("\n===== APERCU DES FEATURES =====")
    print(features.head().to_string(index=False))

    print("\nExtraction terminee")
    print("Aucune ecriture Elasticsearch")
    print("Aucun label utilise")


if __name__ == "__main__":
    main()
