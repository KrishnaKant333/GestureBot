import asyncio
import base64

import cv2

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.inference import GestureInference


app = FastAPI(
    title="GestureBot API",
    description="Vision-controlled robot simulation backend",
    version="0.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

predictor = None


def get_predictor():
    global predictor

    if predictor is None:
        predictor = GestureInference()

    return predictor


def open_camera(index: int):
    camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)

    if not camera.isOpened():
        camera.release()
        camera = cv2.VideoCapture(index)

    if not camera.isOpened():
        camera.release()
        return None

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    # Discard initial buffered frames.
    for _ in range(3):
        camera.read()

    return camera


def discover_cameras(max_index: int = 5):
    available = []

    for index in range(max_index + 1):
        camera = open_camera(index)

        if camera is None:
            continue

        success, frame = camera.read()

        if success and frame is not None:
            height, width = frame.shape[:2]

            available.append({
                "index": index,
                "name": f"Camera {index}",
                "width": width,
                "height": height,
            })

        camera.release()

    return available


def encode_preview(frame):
    preview = cv2.resize(
        frame,
        (480, 360),
        interpolation=cv2.INTER_AREA,
    )

    success, encoded = cv2.imencode(
        ".jpg",
        preview,
        [cv2.IMWRITE_JPEG_QUALITY, 65],
    )

    if not success:
        return None

    image_base64 = base64.b64encode(
        encoded.tobytes()
    ).decode("ascii")

    return f"data:image/jpeg;base64,{image_base64}"


@app.get("/")
def home():
    return {
        "message": "GestureBot backend is running",
        "version": "0.3.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "model": "GestureBot V5",
    }


@app.get("/api/cameras")
def list_cameras():
    return {
        "cameras": discover_cameras(),
    }


@app.websocket("/ws/gestures")
async def gesture_stream(
    websocket: WebSocket,
    camera_index: int = Query(default=0, ge=0, le=5),
):
    await websocket.accept()

    camera = None

    try:
        model = await asyncio.to_thread(get_predictor)

        camera = await asyncio.to_thread(
            open_camera,
            camera_index,
        )

        if camera is None:
            await websocket.send_json({
                "type": "error",
                "message": f"Camera {camera_index} could not be opened.",
            })
            await websocket.close(code=1011)
            return

        await websocket.send_json({
            "type": "status",
            "status": "connected",
            "camera_index": camera_index,
            "message": "Camera and V5 inference connected.",
        })

        frame_count = 0

        while True:
            success, frame = await asyncio.to_thread(camera.read)

            if not success or frame is None:
                await websocket.send_json({
                    "type": "error",
                    "message": "Camera frame could not be read.",
                })
                break

            prediction = await asyncio.to_thread(
                model.predict,
                frame,
            )

            message = {
                "type": "prediction",
                **prediction,
            }

            # Send a smaller preview every third prediction.
            if frame_count % 3 == 0:
                preview = await asyncio.to_thread(
                    encode_preview,
                    frame,
                )

                if preview:
                    message["preview"] = preview

            await websocket.send_json(message)

            frame_count += 1

            # Keep the stream responsive without overwhelming the CPU.
            await asyncio.sleep(0.08)

    except WebSocketDisconnect:
        print("Gesture WebSocket disconnected.")

    except Exception as error:
        print(f"Gesture stream error: {error}")

        try:
            await websocket.send_json({
                "type": "error",
                "message": str(error),
            })
            await websocket.close(code=1011)
        except Exception:
            pass

    finally:
        if camera is not None:
            await asyncio.to_thread(camera.release)

        print(f"Camera {camera_index} released.")
