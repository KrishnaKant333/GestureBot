import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay,
)

from data_transforms import GestureCrop

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from models.gesture_cnn import GestureCNN

# config

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

MODEL_PATH = Path("models/v4/gesture_cnn_v4.pth")
MANIFEST_PATH = PROJECT_ROOT / "dataset" / "dataset_split.json"
OUTPUT_DIR = Path("models/v4/evaluation/")

BATCH_SIZE = 16
torch.set_num_threads(2)

# Dataset

class GestureTestDataset(Dataset):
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

def main():
    print(f"\nGesture Bot final model evaluation")
    print("="*45)

    if not MODEL_PATH.exists():
        raise FileNotFoundError("Trained model checkpoint not found")

    if not MANIFEST_PATH.exists():
        raise FileNotFoundError("Dataset Manifest not found.")

    checkpoint = torch.load(
        MODEL_PATH,
        map_location = DEVICE,
    )

    classes = checkpoint["classes"]
    image_size = checkpoint["image_size"]

    model = GestureCNN(
        num_classes=len(classes)
    ).to(DEVICE)

    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    print(f"Device : {DEVICE}")
    print(f"Model input size : {image_size}x{image_size}")

    manifest = json.loads(
        MANIFEST_PATH.read_text(encoding="utf-8")
    )

    test_records = manifest["test"]

    test_transform = transforms.Compose([
        GestureCrop(),
        
        transforms.Resize((image_size,image_size)),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.5,0.5,0.5],
            std=[0.5,0.5,0.5],
        ),
    ])

    test_dataset = GestureTestDataset(
        test_records,
        classes,
        test_transform,
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    criterion = nn.CrossEntropyLoss()

    all_predictions = []
    all_labels = []

    total_loss = 0.0
    total_correct = 0
    total = 0

    # evaluate without updating model weights,

    with torch.inference_mode():
        for images, labels in test_loader:
            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            outputs = model(images)
            loss = criterion(outputs, labels)

            predictions = outputs.argmax(dim=1)

            total_loss += loss.item() * images.size(0)
            total_correct += (predictions == labels).sum().item()
            total += labels.size(0)

            all_predictions.extend(predictions.cpu().tolist())
            all_labels.extend(labels.cpu().tolist())

    accuracy = total_correct / total
    average_loss = total_loss / total

    print("\nFinal test results:")
    print("-"*45)
    print(f"Test images : {total}")
    print(f"Test loss : {average_loss:.4f}")
    print(f"Test accuracy : {accuracy*100:.2f}%")

    #Classification report

    print("\nClassification report")
    print("-" * 60)

    report = classification_report(
        all_labels,
        all_predictions,
        labels = list(range(len(classes))),
        target_names=classes,
        digits=4,
        zero_division=0,
    )

    print(report)

    # Cnfussion matrix

    matrix = confusion_matrix(
        all_labels,
        all_predictions,
        labels=list(range(len(classes))),
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    display = ConfusionMatrixDisplay(
        confusion_matrix=matrix,
        display_labels=classes,
    )

    fig, ax = plt.subplots(figsize=(9, 7))

    display.plot(
        ax=ax,
        cmap="Blues",
        values_format="d",
        colorbar=False,
    )

    plt.title("GestureBot - Session 4 Test Confusion Matrix")
    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()

    confusion_path = OUTPUT_DIR / "confusion_matrix.png"

    plt.savefig(confusion_path, dpi=150)
    plt.close()

    # Save numeric result

    results = {
        "test_images": total,
        "test_loss": average_loss,
        "test_accuracy": accuracy,
        "classes":classes,
        "confusion_matrix":matrix.tolist(),
        "classification_report": classification_report(
            all_labels,
            all_predictions,
            labels=list(range(len(classes))),
            target_names=classes,
            output_dict=True,
            zero_division=0,
        ),
    }

    results_path = OUTPUT_DIR / "evaluation_results.json"
    results_path.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print(f"\nConfusion matrix : {confusion_path}")
    print(f"Evaluation results : {results_path}")
    print(f"\nEvaluation Completed.")

if __name__ == "__main__":
    main()