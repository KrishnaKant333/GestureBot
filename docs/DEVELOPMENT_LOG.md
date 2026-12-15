# GestureBot — Development Log

**Project:** Vision-controlled robot command and simulation system

## Completed

- Set up a unified repository with Next.js frontend and FastAPI backend.
- Built a 2D Canvas robot simulator.
- Added forward/reverse movement, rotation, keyboard and on-screen controls.
- Added boundaries, static obstacles and collision handling.
- Added emergency stop, resume and reset.
- Added position, orientation and movement telemetry.
- Trained a custom six-class gesture CNN (V5).
- Integrated local OpenCV camera capture, MJPEG preview and WebSocket predictions.
- Stabilized camera access by limiting the device picker to Camera 0 and Camera 1 and sharing one capture source.

## Gesture labels

`stop` · `backward` · `forward` · `left` · `right` · `neutral`

## Next steps

1. Move camera capture into the browser for public deployment.
2. Send browser frames to FastAPI for CNN inference.
3. Test the frame and prediction pipeline locally.
4. Prepare production dependencies and model delivery.
5. Deploy the backend and frontend.
6. Test camera permissions, WebSockets, reconnects and safe-stop behaviour in production.

## Notes

- The project uses a custom-trained CNN, not MediaPipe hand landmarks.
- Backend camera capture is currently intended for local development.
- The prototype controls a virtual robot only. Physical hardware integration requires additional safety controls.
