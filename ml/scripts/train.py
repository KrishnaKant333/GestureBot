
import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from models.gesture_cnn import GestureCNN


# ============================================================
# CONFIGURATION
# ============================================================

CLASSES = [
    "stop",
    "backward",
    "forward",
    "left",
    "right",
    "neutral",
]

IMAGE_SIZE = 128
BATCH_SIZE = 16
EPOCHS = 30

LEARNING_RATE = 0.001
WEIGHT_DECAY = 0.0001
PATIENCE = 7

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

MANIFEST_PATH = PROJECT_ROOT / "dataset" / "dataset_split.json"

MODEL_DIR = PROJECT_ROOT / "models" / "v6"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "gesture_cnn_v6.pth"
HISTORY_PATH = MODEL_DIR / "training_history_v6.json"
PLOT_PATH = MODEL_DIR / "training_history_v6.png"

torch.set_num_threads(2)


# ============================================================
# DATASET
# ============================================================

class GestureDataset(Dataset):

    def __init__(self, records, transform=None):
        self.records = records
        self.transform = transform

        self.class_to_index = {
            name: index
            for index, name in enumerate(CLASSES)
        }

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        record = self.records[index]

        image_path = PROJECT_ROOT / record["image"]
        label_name = record["label"]

        image = Image.open(image_path).convert("RGB")

        if self.transform:
            image = self.transform(image)

        label = self.class_to_index[label_name]

        return image, label


# ============================================================
# TRANSFORMS
# ============================================================

train_transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

    transforms.RandomAffine(
        degrees=10,
        translate=(0.08, 0.08),
        scale=(0.90, 1.10),
    ),

    transforms.ColorJitter(
        brightness=0.20,
        contrast=0.20,
        saturation=0.15,
    ),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.5, 0.5, 0.5],
        std=[0.5, 0.5, 0.5],
    ),
])


evaluation_transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.5, 0.5, 0.5],
        std=[0.5, 0.5, 0.5],
    ),
])


# ============================================================
# TRAINING / VALIDATION LOOP
# ============================================================

def run_epoch(model, loader, criterion, optimizer=None):

    training = optimizer is not None

    if training:
        model.train()
    else:
        model.eval()

    total_loss = 0.0
    correct = 0
    total = 0

    context = torch.enable_grad() if training else torch.no_grad()

    with context:

        for images, labels in loader:

            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            if training:
                optimizer.zero_grad()

            outputs = model(images)
            loss = criterion(outputs, labels)

            if training:
                loss.backward()
                optimizer.step()

            total_loss += loss.item() * images.size(0)

            predictions = outputs.argmax(dim=1)

            correct += (predictions == labels).sum().item()
            total += labels.size(0)

    average_loss = total_loss / total
    accuracy = correct / total

    return average_loss, accuracy


# ============================================================
# DATASET VALIDATION
# ============================================================

def validate_manifest(manifest):

    required_splits = ["train", "validate", "test"]

    expected_sizes = {
        "train": 4200,
        "validate": 1800,
        "test": 600,
    }

    expected_sessions = {
        "train": {f"session{i}" for i in range(1, 8)},
        "validate": {f"session{i}" for i in range(8, 11)},
        "test": {"session11"},
    }

    for split in required_splits:

        if split not in manifest:
            raise ValueError(f"Missing split: {split}")

        records = manifest[split]

        if len(records) != expected_sizes[split]:
            raise ValueError(
                f"{split}: expected {expected_sizes[split]} images, "
                f"found {len(records)}"
            )

        counts = Counter(record["label"] for record in records)

        expected_per_class = expected_sizes[split] // len(CLASSES)

        for class_name in CLASSES:
            if counts[class_name] != expected_per_class:
                raise ValueError(
                    f"{split}/{class_name}: "
                    f"expected {expected_per_class}, "
                    f"found {counts[class_name]}"
                )

        actual_sessions = {
            record["session"] for record in records
        }

        if actual_sessions != expected_sessions[split]:
            raise ValueError(
                f"Incorrect session distribution in {split}"
            )

        for record in records:
            if record["label"] not in CLASSES:
                raise ValueError(
                    f"Unknown label: {record['label']}"
                )

            image_path = PROJECT_ROOT / record["image"]

            if not image_path.is_file():
                raise FileNotFoundError(image_path)

    print("Manifest validation passed.")


# ============================================================
# MAIN
# ============================================================

def main():

    print("\nGESTUREBOT CNN TRAINING")
    print("=" * 55)

    print(f"Device: {DEVICE}")
    print(f"Image size: {IMAGE_SIZE}x{IMAGE_SIZE}")
    print(f"Batch size: {BATCH_SIZE}")
    print(f"Maximum epochs: {EPOCHS}")
    print(f"Learning rate: {LEARNING_RATE}")

    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(
            "Dataset manifest not found. Run prepare_data.py first."
        )

    manifest = json.loads(
        MANIFEST_PATH.read_text(encoding="utf-8")
    )

    validate_manifest(manifest)

    train_dataset = GestureDataset(
        manifest["train"],
        transform=train_transform,
    )

    validation_dataset = GestureDataset(
        manifest["validate"],
        transform=evaluation_transform,
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    print(f"\nTraining images: {len(train_dataset)}")
    print(f"Validation images: {len(validation_dataset)}")

    model = GestureCNN(
        num_classes=len(CLASSES)
    ).to(DEVICE)

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=WEIGHT_DECAY,
    )

    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer,
        mode="min",
        factor=0.5,
        patience=2,
        min_lr=0.00001,
    )

    best_validation_loss = float("inf")
    best_validation_accuracy = 0.0

    epochs_without_improvement = 0

    history = {
        "train_loss": [],
        "validation_loss": [],
        "train_accuracy": [],
        "validation_accuracy": [],
    }

    # --------------------------------------------------------
    # TRAINING LOOP
    # --------------------------------------------------------

    for epoch in range(EPOCHS):

        train_loss, train_accuracy = run_epoch(
            model,
            train_loader,
            criterion,
            optimizer,
        )

        validation_loss, validation_accuracy = run_epoch(
            model,
            validation_loader,
            criterion,
        )

        scheduler.step(validation_loss)

        history["train_loss"].append(train_loss)
        history["validation_loss"].append(validation_loss)

        history["train_accuracy"].append(train_accuracy)
        history["validation_accuracy"].append(validation_accuracy)

        current_lr = optimizer.param_groups[0]["lr"]

        print(
            f"\nEpoch [{epoch + 1}/{EPOCHS}]"
            f"\nTrain loss: {train_loss:.4f}"
            f" | Train accuracy: {train_accuracy * 100:.2f}%"
            f"\nValidation loss: {validation_loss:.4f}"
            f" | Validation accuracy: {validation_accuracy * 100:.2f}%"
            f"\nLearning rate: {current_lr:.6f}"
        )

        # Save the best checkpoint by validation loss.
        if validation_loss < best_validation_loss:

            best_validation_loss = validation_loss
            best_validation_accuracy = validation_accuracy

            epochs_without_improvement = 0

            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "classes": CLASSES,
                    "image_size": IMAGE_SIZE,
                    "preprocessing": "full_frame_resize",
                    "validation_loss": best_validation_loss,
                    "validation_accuracy": best_validation_accuracy,
                    "epoch": epoch + 1,
                    "architecture": "GestureCNN",
                },
                MODEL_PATH,
            )

            print("Best V6 checkpoint saved.")

        else:
            epochs_without_improvement += 1

        if epochs_without_improvement >= PATIENCE:

            print(
                "\nEarly stopping: validation loss "
                "stopped improving."
            )
            break

    # --------------------------------------------------------
    # SAVE TRAINING HISTORY
    # --------------------------------------------------------

    HISTORY_PATH.write_text(
        json.dumps(history, indent=2),
        encoding="utf-8",
    )

    # --------------------------------------------------------
    # GENERATE TRAINING GRAPHS
    # --------------------------------------------------------

    epochs_completed = range(
        1,
        len(history["train_loss"]) + 1,
    )

    plt.figure(figsize=(12, 5))

    plt.subplot(1, 2, 1)

    plt.plot(
        epochs_completed,
        history["train_loss"],
        label="Training",
    )

    plt.plot(
        epochs_completed,
        history["validation_loss"],
        label="Validation",
    )

    plt.title("V5 Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.legend()

    plt.subplot(1, 2, 2)

    plt.plot(
        epochs_completed,
        history["train_accuracy"],
        label="Training",
    )

    plt.plot(
        epochs_completed,
        history["validation_accuracy"],
        label="Validation",
    )

    plt.title("Training and Validation Accuracy")
    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")
    plt.legend()

    plt.tight_layout()
    plt.savefig(PLOT_PATH)
    plt.close()

    # --------------------------------------------------------
    # COMPLETION
    # --------------------------------------------------------

    print("\n" + "=" * 55)
    print("TRAINING COMPLETED")
    print("=" * 55)

    print(f"Best validation loss: {best_validation_loss:.4f}")
    print(
        f"Best checkpoint validation accuracy: "
        f"{best_validation_accuracy * 100:.2f}%"
    )

    print(f"\nModel: {MODEL_PATH}")
    print(f"History: {HISTORY_PATH}")
    print(f"Graph: {PLOT_PATH}")


if __name__ == "__main__":
    main()
