from pathlib import Path

import cv2
import numpy as np
import torch

from ml.models.gesture_cnn import GestureCNN

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = PROJECT_ROOT / "ml" / "models" / "v6" /"gesture_cnn_v6.pth"

class GestureInference:
    def __init__(self):
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Checkpoint not found : {MODEL_PATH}"
            )

        self.device = torch.device("cpu")

        checkpoint = torch.load(
            MODEL_PATH,
            map_location=self.device,
            weights_only=True,
        )

        self.classes = checkpoint["classes"]
        self.image_size = checkpoint["image_size"]

        if checkpoint.get("preprocessing") != "full_frame_resize":
            raise ValueError(
                "Unexpected processing config incheckpoint"
            )

        self.model = GestureCNN(
            num_classes=len(self.classes)
        ).to(self.device)

        self.model.load_state_dict(
            checkpoint["model_state_dict"]
        )

        self.model.eval()

        self.class_to_command = {
            "stop" : "STOP",
            "backward" : "BACKWARD",
            "forward" : "FORWARD",
            "left" : "LEFT",
            "right" : "RIGHT",
            "neutral" : "STOP",
        }

        print("GestureBot checkpoint loaded successfully.")
        print(f"Classes : {self.classes}")
        print(f"Input size : {self.image_size}x{self.image_size}")

    def predict(self, frame: np.array) -> dict:
        """
        Accept OpenCV BGR frame and return a prediction
        """

        if frame is None or frame.size == 0:
            raise ValueError("Received empty camrera frame.")

        # for v5 has full frame resizing 
        resized = cv2.resize(
            frame,
            (self.image_size, self.image_size),
            interpolation=cv2.INTER_LINEAR,
        )

        # opencv bgr to rgb

        rgb = cv2.cvtColor(
            resized,
            cv2.COLOR_BGR2RGB,
        )

        # convert hwc uint8 to chw float32 [0,1]
        image = rgb.astype(np.float32) / 255.0
        image = np.transpose(image, (2,0,1))

        # normalization match (mean, std = 0.5)
        image = (image - 0.5) / 0.5

        tensor = torch.from_numpy(
            np.ascontiguousarray(image)
        ).unsqueeze(0).to(self.device)

        with torch.inference_mode():
            logits = self.model(tensor)
            probabilities = torch.softmax(logits, dim=1)

        confidence, predicted_index = probabilities.max(dim=1)

        gesture = self.classes[predicted_index.item()]
        confidence_value = float(confidence.item())

        scores = probabilities[0].cpu().numpy()

        top_indices = np.argsort(scores)[::-1][:3]

        top_predictions = [
            {
                "gesture": self.classes[int(index)],
                "confidence": round(float(scores[index]) * 100, 2),
            }
            for index in top_indices
        ]

        return{
            "gesture" : gesture,
            "confidence" : confidence_value,
            "confidence_percent" : round(
                confidence_value * 100,2
            ),
            "command" : self.class_to_command[gesture],
            "top_predictions" : top_predictions,
        }