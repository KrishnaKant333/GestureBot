import json
import random
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "dataset" / "dataset_split.json"
OUTPUT = ROOT / "models" / "dataset_inspection"

CLASSES = [
    "stop", "backward", "forward",
    "left", "right", "neutral"
]

SESSIONS = [
    "session1", "session2", "session3",
    "session4",
    "session5", "session6", "session7",
]
SAMPLE_COUNT = 8
THUMB_SIZE = (140, 140)

def main():
    random.seed(42)
    manifest = json.loads(
        MANIFEST.read_text(encoding="utf-8")
    )
    records = (
        manifest["train"] + manifest["validate"] + manifest["test"]
    )

    OUTPUT.mkdir(parents=True, exist_ok=True)
    for class_name in CLASSES:

        sheet = Image.new(
            "RGB",
            (SAMPLE_COUNT * THUMB_SIZE[0], len(SESSIONS) * 170 + 55),
            "#202020",
        )

        draw = ImageDraw.Draw(sheet)

        draw.text((10, 10), f"CLASS: {class_name.upper()}", fill="white")

        for row, session in enumerate(SESSIONS):
            samples = [
                item for item in records
                if item["label"] == class_name
                and item["session"] == session
            ]
            samples = random.sample(
                samples,
                min(SAMPLE_COUNT, len(samples)),
            )

            draw.text(
                (5, 55 + row * 170),
                session.upper(),
                fill="#cccccc",
            )

            for col, record in enumerate(samples):
                image = Image.open(
                    ROOT / record["image"]
                ).convert("RGB")

                image.thumbnail(THUMB_SIZE)

                x = col * THUMB_SIZE[0]
                y = 75 + row * 170

                sheet.paste(image, (x,y))

        output_path = OUTPUT / f"{class_name}.jpg"
        sheet.save(output_path, quality=90)

        print(f"Created: {output_path}")

if __name__ == "__main__":
    main()
