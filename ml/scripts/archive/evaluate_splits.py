
import json
import sys
from pathlib import Path
from collections import defaultdict

import torch
import torch.nn as nn

from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

from sklearn.metrics import classification_report

# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

from models.gesture_cnn import GestureCNN
from data_transforms import GestureCrop

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

MODEL_PATH = PROJECT_ROOT / "models/v4/gesture_cnn_v4.pth"

MANIFEST_PATH = PROJECT_ROOT / "dataset/dataset_split.json"

OUTPUT_DIR = PROJECT_ROOT / "models/v4/evaluation"

BATCH_SIZE = 16

torch.set_num_threads(2)


# ============================================================
# DATASET
# ============================================================

class GestureDataset(Dataset):

    def __init__(self, records, classes, transform=None):

        self.records = records
        self.transform = transform

        self.class_to_index = {
            name: index
            for index, name in enumerate(classes)
        }

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):

        record = self.records[index]

        image_path = PROJECT_ROOT / record["image"]

        with Image.open(image_path) as img:
            image = img.convert("RGB")

        if self.transform:
            image = self.transform(image)

        label = self.class_to_index[record["label"]]

        return image, label


# ============================================================
# GROUP RECORDS BY SESSION
# ============================================================

def group_records_by_session(records):

    sessions = defaultdict(list)

    for record in records:

        filename = Path(record["image"]).name

        # Example: session5_forward_0001.jpg
        session_name = filename.split("_")[0]

        sessions[session_name].append(record)

    return sessions


# ============================================================
# EVALUATION FUNCTION
# ============================================================

def evaluate_split(model, records, classes, transform, criterion):

    dataset = GestureDataset(
        records,
        classes,
        transform,
    )

    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    all_predictions = []
    all_labels = []

    total_loss = 0.0
    total_correct = 0
    total = 0

    model.eval()

    with torch.inference_mode():

        for images, labels in loader:

            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            outputs = model(images)

            loss = criterion(outputs, labels)

            predictions = outputs.argmax(dim=1)

            total_loss += loss.item() * images.size(0)

            total_correct += (
                predictions == labels
            ).sum().item()

            total += labels.size(0)

            all_predictions.extend(
                predictions.cpu().tolist()
            )

            all_labels.extend(
                labels.cpu().tolist()
            )

    if total == 0:
        raise ValueError("Cannot evaluate an empty dataset.")

    accuracy = total_correct / total
    average_loss = total_loss / total

    report = classification_report(
        all_labels,
        all_predictions,
        labels=list(range(len(classes))),
        target_names=classes,
        output_dict=True,
        zero_division=0,
    )

    report_text = classification_report(
        all_labels,
        all_predictions,
        labels=list(range(len(classes))),
        target_names=classes,
        digits=4,
        zero_division=0,
    )

    return {
        "images": total,
        "loss": average_loss,
        "accuracy": accuracy,
        "classification_report": report,
        "report_text": report_text,
    }


# ============================================================
# PRINT RESULTS
# ============================================================

def print_results(name, result):

    print("\n" + "=" * 60)
    print(name.upper())
    print("=" * 60)

    print(f"Images: {result['images']}")
    print(f"Loss: {result['loss']:.4f}")
    print(f"Accuracy: {result['accuracy'] * 100:.2f}%")

    print("\nClassification Report")
    print("-" * 60)

    print(result["report_text"])


# ============================================================
# MAIN
# ============================================================

def main():

    print("\nGESTUREBOT V4 — COMPLETE SPLIT AUDIT")
    print("=" * 60)

    # --------------------------------------------------------
    # Verify files
    # --------------------------------------------------------

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model checkpoint not found: {MODEL_PATH}"
        )

    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(
            f"Dataset manifest not found: {MANIFEST_PATH}"
        )

    # --------------------------------------------------------
    # Load checkpoint
    # --------------------------------------------------------

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=DEVICE,
        weights_only=False,
    )

    classes = checkpoint["classes"]
    image_size = checkpoint["image_size"]

    model = GestureCNN(
        num_classes=len(classes)
    ).to(DEVICE)

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.eval()

    print(f"\nDevice: {DEVICE}")
    print(f"Model: {MODEL_PATH}")
    print(f"Image size: {image_size}x{image_size}")
    print(f"Classes: {classes}")

    # --------------------------------------------------------
    # Load dataset manifest
    # --------------------------------------------------------

    manifest = json.loads(
        MANIFEST_PATH.read_text(encoding="utf-8")
    )

    # --------------------------------------------------------
    # Deterministic evaluation preprocessing
    # --------------------------------------------------------

    evaluation_transform = transforms.Compose([

        GestureCrop(),

        transforms.Resize(
            (image_size, image_size)
        ),

        transforms.ToTensor(),

        transforms.Normalize(
            mean=[0.5, 0.5, 0.5],
            std=[0.5, 0.5, 0.5],
        ),
    ])

    criterion = nn.CrossEntropyLoss()

    results = {}

    # --------------------------------------------------------
    # 1. Evaluate complete dataset splits
    # --------------------------------------------------------

    print("\n\nDATASET SPLIT EVALUATION")

    splits = [
        ("TRAIN", "train"),
        ("VALIDATION", "validate"),
        ("TEST", "test"),
    ]

    for display_name, manifest_key in splits:

        result = evaluate_split(
            model,
            manifest[manifest_key],
            classes,
            evaluation_transform,
            criterion,
        )

        results[manifest_key] = {
            key: value
            for key, value in result.items()
            if key != "report_text"
        }

        print_results(display_name, result)

    # --------------------------------------------------------
    # 2. Evaluate individual recording sessions
    # --------------------------------------------------------

    print("\n\nINDEPENDENT SESSION EVALUATION")

    session_splits = [
        ("VALIDATION", "validate"),
        ("TEST", "test"),
    ]

    session_results = {}

    for split_name, manifest_key in session_splits:

        grouped_sessions = group_records_by_session(
            manifest[manifest_key]
        )

        for session_name in sorted(grouped_sessions):

            session_records = grouped_sessions[session_name]

            result = evaluate_split(
                model,
                session_records,
                classes,
                evaluation_transform,
                criterion,
            )

            session_results[session_name] = {
                "split": split_name,
                "images": result["images"],
                "loss": result["loss"],
                "accuracy": result["accuracy"],
                "classification_report": result[
                    "classification_report"
                ],
            }

            print_results(
                f"{session_name} ({split_name})",
                result,
            )

    # --------------------------------------------------------
    # 3. Final session comparison
    # --------------------------------------------------------

    print("\n\nSESSION ACCURACY COMPARISON")
    print("=" * 60)

    print(
        f"{'Session':<15}"
        f"{'Split':<15}"
        f"{'Images':<12}"
        f"{'Loss':<12}"
        f"{'Accuracy':<12}"
    )

    print("-" * 66)

    for session_name in sorted(session_results):

        result = session_results[session_name]

        print(
            f"{session_name:<15}"
            f"{result['split']:<15}"
            f"{result['images']:<12}"
            f"{result['loss']:<12.4f}"
            f"{result['accuracy'] * 100:<12.2f}%"
        )

    # --------------------------------------------------------
    # 4. Save results
    # --------------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    split_output = OUTPUT_DIR / "split_comparison.json"

    session_output = OUTPUT_DIR / "session_comparison.json"

    split_output.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    session_output.write_text(
        json.dumps(session_results, indent=2),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("EVALUATION COMPLETED")
    print("=" * 60)

    print(f"Split results: {split_output}")
    print(f"Session results: {session_output}")


if __name__ == "__main__":
    main()
