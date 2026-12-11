import json
from collections import defaultdict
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
    "train" : ["session1", "session2", "session3"],
    "validate" : ["session5", "session6", "session7"],
    "test" : "session4",
}

def main():
    manifest = defaultdict(list)
    counts = defaultdict(lambda: defaultdict(int))
    errors = []

    for class_name in CLASSES:
        class_dir = DATASET_DIR / class_name

        if not class_dir.exists():
            errors.append(f"Missing class directory : {class_name}")
            continue

        for image_path in sorted(class_dir.iterdir()):
            if image_path.suffix.lower() not in VALID_EXTENSIONS:
                continue

            parts = image_path.stem.split("_")

            if len(parts) < 3:
                errors.appned(f"Invalid filename: {image_path.name}")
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

            counts[split_name][class_name] += 1

    print("\nGESTUREBOT DATASET AUDIT")
    print("=" * 55)

    for split_name in SPLITS:
        print(f"\n{split_name.upper()}")

        total = 0

        for class_name in CLASSES:
            count = counts[split_name][class_name]
            total += count
            print(f"{class_name:12} {count:5}")

        print(f"{'TOTAL':12} {total:5}")

        if errors:
            print("\nDATSET ERRORS: ")
            for error in errors:
                print(" -", error)

        missing = [
            f"{split}/{class_name}"
            for split in SPLITS
            for class_name in CLASSES
            if counts[split][class_name] == 0
        ]

        if errors or missing:
            print("\nDataset is incomplete. Fix the issues before training.")
            if missing:
                print("Missing class/sessions combinations:", missing)
            return
        
        OUTPUT_FILE.write_text(
            json.dumps(manifest, indent=2),
            encoding="utf-8",
        )

        print(f"\nManifest saved: {OUTPUT_FILE}")
        print("Dataset Audit successful")

        assert len(manifest["train"]) > 0
        assert len(manifest["validate"]) > 0
        assert len(manifest["test"]) > 0

        train_sessions = {
            item["session"] for item in manifest["train"]
        }
        validation_sessions = {
            item["session"] for item in manifest["validate"]
        }
        test_sessions = {
            item["session"] for item in manifest["test"]
        }
        assert train_sessions == {
            "session1", "session2", "session3"
        }
        assert validation_sessions == {
            "session5", "session6", "session7"
        }
        assert test_sessions == {"session4"}

        assert train_sessions.isdisjoint(validation_sessions)
        assert train_sessions.isdisjoint(test_sessions)
        assert validation_sessions.isdisjoint(test_sessions)

if __name__ == "__main__":
    main()