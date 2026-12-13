
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from data_transforms import GestureCrop

MANIFEST_PATH = PROJECT_ROOT / "dataset/dataset_split.json"
OUTPUT_PATH = PROJECT_ROOT / "models/v4/crop_audit.png"

CLASSES = [
    "stop", "backward", "forward",
    "left", "right", "neutral"
]

manifest = json.loads(
    MANIFEST_PATH.read_text(encoding="utf-8")
)

cropper = GestureCrop()

fig, axes = plt.subplots(
    len(CLASSES), 2,
    figsize=(9, 15)
)

for row, class_name in enumerate(CLASSES):

    record = next(
        item for item in manifest["test"]
        if item["label"] == class_name
    )

    image_path = PROJECT_ROOT / record["image"]

    with Image.open(image_path) as image:
        original = image.convert("RGB")

    cropped = cropper(original)
    resized = cropped.resize((128, 128))

    axes[row, 0].imshow(original)
    axes[row, 0].set_title(f"{class_name.upper()} — Original")

    axes[row, 1].imshow(resized)
    axes[row, 1].set_title(f"{class_name.upper()} — CNN Input")

    for ax in axes[row]:
        ax.axis("off")

plt.tight_layout()
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
plt.savefig(OUTPUT_PATH, dpi=150)
plt.close()

print(f"Crop audit saved: {OUTPUT_PATH}")
