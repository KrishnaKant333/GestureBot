import argparse
from pathlib import Path

import cv2

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_DIRECTORY = PROJECT_ROOT / "dataset"

GESTURES = {
    ord("1") : "stop",
    ord("2") : "backward",
    ord("3") : "forward",
    ord("4") : "left",
    ord("5") : "right",
    ord("6") : "neutral",
}

def create_dataset_directories():
    """Create a dataset directory for every gesture class."""
    for gesture in GESTURES.values():
        (DATASET_DIRECTORY/gesture).mkdir(parents=True,exist_ok=True)

def get_image_count(gesture: str) -> int:
    """Count existing images for a gesture."""
    folder = DATASET_DIRECTORY / gesture

    return len([
        path for path in folder.iterdir()
        if path.suffix.lower() in {".jpg", ".jpeg", ".png"}
    ])

def main():
    parser = argparse.ArgumentParser(
        description="Gesturebot dataset collection tool"
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Camera device index (default: 0)"
    )
    args = parser.parse_args()
    create_dataset_directories()
    camera = cv2.VideoCapture(args.camera)
    if not camera.isOpened():
        print(f"Error: Could not open camera index {args.camera}.")
        print(f"Try another index, such as --camera 1.")
        return

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    selected_gesture = None

    print("\nGestureBot dataset collector")
    print("------------------------------------")
    print("1 - STOP")
    print("2 - BACKWARD")
    print("3 - FORWARD")
    print("4 - LEFT")
    print("5 - RIGHT")
    print("6 - NEUTRAL")
    print("SPACE - Capture Image")
    print("Q - Quit\n")

    while True:
        success, frame = camera.read()

        if not success:
            print("Error : Unable to read camera frame.")
            break

        frame = cv2.flip(frame, 1)
        capture_frame = frame.copy()

        cv2.putText(
            frame,
            f"Selected : {selected_gesture or 'None'}",
            (15,30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )
        y_position = 65

        for gesture in GESTURES.values():
            count = get_image_count(gesture)

            cv2.putText(
                frame,
                f"{gesture}: {count}",
                (15, y_position),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (255, 255, 255),
                1
            )

            y_position += 25

        cv2.putText(
            frame,
            "1-6 : Select | SPACE : Capture | Q : Quit",
            (15, 460),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (0, 255, 255),
            1
        )

        cv2.imshow("GestureBot Dataset Collector", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        if key in GESTURES:
            selected_gesture = GESTURES[key]
            print(f"Selected gesture: {selected_gesture}")

        elif key == ord(" ") and selected_gesture is not None:
            folder = DATASET_DIRECTORY / selected_gesture
            image_number = get_image_count(selected_gesture) + 1

            filename = f"{selected_gesture}_{image_number:04d}.jpg"
            image_path = folder / filename

            saved = cv2.imwrite(str(image_path), capture_frame)

            if saved:
                print(f"Saved: {image_path}")
            else:
                print(f"Failed to save : {image_path}")
        elif key == ord(" ") and selected_gesture is None:
            print("Select a gesture class first")

    camera.release()
    cv2.destroyAllWindows()

    print("\nDataset collection session ended.")

if __name__ == "__main__":
    main()