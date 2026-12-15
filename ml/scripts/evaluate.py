
import argparse
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch

from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay,
)
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from models.gesture_cnn import GestureCNN


# ============================================================
# CONFIGURATION
# ============================================================

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

CLASSES = [
    "stop",
    "backward",
    "forward",
    "left",
    "right",
    "neutral",
]

DEFAULT_MODEL_PATH = PROJECT_ROOT / "models/v6/gesture_cnn_v6.pth"
MANIFEST_PATH = PROJECT_ROOT / "dataset/dataset_split.json"

BATCH_SIZE = 16


# ============================================================
# DATASET
# ============================================================

class GestureTestDataset(Dataset):

    def __init__(self, records, image_size):
        self.records = records

        self.transform = transforms.Compose([
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.5, 0.5, 0.5],
                std=[0.5, 0.5, 0.5],
            ),
        ])

        self.class_to_index = {
            name: index
            for index, name in enumerate(CLASSES)
        }

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):

        record = self.records[index]

        image_path = PROJECT_ROOT / record["image"]

        image = Image.open(image_path).convert("RGB")
        image = self.transform(image)

        label = self.class_to_index[record["label"]]

        return image, label


# ============================================================
# EVALUATION
# ============================================================

def main():

    parser = argparse.ArgumentParser(description="Evaluate a GestureBot CNN checkpoint.")
    parser.add_argument("--checkpoint", type=Path, default=DEFAULT_MODEL_PATH)
    args = parser.parse_args()

    model_path = args.checkpoint.resolve()
    output_dir = model_path.parent / "evaluation"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("\\nGESTUREBOT CNN — TEST EVALUATION")
    print("=" * 55)

    if not model_path.exists():
        raise FileNotFoundError(model_path)

    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(MANIFEST_PATH)

    manifest = json.loads(
        MANIFEST_PATH.read_text(encoding="utf-8")
    )

    checkpoint = torch.load(
        model_path,
        map_location=DEVICE,
        weights_only=True,
    )

    classes = checkpoint["classes"]
    image_size = checkpoint["image_size"]

    if classes != CLASSES:
        raise ValueError("Model class order does not match evaluator.")

    test_records = manifest["test"]

    if len(test_records) != 600:
        raise ValueError(
            f"Expected 600 test images, found {len(test_records)}"
        )

    test_sessions = {
        record["session"] for record in test_records
    }

    if test_sessions != {"session11"}:
        raise ValueError(
            f"Expected only session11 in test set, found {test_sessions}"
        )

    print(f"Device: {DEVICE}")
    print(f"Image size: {image_size}x{image_size}")
    print(f"Model: {model_path}")
    print(f"Test images: {len(test_records)}")
    print(f"Test sessions: {test_sessions}")

    dataset = GestureTestDataset(
        test_records,
        image_size,
    )

    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    model = GestureCNN(
        num_classes=len(CLASSES)
    ).to(DEVICE)

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.eval()

    all_labels = []
    all_predictions = []

    with torch.no_grad():

        for images, labels in loader:

            images = images.to(DEVICE)

            outputs = model(images)

            predictions = outputs.argmax(dim=1)

            all_labels.extend(labels.numpy().tolist())
            all_predictions.extend(predictions.cpu().numpy().tolist())

    accuracy = accuracy_score(
        all_labels,
        all_predictions,
    )

    report = classification_report(
        all_labels,
        all_predictions,
        labels=list(range(len(CLASSES))),
        target_names=CLASSES,
        output_dict=True,
        zero_division=0,
    )

    print("\nCLASSIFICATION REPORT")
    print("-" * 55)

    print(
        classification_report(
            all_labels,
            all_predictions,
            labels=list(range(len(CLASSES))),
            target_names=CLASSES,
            zero_division=0,
        )
    )

    print(f"FINAL TEST ACCURACY: {accuracy * 100:.2f}%")

    # Confusion matrix.
    matrix = confusion_matrix(
        all_labels,
        all_predictions,
        labels=list(range(len(CLASSES))),
    )

    display = ConfusionMatrixDisplay(
        confusion_matrix=matrix,
        display_labels=CLASSES,
    )

    fig, ax = plt.subplots(figsize=(9, 7))

    display.plot(
        ax=ax,
        cmap="Blues",
        values_format="d",
        colorbar=False,
    )

    plt.title("GestureBot — Test Confusion Matrix")
    plt.xticks(rotation=30)
    plt.tight_layout()

    matrix_path = output_dir / "confusion_matrix.png"

    plt.savefig(matrix_path, dpi=150)
    plt.close()

    # Save evaluation results.
    results = {
        "model": "GestureCNN",
        "checkpoint": str(model_path),
        "test_session": "session11",
        "test_images": len(test_records),
        "accuracy": float(accuracy),
        "classification_report": report,
        "confusion_matrix": matrix.tolist(),
        "classes": CLASSES,
    }

    results_path = output_dir / "test_results.json"

    results_path.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print("\nEVALUATION COMPLETED")
    print(f"Results: {results_path}")
    print(f"Confusion matrix: {matrix_path}")


if __name__ == "__main__":
    main()
