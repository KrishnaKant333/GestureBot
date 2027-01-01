<div align="center">

# GestureBot

### Vision-Controlled Robot Command & Simulation System

A software-first robotics project that turns hand gestures into commands for a virtual mobile robot, powered by a custom-trained CNN and a browser-based 2D simulator.

<br/>

![Next.js](https://img.shields.io/badge/Next.js-Framework-black?logo=next.js)
![React](https://img.shields.io/badge/React-UI-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-Typed-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-CNN-EE4C2C?logo=pytorch&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?logo=opencv&logoColor=white)

<br/>

**Custom CNN · Real-time predictions · 2D robot simulation**

</div>

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Interface Preview](#interface-preview)
- [How It Works](#how-it-works)
- [Gesture Commands](#gesture-commands)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Backend API](#backend-api)
- [Model Information](#model-information)
- [Safety](#safety)
- [Project Status](#project-status)
- [Roadmap](#roadmap)

---

## Overview

GestureBot is a vision-controlled robot command and simulation system. It uses **MediaPipe hand landmarks** (rule-based gesture recognition) to recognize hand gestures and translate predictions into movement commands for a virtual mobile robot. A custom-trained CNN prototype also exists in the repo for reference.

The project brings together machine learning, computer vision, real-time communication, and interactive simulation in one application.

The robot runs entirely in a browser-based 2D environment, so no physical robot is required.

### Project Goals

- Recognize hand gestures using a model trained for this project.
- Convert gesture predictions into clear robot movement commands.
- Simulate a mobile robot in a 2D environment.
- Provide live camera, prediction, and robot-state feedback.
- Handle uncertain predictions and stop conditions safely.

---

## Features

### Robot Simulation
- Top-down 2D robot rendered with the HTML Canvas API.
- Forward and backward movement with left and right rotation.
- Environment boundaries and static obstacles.
- Robot-obstacle collision detection.
- Live position, orientation, and movement telemetry.

### Controls
- Keyboard controls using **WASD** and **arrow keys**.
- On-screen directional controls.
- Emergency stop, resume, and reset.
- Gesture-driven control through the CNN inference pipeline.

### Vision & Machine Learning
- Custom-trained PyTorch CNN — no pretrained hand-landmark detector.
- Six gesture classes.
- OpenCV camera capture for local development.
- Separate MJPEG camera preview and WebSocket prediction stream.
- Confidence and prediction-stability filtering in the frontend control flow.


## How It Works

The current local setup shares one camera capture source between the preview stream and the inference pipeline.

```mermaid
flowchart TD
    A[Camera] --> B[OpenCV Capture]
    B --> C[Latest Frame]
    C --> D[PyTorch CNN]
    B --> E[MJPEG Preview]
    E --> F[Next.js Camera Panel]
    D --> G[WebSocket Prediction]
    G --> H[Gesture Control Hook]
    H --> I[Robot Simulator]
    J[Keyboard / Manual Controls] --> I
    I --> K[Canvas Rendering & Telemetry]
```

1. OpenCV captures frames from the selected camera.
2. The preview endpoint streams camera frames to the frontend using MJPEG.
3. The inference pipeline passes the latest frame to the custom CNN.
4. Gesture predictions are sent to the frontend over WebSocket.
5. The gesture-control layer filters predictions before applying commands.
6. The simulator updates the robot and renders its new state.

---

## Gesture Commands

| Gesture label | Robot action |
|---|---|
| `stop` | Stop movement |
| `backward` | Move backward |
| `forward` | Move forward |
| `left` | Turn left |
| `right` | Turn right |
| `neutral` | No movement |

The frontend applies confidence and stability checks before accepting gesture-driven movement. Missing or uncertain predictions should result in a safe stop rather than uncontrolled movement.

---

## Technology Stack

| Layer | Tools |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Styling | Tailwind CSS, custom CSS |
| Simulation | HTML Canvas API |
| Backend | Python, FastAPI |
| Real-time communication | WebSockets, MJPEG |
| Computer vision | OpenCV |
| Machine learning | PyTorch |
| Python environment | uv |
| Version control | Git |

---

## Project Structure

```text
GestureBot/
├── frontend/                 # Next.js application
│   └── src/
│       ├── app/              # Pages and global styles
│       ├── components/       # UI and simulator components
│       └── hooks/            # Gesture-control logic
│
├── backend/                  # FastAPI application
│   └── src/
│       └── backend/
│           ├── app.py        # API, camera streams and WebSocket
│           └── inference.py  # MediaPipe hand-landmark inference
│
├── ml/                       # Model development and environment
│   ├── models/               # Model checkpoints (not tracked)
│   └── ...
│
├── docs/                     # Project documentation
├── README.md
└── .gitignore
```

---

## Getting Started

### Prerequisites

Make sure you have the following installed:

- Node.js and npm
- Python
- [uv](https://docs.astral.sh/uv/)
- Git

A working webcam is required for local gesture recognition.

### 1. Clone the repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd GestureBot
```

### 2. Install dependencies and download the model

Install Python dependencies (includes `mediapipe`, `opencv-python`, `numpy`):

```bash
uv sync
```

Download the MediaPipe hand landmarker model (not committed to git). This fetches the official MediaPipe Tasks Hand Landmarker (**float16**, pinned v1) to `ml/models/hand_landmarker.task` and verifies its sha256:

```bash
python ml/scripts/download_hand_landmarker.py
```

Source: Google MediaPipe model storage (`hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task`).

### 3. Start the backend

Open a terminal in the `backend/` directory.

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path + ";" + (Resolve-Path ..).Path
uv run --project ..\ml python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

The backend will be available at:

- API: `http://127.0.0.1:8000`
- Health check: `http://127.0.0.1:8000/health`
- Interactive API docs: `http://127.0.0.1:8000/docs`

### 4. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** in your browser.

---

## Backend API

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Basic backend status |
| `/health` | GET | Health check |
| `/api/cameras` | GET | List available camera capture devices |
| `/api/camera/stream` | GET | MJPEG camera preview |
| `/ws/gestures` | WebSocket | Stream gesture predictions |

Camera discovery lists usable capture devices (on Linux, non-capture V4L2 metadata nodes are filtered out). Actual availability depends on the device and operating system.

---

## Model Information

GestureBot's active development gesture recognition uses MediaPipe's hand landmarker to extract 21 hand landmarks, then applies a rule-based classifier over the non-thumb fingers to produce one of six labels:

`stop` · `backward` · `forward` · `left` · `right` · `neutral`

The hand landmarker model file (`hand_landmarker.task`) is loaded locally by the backend. The earlier custom PyTorch CNN prototype remains in `ml/` for reference.

Training data and model checkpoints are kept out of the Git repository to avoid committing large datasets and binary artifacts.

---

## Safety

GestureBot currently operates a **virtual robot only**.

The emergency-stop control, prediction filtering, and timeout handling are intended to make the simulation more robust. They are not certified safety mechanisms and must not be treated as sufficient protection for a physical robot.

Any future hardware integration must include independent hardware-level emergency-stop and fail-safe controls.

---

## Project Status

<kbd>Active Development</kbd>

| Component | Status |
|---|---|
| 2D robot simulation | Implemented |
| Keyboard and manual controls | Implemented |
| Obstacles and collision handling | Implemented |
| Emergency stop and telemetry | Implemented |
| Custom CNN training | Implemented |
| Local camera preview | Implemented |
| WebSocket gesture predictions | Implemented |
| Browser-based camera capture for cloud deployment | Planned |
| Public production deployment | Planned |

---

## Roadmap

- [x] Build the 2D robot simulator.
- [x] Add keyboard and manual controls.
- [x] Implement obstacles, collisions, and emergency stop.
- [x] Train the custom six-class CNN.
- [x] Integrate local camera preview and inference.
- [ ] Move camera capture into the browser for public deployment.
- [ ] Deploy the FastAPI inference service.
- [ ] Deploy the Next.js frontend.
- [ ] Test production WebSocket reliability and safe-stop behaviour.
- [ ] Improve model accuracy and robustness across environments.

---

<div align="center">

**GestureBot** · Built with computer vision, machine learning, and robotics.

</div>
