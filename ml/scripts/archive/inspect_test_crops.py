
from pathlib import Path
from PIL import Image, ImageDraw

from data_transforms import GestureCrop

DATASET = Path("dataset")
CLASSES = [
    "stop",
    "backward",
    "forward",
    "left",
    "right",
    "neutral",
]

cropper = GestureCrop()

output = Path("models/v4/test_crop_audit")
output.mkdir(parents=True, exist_ok=True)

for class_name in CLASSES:
    class_dir = DATASET / class_name

    # Inspect only Session 4 test images.
    samples = sorted(class_dir.glob("session4_*.jpg"))[:8]

    if not samples:
        print(f"No Session 4 samples found for {class_name}")
        continue

    thumbnails = []

    for path in samples:
        image = Image.open(path).convert("RGB")
        cropped = cropper(image)
        cropped.thumbnail((180, 180))
        thumbnails.append((path.name, cropped.copy()))

    sheet = Image.new("RGB", (180 * 4, 220 * 2), "#202020")
    draw = ImageDraw.Draw(sheet)

    for index, (name, image) in enumerate(thumbnails):
        x = (index % 4) * 180
        y = (index // 4) * 220

        sheet.paste(image, (x, y))
        draw.text((x + 4, y + 185), name, fill="white")

    sheet.save(output / f"{class_name}_session4.jpg")

    print(f"Saved audit: {class_name}")

print("Session 4 crop audit completed.")
