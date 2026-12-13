
import json
import sys
import random
from collections import Counter
from pathlib import Path

import torch
from PIL import Image
from torchvision import transforms

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from models.gesture_cnn import GestureCNN
from data_transforms import GestureCrop


# Configuration
MODEL_PATH = PROJECT_ROOT / "models/v4/gesture_cnn_v4.pth"
MANIFEST_PATH = PROJECT_ROOT / "dataset/dataset_split.json"

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
SAMPLES_PER_CLASS = 10

torch.set_num_threads(2)
random.seed(42)


def main():
    print("\nGESTUREBOT V4 — PREDICTION AUDIT")
    print("=" * 55)

    # Load checkpoint
    checkpoint = torch.load(
        MODEL_PATH,
        map_location=DEVICE,
        weights_only=False,
    )

    classes = checkpoint["classes"]
    image_size = checkpoint["image_size"]

    print(f"Device: {DEVICE}")
    print(f"Classes: {classes}")
    print(f"Image size: {image_size}x{image_size}")

    # Load model
    model = GestureCNN(num_classes=len(classes)).to(DEVICE)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    # Exact same preprocessing as evaluate.py
    transform = transforms.Compose([
        GestureCrop(),
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.5, 0.5, 0.5],
            std=[0.5, 0.5, 0.5],
        ),
    ])

    # Load test manifest
    manifest = json.loads(
        MANIFEST_PATH.read_text(encoding="utf-8")
    )

    test_records = manifest["test"]

    class_to_index = {
        name: index for index, name in enumerate(classes)
    }

    total_correct = 0
    total_samples = 0

    with torch.inference_mode():

        for actual_class in classes:

            # Select records belonging to this class
            records = [
                record for record in test_records
                if record["label"] == actual_class
            ]

            if not records:
                print(f"\nWARNING: No images found for {actual_class}")
                continue

            # Pick evenly distributed samples
            records.sort(key=lambda r: r["image"])

            count = min(SAMPLES_PER_CLASS, len(records))
            indices = [
                round(i * (len(records) - 1) / max(count - 1, 1))
                for i in range(count)
            ]

            selected = [records[i] for i in indices]

            predictions = Counter()
            correct = 0

            print(f"\n{'=' * 55}")
            print(f"ACTUAL CLASS: {actual_class.upper()}")
            print("-" * 55)

            for record in selected:

                image_path = PROJECT_ROOT / record["image"]

                with Image.open(image_path) as img:
                    image = img.convert("RGB")

                tensor = transform(image).unsqueeze(0).to(DEVICE)

                outputs = model(tensor)
                probabilities = torch.softmax(outputs, dim=1)

                confidence, predicted_index = probabilities.max(dim=1)

                predicted_class = classes[predicted_index.item()]
                confidence_value = confidence.item() * 100

                predictions[predicted_class] += 1

                is_correct = predicted_class == actual_class
                correct += int(is_correct)

                total_correct += int(is_correct)
                total_samples += 1

                status = "CORRECT" if is_correct else "WRONG"

                print(
                    f"{Path(record['image']).name:<38} "
                    f"{predicted_class:<10} "
                    f"{confidence_value:6.2f}%  {status}"
                )

            print("\nPrediction distribution:")
            for predicted_class, count in predictions.most_common():
                print(f"  {predicted_class:<12} {count}/{count if False else len(selected)}")

            print(
                f"Class accuracy: "
                f"{correct}/{len(selected)} "
                f"({correct / len(selected) * 100:.2f}%)"
            )

    print(f"\n{'=' * 55}")
    print("OVERALL AUDIT")
    print("-" * 55)
    print(f"Correct predictions: {total_correct}/{total_samples}")

    if total_samples:
        print(
            f"Accuracy: "
            f"{total_correct / total_samples * 100:.2f}%"
        )

    print("\nAudit completed.")


if __name__ == "__main__":
    main()
