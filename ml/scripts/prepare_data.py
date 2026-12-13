import json
from collections import Counter, defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = PROJECT_ROOT / "dataset"
OUTPUT_FILE = DATASET_DIR / "dataset_split.json"

CLASSES = [
    "stop",
    "backward",
    "forward",
    "left",
    "right",
    "neutral",
]

VALID_EXTENSIONS = {".jpg", ".jpeg", ".png"}

SPLITS = {
    "train": [f"session{i}" for i in range(1, 8)],
    "validate": [f"session{i}" for i in range(8, 11)],
    "test": ["session11"],
}

IMAGES_PER_CLASS_PER_SESSION = 100

def main():
    manifest = defaultdict(list)
    session_counts = defaultdict(Counter)
    errors = []

    for class_name in CLASSES:
        class_dir = DATASET_DIR / class_name

        if not class_dir.exists():
            errors.append(f"Missing class directory : {class_name}")
            continue

        for image_path in sorted(class_dir.iterdir()):
            if not image_path.is_file():
                continue

            if image_path.suffix.lower() not in VALID_EXTENSIONS:
                continue

            parts = image_path.stem.split("_")

            if len(parts) < 3:
                errors.append(f"Invalid filename: {image_path.name}")
                continue

            session = parts[0]

            split_name = next(
                (
                    name for name, session_ids in SPLITS.items()
                    if session in session_ids
                ),
                None,
            )

            if split_name is None:
                errors.append(
                    f"Unknown session in filename : {image_path.name}"
                )
                continue

            relative_path = image_path.relative_to(PROJECT_ROOT)

            manifest[split_name].append({
                "image" : str(relative_path).replace("\\","/"),
                "label" : class_name,
                "session" : session,
            })

            session_counts[session][class_name] += 1

    expected_sessions = [
            session
            for sessions in SPLITS.values()
            for session in sessions
        ]

    for session in expected_sessions:
        for class_name in CLASSES:
            actual = session_counts[session][class_name]

            if actual != IMAGES_PER_CLASS_PER_SESSION:
                errors.append(
                    f"{session}/{class_name}: "
                    f"expected {IMAGES_PER_CLASS_PER_SESSION}, "
                    f"found {actual}"
                )

    # Print session distribution.
    print("\nSESSION DISTRIBUTION")
    print("-" * 60)

    for session in expected_sessions:
        total = sum(session_counts[session].values())

        print(
            f"{session:12} "
            f"{total:5} images | "
            f"{dict(session_counts[session])}"
        )

    # Print split totals.
    print("\nSPLIT SUMMARY")
    print("-" * 60)

    expected_totals = {
        "train": 4200,
        "validate": 1800,
        "test": 600,
    }

    for split_name, expected_total in expected_totals.items():
        records = manifest[split_name]
        actual_total = len(records)

        print(
            f"{split_name.upper():12} "
            f"{actual_total:5} / {expected_total} images"
        )

        if actual_total != expected_total:
            errors.append(
                f"{split_name}: expected {expected_total}, "
                f"found {actual_total}"
            )

        counts = Counter(record["label"] for record in records)

        for class_name in CLASSES:
            expected = (
                len(SPLITS[split_name])
                * IMAGES_PER_CLASS_PER_SESSION
            )

            if counts[class_name] != expected:
                errors.append(
                    f"{split_name}/{class_name}: "
                    f"expected {expected}, found {counts[class_name]}"
                )

    # Verify session separation.
    session_sets = {
        split: {record["session"] for record in manifest[split]}
        for split in SPLITS
    }

    for split_name, expected in SPLITS.items():
        if session_sets[split_name] != set(expected):
            errors.append(
                f"Incorrect sessions in {split_name}: "
                f"{session_sets[split_name]}"
            )

    if (
        session_sets["train"] & session_sets["validate"]
        or session_sets["train"] & session_sets["test"]
        or session_sets["validate"] & session_sets["test"]
    ):
        errors.append("Session leakage detected between splits.")

    if errors:
        print("\nDATASET VALIDATION FAILED")
        print("=" * 60)

        for error in errors:
            print(" -", error)

        print("\nManifest was NOT overwritten.")
        return

    # Save only after every validation succeeds.
    OUTPUT_FILE.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("DATASET VALIDATION PASSED")
    print(f"Total images: {sum(expected_totals.values())}")
    print(f"Manifest saved: {OUTPUT_FILE}")
    print("=" * 60)


if __name__ == "__main__":
    main()