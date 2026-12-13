
import json
from collections import Counter, defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = PROJECT_ROOT / "dataset/dataset_split.json"

manifest = json.loads(
    MANIFEST_PATH.read_text(encoding="utf-8")
)

for split_name in ["train", "validate", "test"]:

    records = manifest[split_name]

    session_counts = Counter()
    class_session_counts = defaultdict(Counter)

    for record in records:
        filename = Path(record["image"]).name

        session = filename.split("_")[0]
        label = record["label"]

        session_counts[session] += 1
        class_session_counts[label][session] += 1

    print(f"\n{'=' * 55}")
    print(f"{split_name.upper()} — {len(records)} IMAGES")
    print("=" * 55)

    print("\nSession distribution:")
    for session, count in sorted(session_counts.items()):
        print(f"{session:<12} {count}")

    print("\nClass-wise session distribution:")

    for label in sorted(class_session_counts):
        print(f"\n{label.upper()}")
        for session, count in sorted(
            class_session_counts[label].items()
        ):
            print(f"  {session:<12} {count}")
