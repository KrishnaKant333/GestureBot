import asyncio
import glob
import platform
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

import cv2
from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from backend.inference import GestureInference


# Fallback when no platform-specific discovery is available.
FALLBACK_CAMERA_OPTIONS = [
    {"index": 0, "name": "Camera 0 (default)"},
    {"index": 1, "name": "Camera 1"},
    {"index": 2, "name": "Camera 2"},
]


def discover_cameras():
    """Return usable camera capture devices.

    On Linux, V4L2 exposes metadata nodes as separate /dev/videoN entries
    (e.g. a webcam may publish both video0 capture and video1 metadata).
    Metadata nodes cannot capture frames and fail with errors like
    'VIDIOC_G_INPUT: Inappropriate ioctl for device'. We filter them out by
    only keeping V4L2 nodes whose sysfs index is 0 (the primary capture node).
    """
    if platform.system() == "Linux":
        cameras = []
        for device_path in sorted(glob.glob("/dev/video*")):
            try:
                index = int(Path(device_path).name.replace("video", ""))
            except ValueError:
                continue

            sysfs = Path(f"/sys/class/video4linux/video{index}")
            name_path = sysfs / "name"
            index_path = sysfs / "index"
            if not name_path.exists():
                continue

            name = name_path.read_text(encoding="utf-8", errors="ignore").strip() or f"Camera {index}"
            try:
                node_index = int(index_path.read_text().strip()) if index_path.exists() else 0
            except ValueError:
                node_index = 0

            # Skip non-capture V4L2 metadata nodes (typically index 1).
            if node_index != 0:
                continue

            cameras.append({"index": index, "name": name})

        if cameras:
            # Keep a stable default-first ordering.
            cameras.sort(key=lambda item: item["index"])
            cameras[0] = {**cameras[0], "name": f"{cameras[0]['name']} (default)"}
            return cameras

    return list(FALLBACK_CAMERA_OPTIONS)


def open_camera(index: int):
    """Open one camera. Only SharedCamera should call this function."""
    if platform.system() == "Windows":
        camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not camera.isOpened():
            camera.release()
            camera = cv2.VideoCapture(index)
    elif platform.system() == "Linux":
        camera = cv2.VideoCapture(index, cv2.CAP_V4L2)
        if not camera.isOpened():
            camera.release()
            camera = cv2.VideoCapture(index)
    else:
        camera = cv2.VideoCapture(index)

    if not camera.isOpened():
        camera.release()
        return None

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    # Warm up the driver and discard a few stale startup frames.
    for _ in range(3):
        ok, _ = camera.read()
        if not ok:
            break

    return camera


class SharedCamera:
    """One capture device and one capture thread shared by preview + inference."""

    def __init__(self):
        self.condition = threading.Condition()
        self.lifecycle_lock = threading.Lock()
        self.capture = None
        self.camera_index = None
        self.thread = None
        self.stop_event = threading.Event()
        self.frame = None
        self.sequence = 0
        self.clients = 0
        self.last_error = None
        self.generation = 0

    def acquire(self, index: int, *, force: bool = False):
        # Serialize open/close operations. Never open a second device while
        # the old capture thread is still using its VideoCapture object.
        with self.lifecycle_lock:
            with self.condition:
                if self.capture is not None and self.camera_index == index:
                    self.clients += 1
                    return self.camera_index, self.generation

                # If a different camera is requested, switch cleanly. This avoids
                # the stale-client lock when the frontend changes cameras and old
                # MJPEG/WS connections are still draining.
                if self.capture is not None and self.camera_index != index:
                    # Detach old clients; old loops will exit as capture is
                    # stopped/replaced and release_client() is generation-aware.
                    self.clients = 0
                    self.stop_event.set()
                    self.condition.notify_all()

            self._stop_capture()

            capture = open_camera(index)
            if capture is None:
                raise RuntimeError(
                    f"Camera {index} could not be opened. Check that it is connected "
                    "and not being used by another application."
                )

            with self.condition:
                self.capture = capture
                self.camera_index = index
                self.frame = None
                self.sequence = 0
                self.last_error = None
                self.clients = 1
                self.generation += 1
                generation = self.generation
                self.stop_event.clear()
                self.thread = threading.Thread(
                    target=self._capture_loop,
                    name=f"gesturebot-camera-{index}",
                    daemon=True,
                )
                self.thread.start()
                return self.camera_index, generation

    def _capture_loop(self):
        while not self.stop_event.is_set():
            # The capture object is owned by this thread while the loop runs.
            capture = self.capture
            if capture is None:
                break

            ok, frame = capture.read()

            with self.condition:
                if ok and frame is not None:
                    self.frame = frame
                    self.sequence += 1
                    self.last_error = None
                else:
                    self.last_error = "Camera frame could not be read."
                self.condition.notify_all()

            if not ok:
                time.sleep(0.05)

    def latest(self):
        with self.condition:
            return (
                self.frame.copy() if self.frame is not None else None,
                self.sequence,
                self.generation,
            )

    def wait_for_frame(self, after_sequence: int, timeout: float = 1.0, generation: int | None = None):
        with self.condition:
            self.condition.wait_for(
                lambda: self.sequence > after_sequence
                or self.last_error is not None
                or self.stop_event.is_set()
                or (generation is not None and generation != self.generation),
                timeout=timeout,
            )

            if generation is not None and generation != self.generation:
                return None, self.sequence, self.generation

            if self.last_error:
                raise RuntimeError(self.last_error)

            if self.frame is None or self.sequence <= after_sequence:
                return None, self.sequence, self.generation

            return self.frame.copy(), self.sequence, self.generation

    def release_client(self, generation: int | None = None):
        with self.condition:
            # Ignore stale releases from clients that belonged to a previous
            # camera generation (camera switching replaces the active capture).
            if generation is not None and generation != self.generation:
                return
            self.clients = max(0, self.clients - 1)
            # Keep the selected camera warm. It is closed on camera switch
            # or application shutdown, not between preview and inference.

    def _stop_capture(self):
        with self.condition:
            thread = self.thread
            capture = self.capture
            self.stop_event.set()
            self.condition.notify_all()

        # Wait for the reader to leave capture.read() before releasing the
        # native VideoCapture handle. This avoids a read/release race.
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)

        with self.condition:
            # Do not release a handle underneath a still-running native read.
            if thread is not None and thread.is_alive():
                raise RuntimeError(
                    "Camera capture did not stop cleanly. Close other camera "
                    "applications and restart the backend."
                )

            self.capture = None
            self.camera_index = None
            self.thread = None
            self.frame = None
            self.sequence = 0
            self.last_error = None
            self.clients = 0

        if capture is not None:
            capture.release()

    def active_index(self):
        with self.condition:
            return self.camera_index

    def shutdown(self):
        with self.lifecycle_lock:
            self._stop_capture()


camera_manager = SharedCamera()
predictor = None
predictor_lock = threading.Lock()


def get_predictor():
    global predictor
    with predictor_lock:
        if predictor is None:
            predictor = GestureInference()
        return predictor


def encode_jpeg(frame, quality: int = 70):
    ok, encoded = cv2.imencode(
        ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality]
    )
    return encoded.tobytes() if ok else None


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await asyncio.to_thread(camera_manager.shutdown)


app = FastAPI(
    title="GestureBot API",
    description="Vision-controlled robot simulation backend",
    version="0.5.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "GestureBot backend is running", "version": "0.5.0"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "model": "GestureBot MediaPipe"}


@app.get("/api/cameras")
def list_cameras():
    # Discover usable capture devices only (filters out Linux V4L2 metadata nodes).
    cameras = discover_cameras()
    active = camera_manager.active_index()
    return {
        "cameras": [
            {**camera, "active": camera["index"] == active}
            for camera in cameras
        ]
    }


@app.get("/api/camera/stream")
async def camera_preview_stream(
    camera_index: int = Query(default=0, ge=0),
):
    generation = None
    try:
        _, generation = await asyncio.to_thread(camera_manager.acquire, camera_index)
    except RuntimeError as error:
        return {"error": str(error)}

    async def generate() -> AsyncIterator[bytes]:
        last_sequence = -1
        try:
            while True:
                frame, sequence, current_generation = camera_manager.latest()
                if generation is not None and current_generation != generation:
                    break
                if frame is None or sequence == last_sequence:
                    await asyncio.sleep(0.02)
                    continue

                last_sequence = sequence
                jpeg = await asyncio.to_thread(encode_jpeg, frame, 70)
                if jpeg is None:
                    continue

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    b"Cache-Control: no-cache\r\n\r\n"
                    + jpeg
                    + b"\r\n"
                )
        except asyncio.CancelledError:
            # Client disconnected / switched cameras.
            pass
        finally:
            camera_manager.release_client(generation)

    return StreamingResponse(
        generate(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.websocket("/ws/gestures")
async def gesture_stream(
    websocket: WebSocket,
    camera_index: int = Query(default=0, ge=0),
):
    await websocket.accept()
    generation = None

    try:
        _, generation = await asyncio.to_thread(camera_manager.acquire, camera_index)
        model = await asyncio.to_thread(get_predictor)

        await websocket.send_json({
            "type": "status",
            "status": "connected",
            "camera_index": camera_index,
            "message": "Shared camera and MediaPipe inference connected.",
        })

        last_sequence = 0
        while True:
            frame, sequence, current_generation = await asyncio.to_thread(
                camera_manager.wait_for_frame, last_sequence, 1.0, generation
            )

            if generation is not None and current_generation != generation:
                break

            if frame is None:
                continue

            last_sequence = sequence
            prediction = await asyncio.to_thread(model.predict, frame)

            await websocket.send_json({
                "type": "prediction",
                **prediction,
            })

    except WebSocketDisconnect:
        print("Gesture WebSocket disconnected.")
    except Exception as error:
        print(f"Gesture stream error: {error}")
        try:
            await websocket.send_json({"type": "error", "message": str(error)})
            await websocket.close(code=1011)
        except Exception:
            pass
    finally:
        if generation is not None:
            camera_manager.release_client(generation)
        print(f"Gesture camera client {camera_index} released.")
