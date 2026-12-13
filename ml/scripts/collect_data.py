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

def get_next_image_number(gesture:str, session_id:int) -> int:
    """Find next unused filename for this session and gesture."""
    folder = DATASET_DIRECTORY / gesture
    prefix = f"{session_id}_{gesture}_"

    existing_numbers = []

    for path in folder.glob(f"{prefix}"):
        try:
            number = int(path.stem.removeprefix(prefix))
            existing_numbers.append(number)
        except ValueError:
            continue

    return max(existing_numbers, default=0) + 1

def draw_text(frame, text, position, color=(255,255,255), scale=0.55, thickness=1):
    cv2.putText(
        frame,
        text,
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        thickness,
        cv2.LINE_AA,
    )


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

    parser.add_argument(
        "--target",
        type=int,
        default=100,
        help="Images to capture per gesture.",
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=0.7,
        help="Seconds before captured images",
    )

    parser.add_argument(
        "--countdown",
        type=int,
        default=3.0,
        help="Delay after pressing SPACE before capture",
    )
    
    args = parser.parse_args()

    if args.target <= 0 or args.interval <= 0 or args.countdown < 0 :
        parser.error("Target and interval must be positive; countdown can not be negative.")

    session_id = args.session
    create_dataset_directories()
    camera = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    if not camera.isOpened():
        print("DirectShow failed. Trying default camera backend...")
        camera.release()
        camera = cv2.VideoCapture(args.camera)

    if not camera.isOpened():
        print("Unable to open camera")
        return

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    selected_gesture = None

    capture_active = False
    countdown_active = False

    countdown_end = 0.0
    next_capture_time = 0.0

    capture_interval = args.interval
    session_capture_count = 0
    next_image_number = 1

    consecutive_failures = 0
    max_camera_failure = 30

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
    print("------------------------------------")
    print(f"Session : {session_id}")
    print(f"Target : {args.target} images per gesture")
    print(f"Capture Interval : {capture_interval}s")
    print(f"Countdown : {args.countdown}s\n")

    try: 
        while True:
            success, frame = camera.read()

            if not success:
                consecutive_failures += 1
                print(
                    f"Camera read failed: "
                    f"{consecutive_failures}/{max_camera_failure}"
                )

                key = cv2.waitKey(100) & 0xFF
                if key == ord("q"):
                    print("Collector stopped by user.")
                    break

                if consecutive_failures >= max_camera_failure:
                    print("Camera unavailable. Stopping collector.")
                    break

                continue

            consecutive_failures = 0

            capture_frame = frame.copy()
            frame = cv2.flip(frame, 1)

            draw_text(
                frame,
                f"Selected : {selected_gesture or 'None'}",
                (15,30),
                (0, 255, 0),
                0.7,
                2
            )
            y_position = 65

            for gesture in GESTURES.values():
                count = get_image_count(gesture)

                draw_text(
                    frame,
                    f"{gesture}: {count}",
                    (15, y_position),
                    (255, 255, 255),
                    0.45,
                )

                y_position += 25

            if countdown_active:
                remaining = max(0.0, countdown_end - time.monotonic())
                countdown_number = int(remaining) + (
                    1 if remaining % 1 > 0 else 0
                )

                draw_text(
                    frame,
                    f"Get ready : {countdown_number}",
                    (100, 240),
                    (0,255,255),
                    1.3,
                    3,
                )

                if remaining <= 0:
                    countdown_active = False
                    capture_active = True
                    next_capture_time = time.monotonic()

                    print(f"\nStarted capturing {selected_gesture}")

            if capture_active:
                draw_text(
                    frame,
                    f"Capturing : {session_capture_count}/{args.target}",
                    (15,430),
                    (0,255,0),
                    0.7,
                    2,
                )

            elif not capture_active:
                draw_text(
                    frame,
                    "1-6 : Select | SPACE : Capture | Q : Quit",
                    (15, 460),
                    (0, 255, 255),
                    0.45,
                    1
                )

            cv2.imshow("GestureBot Dataset Collector", frame)

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                print("Collector stopped by user.")
                break

            if key in GESTURES:
                capture_active = False
                countdown_active = False

                selected_gesture = GESTURES[key]
                session_capture_count = 0
                next_image_number = get_next_image_number(
                    selected_gesture,
                    session_id,
                )
                print(f"Selected gesture: {selected_gesture}")

            elif key == ord(" ") and not capture_active and not countdown_active:
                if selected_gesture is None:
                    print("Select a gesture class first")
                else:
                    session_capture_count = 0
                    next_image_number = get_next_image_number(
                                        selected_gesture,
                                        session_id,
                                    )

                    countdown_active = True
                    countdown_end = time.monotonic() + args.countdown

                    print(
                        f"Preparing to capture {selected_gesture}"
                        f"{args.countdown} seconds!"
                    )

            if capture_active and time.monotonic() >= next_capture_time:
                folder = DATASET_DIRECTORY / selected_gesture

                filename = (f"{session_id}_{selected_gesture}_{next_image_number:04d}.jpg")
                image_path = folder/filename
                saved = cv2.imwrite(str(image_path), capture_frame)

                if saved:
                    session_capture_count += 1
                    next_image_number += 1
                    print(
                        f"{selected_gesture} : "
                        f"{session_capture_count}/{args.target}"
                    )

                next_capture_time = time.monotonic() + capture_interval
                if session_capture_count >= args.target:
                    capture_active = False
                    print(f"Finished Collecting {selected_gesture} for {session_id}")
    finally:
        camera.release()
        cv2.destroyAllWindows()

    print("\nDataset collection session ended.")

if __name__ == "__main__":
    main()