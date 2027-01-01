# GestureBot — Development Log

**Project:** Vision-controlled robot command and simulation system

## Completed

- Set up a unified repository with Next.js frontend and FastAPI backend.
- Built a 2D Canvas robot simulator.
- Added forward/reverse movement, rotation, keyboard and on-screen controls.
- Added boundaries, static obstacles and collision handling.
- Added emergency stop, resume and reset.
- Added position, orientation and movement telemetry.
- Trained a custom six-class gesture CNN (V5, legacy).
- Integrated local OpenCV camera capture, MJPEG preview and WebSocket predictions.
- Added MediaPipe hand-landmark gesture recognition as the active development inference path (rule-based on landmarks).
- Stabilized camera access by sharing one capture source.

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

- Active development inference uses MediaPipe hand landmarks (rule-based gesture mapping). The custom CNN code/checkpoints remain in the repo for reference.
- Backend camera capture is currently intended for local development.
- The prototype controls a virtual robot only. Physical hardware integration requires additional safety controls.
