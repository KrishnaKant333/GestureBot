# GestureBot — Architecture

## Overview

GestureBot converts hand gestures into commands for a virtual robot. The system has four main parts:

1. **Frontend:** dashboard, camera interface, controls and simulator.
2. **Inference backend:** receives frames, runs the custom CNN and returns predictions.
3. **Command handling:** validates predictions and applies safety rules.
4. **Simulation:** updates and renders the robot state.

## Current local data flow

```text
Camera
  |
  v
FastAPI camera capture (OpenCV)
  |---> MJPEG preview ---> Next.js camera panel
  |
  `---> Latest frame ---> PyTorch CNN
                          |
                          v
                    WebSocket prediction
                          |
                          v
                   Gesture control hook
                          |
                          v
                   Robot simulation
```

Keyboard and on-screen controls also control the simulator. Emergency stop takes priority over movement.

## Gesture classes

| Label | Command |
|---|---|
| `stop` | Stop |
| `backward` | Reverse |
| `forward` | Move forward |
| `left` | Turn left |
| `right` | Turn right |
| `neutral` | No movement |

Confidence and stability checks filter predictions before they control the simulator. If predictions become unavailable or unsafe, movement should stop.

## Technologies

- **Next.js, React, TypeScript:** user interface and client-side simulation.
- **Canvas API:** robot and environment rendering.
- **FastAPI:** HTTP endpoints and WebSocket connection.
- **OpenCV:** local camera capture and frame handling.
- **PyTorch:** custom CNN inference.
- **uv:** Python dependency and environment management.

## Deployment direction

The current local backend opens a camera attached to the machine running FastAPI. That works for local development, but a cloud server cannot access a visitor's webcam.

For public deployment, camera access must move to the browser using `navigator.mediaDevices.getUserMedia()`. The browser will send frames to the backend for CNN inference, and predictions will return over a secure WebSocket (`wss://`). The CNN and simulator can remain in place.

## Safety

The current application is a software simulation. Emergency stop and prediction timeouts protect the simulated robot, but they are not a substitute for independent hardware safety systems.
