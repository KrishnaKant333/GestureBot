from pathlib import Path
from PIL import Image

from data_transforms import GestureCrop

dataset = Path("dataset")

cropper = GestureCrop()

samples = [
    dataset / "forward" / "session1_forward_0001.jpg",
    dataset / "stop" / "session1_stop_0001.jpg",
    dataset / "neutral" / "session1_neutral_0001.jpg",
]

output = Path("models/preprocessing_preview")
output.mkdir(parents=True, exist_ok=True)

for path in samples:
    image = Image.open(path).convert("RGB")
    cropped = cropper(image)

    cropped.save(output/f"{path.stem}_cropped.jpg")

    print(
        f"{path.name}: "
        f"{image.size} -> {cropped.size}"
    )

print("Preprocessing preview generated.")