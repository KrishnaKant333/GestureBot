import asyncio

import cv2 

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.inference import GestureInference

app = FastAPI(
    title="GestureBot API",
    description="Backend API for GestureBot",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins = ["http://localhost:3000", "http://127.0.0.1:3000"],
    # next js ka url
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

@app.get("/")
def home():
    return {
        "message" : "GestureBot backend is running",
        "version" : "0.2.0",
    }

@app.get("/health")
def health_check():
    return{
        "status" : "healthy"
    }

@app.websocket("/ws/gestures")
async def gesture_stream(websocket: WebSocket):
    await websocket.accept()

    camera = None

    try:
        model = await asyncio.to_thread(get_predictor)

        camera = await asyncio.to_thread(
            cv2.VideoCapture,
            1,
            cv2.CAP_DSHOW,
        )

        if not camera.isOpened():
            await asyncio.to_thread(camera.release)

            camera = await asyncio.to_thread(
                cv2.VideoCapture,
                1,
            )

        if not camera.isOpened():
            await websocket.send_json({
                "type" : "error",
                "message" : "Unable to open droidcam at camera index 1",
            })
            await websocket.close(code=1011)
            return

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        print("Droidcam connected. Starting Inference")

        await websocket.send_json({
            "type":"status",
            "status" : "connected",
            "message": "Inference stream started"
        })

        while True:
            success, frame = await asyncio.to_thread(camera.read)

            if not success:
                await websocket.send_json({
                    "type": "error",
                    "message" : "Camera frame could not be read."
                })
                break

            prediction = await asyncio.to_thread(
                model.predict,
                frame,
            )

            await websocket.send_json({
                "type" : "prediction",
                **prediction,
            })

            await asyncio.sleep(0.08)

    except WebSocketDisconnect:
        print("Gesture Websocket disconnected.")

    except Exception as error:
        print(f"Gesture inference error : {error}")

        try:
            await websocket.send_json({
                "type" : "error",
                "message" : str(error),
            })
            await websocket.close(code=1011)
        except Exception:
            pass

    finally:
        if camera is not None:
            await asyncio.to_thread(camera.release)

        print("Gesture camera stream stopped")