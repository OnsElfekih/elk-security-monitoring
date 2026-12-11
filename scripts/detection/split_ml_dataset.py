from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split


DATA_DIR = Path("data/processed/ml")
RANDOM_STATE = 42

FEATURES = [
    "total_attempts",
    "failed_attempts",
    "successful_attempts",
    "failure_ratio",
    "unique_users",
    "failed_users",
    "max_failures_per_user"
]

ATTACKS = {
    "brute_force",
    "password_spraying"
}


def build_groups(df):

    rows = []

    for ip, group in df.groupby("source_ip"):

        sources = sorted(group["source"].unique())

        if len(sources) != 1:
            raise ValueError(
                f"IP partagee entre sources : {ip}"
            )

        scenarios = set()

        for value in group["scenarios"]:
            scenarios.update(value.split("|"))

        attacks = sorted(scenarios & ATTACKS)

        group_class = (
            "|".join(attacks)
            if attacks
            else "normal"
        )

        rows.append({
            "source_ip": ip,
            "source": sources[0],
            "group_class": group_class,
            "stratum": sources[0] + "_" + group_class
        })

    return pd.DataFrame(rows)


def main():

    df = pd.read_csv(
        DATA_DIR / "ml_dataset.csv"
    )

    groups = build_groups(df)

    print("===== GROUPES IP =====")
    print("Total IP :", len(groups))

    print("\nDistribution des groupes :")
    print(groups["stratum"].value_counts())

    train_groups, remaining_groups = train_test_split(
        groups,
        test_size=0.40,
        random_state=RANDOM_STATE,
        stratify=groups["stratum"]
    )

    val_groups, test_groups = train_test_split(
        remaining_groups,
        test_size=0.50,
        random_state=RANDOM_STATE,
        stratify=remaining_groups["stratum"]
    )

    partitions = {
        "train": train_groups,
        "validation": val_groups,
        "test": test_groups
    }

    ip_sets = {}
    total_rows = 0

    for name, partition in partitions.items():

        ips = set(partition["source_ip"])

        subset = df[
            df["source_ip"].isin(ips)
        ].copy()

        ip_sets[name] = ips

        total_rows += len(subset)

        assert set(subset["label"]) == {0, 1}

        subset.to_csv(
            DATA_DIR / f"{name}.csv",
            index=False
        )

        print(f"\n===== {name.upper()} =====")

        print("Observations :", len(subset))
        print("IP distinctes :", len(ips))

        print("\nClasses :")
        print(subset["label"].value_counts())

        print("\nSource / classe :")
        print(
            pd.crosstab(
                subset["source"],
                subset["label"]
            )
        )

        print("\nScenarios :")
        print(subset["scenarios"].value_counts())

        print(
            "\nDimensions X :",
            subset[FEATURES].shape
        )

    assert not (
        ip_sets["train"] & ip_sets["validation"]
    )

    assert not (
        ip_sets["train"] & ip_sets["test"]
    )

    assert not (
        ip_sets["validation"] & ip_sets["test"]
    )

    assert total_rows == len(df)

    print("\n===== VALIDATION =====")
    print("Aucune IP partagee : OK")
    print("Deux classes par ensemble : OK")
    print("Aucune observation perdue : OK")
    print("Separation reproductible : seed 42")
    print("\nSeparation terminee")


if __name__ == "__main__":
    main()
