# GestureBot
### Vision-Controlled Robot Command & Simulation System

GestureBot is a software-based robotics project that aims to control a virtual mobile robot using hand gestures captured through a camera.

The project combines computer vision, gesture recognition, real-time communication, and a 2D robot simulation environment.

The current development phase focuses on building the simulation engine and manual control system before integrating camera-based gesture recognition.

## Project Objectives

- Recognize predefined hand gestures using computer vision.
- Translate recognized gestures into robot movement commands.
- Simulate a differential-drive mobile robot in a 2D environment.
- Provide real-time robot status and telemetry.
- Implement safety mechanisms such as emergency stop and collision detection.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Styling | Tailwind CSS, custom CSS |
| Backend | Python, FastAPI |
| Python package management | uv |
| Simulation rendering | HTML Canvas API |
| Computer vision (planned) | MediaPipe |
| Real-time communication (planned) | WebSockets |
| Version control | Git |

## Current Features

- 2D grid-based simulation environment.
- Differential-drive robot visualization.
- Robot movement and rotation.
- Keyboard controls using WASD and arrow keys.
- On-screen manual directional controls.
- Environment boundary constraints.
- Static rectangular obstacles.
- Robot-obstacle collision detection.
- Emergency stop with movement lock.
- Resume and reset functionality.
- Live telemetry displaying position, orientation, and movement status.
- Next.js frontend successfully connected to the FastAPI backend through an HTTP health-check endpoint.

## System Architecture

The planned system follows this flow:

Camera Input → Hand Landmark Detection → Gesture Classification → Command Validation → Robot Simulation

The frontend is responsible for the user interface, camera input, and simulation rendering. The FastAPI backend will handle command processing and simulation communication as the project develops.

## Project Structure

```text
GestureBot/
├── frontend/       # Next.js application
├── backend/        # FastAPI application
├── docs/           # Project documentation
├── README.md
└── .gitignore
```

## Running the Project

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:3000

### Backend

```bash
cd backend
uv sync
uv run uvicorn backend.main:app --reload
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

## Project Status

**Current phase:** Virtual Robot Simulation and Manual Control

GestureBot is under active development. Camera-based gesture recognition and AI-driven robot control are planned features and are not yet implemented.