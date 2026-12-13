import json
import sys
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
from data_transforms import GestureCrop

# Configuration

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
PATIENCE = 7

WEIGHT_DECAY = 0.0001

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

MANIFEST_PATH = PROJECT_ROOT / "dataset" / "dataset_split.json"
MODEL_DIR = Path("models/v4")
MODEL_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = MODEL_DIR / "gesture_cnn_v4.pth"
PLOT_PATH = MODEL_DIR / "training_history_v4.png"

# cpu thread limit 
torch.set_num_threads(2)

# Dataset

class GestureDataset(Dataset):
    def __init__(self, records, transform=None):
        self.records = records
        self.transform = transform

        self.class_to_index = {
            name : index 
            for index, name in enumerate(CLASSES)
        }

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        record = self.records[index]

        image_path = PROJECT_ROOT / record["image"]
        lable_name = record["label"]

        image = Image.open(image_path).convert("RGB")

        if self.transform:
            image = self.transform(image)

        label = self.class_to_index[lable_name]

        return image, label

# Image transformation

train_transform = transforms.Compose([
    GestureCrop(),

    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),

    transforms.RandomAffine(
        degrees=10,
        translate=(0.08,0.08),
        scale=(0.90,1.10),
    ),
    
    transforms.ColorJitter(
        brightness=0.20,
        contrast=0.20,
        saturation=0.15,
    ),
    transforms.ToTensor(),

    transforms.Normalize(
        mean = [0.5, 0.5, 0.5],
        std = [0.5, 0.5, 0.5],
    ),
])

validation_transform = transforms.Compose([
    GestureCrop(),
    
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean = [0.5, 0.5, 0.5],
        std = [0.5, 0.5, 0.5],
    ),
])

# Training and evaluation

def run_epoch(model, loader, criterion, optimizer=None):
    training = optimizer is not None
    model.train() if training else model.eval()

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

    average_loss = total_loss/total
    accuracy = correct/total
    return average_loss, accuracy

def main():
    print("\nGestureBot CNN Training")
    print("="*45)
    print(f"Device : {DEVICE}")
    print(f"Batch size : {BATCH_SIZE}")
    print(f"Maximum epochs : {EPOCHS}")

    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(
            "Dataset manifest not found. Run prepare_data.py first"
        )

    manifest = json.loads(
        MANIFEST_PATH.read_text(encoding="utf-8")
    )

    train_records = manifest["train"]
    validation_records = manifest["validate"]

    train_dataset = GestureDataset(
        train_records,
        transform = train_transform,
    )

    validation_dataset = GestureDataset(
        validation_records,
        transform = validation_transform,
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size = BATCH_SIZE,
        shuffle=True,
        num_workers=0,
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size = BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    print(f"\nTraining Images : {len(train_dataset)}")
    print(f"Validation Images : {len(validation_dataset)}")

    MODEL_DIR.mkdir(parents=True,exist_ok=True)

    model = GestureCNN(
        num_classes = len(CLASSES)
    ).to(DEVICE)

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr = LEARNING_RATE,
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
    epochs_without_improvement = 0

    history = {
        "train_loss": [],
        "validation_loss": [],
        "train_accuracy": [],
        "validation_accuracy": [],
    }

    # Training loop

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

        print(
            f"\nEpoch [{epoch+1}/{EPOCHS}]"
            f"\nTrain loss : {train_loss:.4f}"
            f" | Train accuracy : {train_accuracy * 100:.2f}%"
            f"\nValidation loss : {validation_loss:.4f}"
            f" | Validation accuracy : {validation_accuracy*100:.2f}%"
        )

        if validation_loss < best_validation_loss:
            best_validation_loss = validation_loss
            epochs_without_improvement = 0

            torch.save(
                {
                    "model_state_dict":model.state_dict(),
                    "classes":CLASSES,
                    "image_size": IMAGE_SIZE,
                    "validation_loss": best_validation_loss
                },
                MODEL_PATH,
            )

            print("Best model checkpoint saved.")

        else:
            epochs_without_improvement += 1

        if epochs_without_improvement >= PATIENCE:
            print("\nEarly stopping: validation loss stopped improving.")
            break

    history_path = MODEL_DIR / "training_history_v4.json"

    history_path.write_text(
        json.dumps(history, indent=2),
        encoding="utf-8",
    )

    epochs_completed = range(1, len(history["train_loss"]) + 1)

    plt.figure(figsize=(10,4))
    plt.subplot(1,2,1)
    plt.plot(epochs_completed, history["train_loss"], label="Training")
    plt.plot(epochs_completed, history["validation_loss"], label="Validation")
    plt.title("Loss")
    plt.xlabel("Epoch")
    plt.legend()

    plt.subplot(1,2,2)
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
    plt.title("Accuracy")
    plt.xlabel("Epoch")
    plt.legend()

    plt.tight_layout()
    plt.savefig(PLOT_PATH)
    plt.close()

    print("\nTraining Completed")
    print(f"Best model : {MODEL_PATH}")
    print(f"Training history : {history_path}")
    print(f"Training graph : {PLOT_PATH}")

if __name__ == "__main__":
    main()