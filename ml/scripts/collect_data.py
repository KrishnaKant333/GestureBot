import argparse
from pathlib import Path

import cv2

import time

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
    parser.add_argument(
        "--session",
        type=str,
        default="session1",
        help="Dataset recording session identifier"
    )
    args = parser.parse_args()
    session_id = args.session
    create_dataset_directories()
    camera = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    if not camera.isOpened():
        print("DirectShow failed. Trying default camera backend...")
        camera.release()
        camera = cv2.VideoCapture(args.camera)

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

    consecutive_failures = 0
    MAX_CAMERA_FAILURES = 30

    capture_active = False
    capture_interval = 0.35
    next_capture_time = 0

    SESSION_TARGET = 100
    session_capture_count = 0
    while True:
        success, frame = camera.read()

        if not success:
            consecutive_failures += 1
            print(
                f"Camera read failed: "
                f"{consecutive_failures}/{MAX_CAMERA_FAILURES}"
            )

            key = cv2.waitKey(100) & 0xFF
            if key == ord("q"):
                print("Collector stopped by user.")
                break

            if consecutive_failures >= MAX_CAMERA_FAILURES:
                print("Camera unavailable. Stopping collector.")
                break

            continue

        consecutive_failures = 0

        capture_frame = frame.copy()
        frame = cv2.flip(frame, 1)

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
            if not capture_active:
                capture_active = True
                session_capture_count = 0
                next_capture_time = time.time()

                print(f"Starting capture: {selected_gesture}")

        elif key == ord(" ") and selected_gesture is None:
            print("Select a gesture class first")

        if capture_active and time.time() >= next_capture_time:
            folder = DATASET_DIRECTORY / selected_gesture
            image_number = session_capture_count + 1
            filename = (f"{session_id}_{selected_gesture}_{image_number:04d}.jpg")
            image_path = folder/filename
            saved = cv2.imwrite(str(image_path), capture_frame)

            if saved:
                session_capture_count += 1
                print(
                    f"{selected_gesture} : "
                    f"{session_capture_count}/{SESSION_TARGET}"
                )

            next_capture_time = time.time() + capture_interval
            if session_capture_count >= SESSION_TARGET:
                capture_active = False
                print(f"Finished Collecting {selected_gesture}.")

        if key in GESTURES:
            capture_active = False
            selected_gesture = GESTURES[key]
            print(f"Selected gesture: {selected_gesture}")

    camera.release()
    cv2.destroyAllWindows()

    print("\nDataset collection session ended.")

if __name__ == "__main__":
    main()