
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = PROJECT_ROOT / "dataset" / "dataset_split.json"

OUTPUT_PATH = (
    PROJECT_ROOT
    / "models"
    / "v5"
    / "evaluation"
    / "session11_neutral_contact_sheet.png"
)

CELL_WIDTH = 192
CELL_HEIGHT = 160
COLUMNS = 5

manifest = json.loads(
    MANIFEST_PATH.read_text(encoding="utf-8")
)

neutral_records = [
    record
    for record in manifest["test"]
    if record["label"] == "neutral"
]

random.seed(42)
random.shuffle(neutral_records)

rows = (len(neutral_records) + COLUMNS - 1) // COLUMNS

sheet = Image.new(
    "RGB",
    (COLUMNS * CELL_WIDTH, rows * CELL_HEIGHT),
    "white",
)

draw = ImageDraw.Draw(sheet)

for index, record in enumerate(neutral_records):

    image_path = PROJECT_ROOT / record["image"]

    image = Image.open(image_path).convert("RGB")
    image.thumbnail((CELL_WIDTH - 8, CELL_HEIGHT - 30))

    x = (index % COLUMNS) * CELL_WIDTH
    y = (index // COLUMNS) * CELL_HEIGHT

    sheet.paste(image, (x + 4, y + 4))

    draw.text(
        (x + 5, y + CELL_HEIGHT - 22),
        Path(record["image"]).name,
        fill="black",
    )

OUTPUT_PATH.parent.mkdir(
    parents=True,
    exist_ok=True,
)

sheet.save(OUTPUT_PATH)

print(f"Contact sheet saved: {OUTPUT_PATH}")
print(f"Images inspected: {len(neutral_records)}")
