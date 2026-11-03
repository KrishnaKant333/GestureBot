# GestureBot — System Architecture & Technical Approach

**Project:** GestureBot — Vision-Controlled Robot Command & Simulation System  
**Architecture Version:** 0.1  
**Development Approach:** Software-first, modular, simulation-based  
**Hardware Requirement:** No physical robot required for the initial implementation

---

# 1. Project Overview

GestureBot is a vision-controlled robot command and simulation system designed to translate human hand gestures into movement commands for a virtual mobile robot.

The system uses a camera to capture hand movements, computer vision to extract hand landmarks, and gesture classification to identify predefined commands. These commands are validated and passed to a virtual robot operating inside a 2D simulation environment.

The project follows a modular architecture in which gesture recognition, command processing, robot simulation, and visualization are separate responsibilities.

This separation makes it possible to replace or extend individual components without redesigning the entire application.

# 2. Problem Statement

Traditional robot control systems commonly depend on physical controllers, keyboards, or predefined input interfaces.

GestureBot explores a more intuitive interaction method in which users can control a robot through hand gestures captured by a camera.

The objective is to develop a software-based prototype that:

- Recognizes predefined hand gestures.
- Converts recognized gestures into movement commands.
- Executes commands in a virtual robot environment.
- Provides real-time visual feedback and telemetry.
- Prevents unsafe movement through command validation and emergency-stop mechanisms.

# 3. High-Level System Architecture

The proposed system consists of five major layers.

1. User Interface Layer
2. Computer Vision and Gesture Recognition Layer
3. Robot Command Processing Layer
4. Robot Simulation Layer
5. Backend Communication and Persistence Layer

## 3.1 Architecture Diagram

```text
                  USER
                   |
                   v
          +--------------------+
          |   Next.js Frontend |
          |                    |
          | Camera Input       |
          | Dashboard          |
          | Manual Controls    |
          +--------------------+
                   |
                   v
          +--------------------+
          | MediaPipe Hand     |
          | Landmark Detection |
          +--------------------+
                   |
                   v
          +--------------------+
          | Gesture            |
          | Classification     |
          +--------------------+
                   |
                   v
          +--------------------+
          | Robot Command      |
          | Interface          |
          +--------------------+
                   |
                   v
          +--------------------+
          | FastAPI Backend    |
          |                    |
          | Validation         |
          | Safety Controls    |
          | Command Processing |
          +--------------------+
                   |
              WebSocket
                   |
                   v
          +--------------------+
          | Robot Simulation   |
          |                    |
          | Movement           |
          | Collision Checks   |
          | Environment        |
          +--------------------+
                   |
                   v
          +--------------------+
          | Telemetry and      |
          | Visual Feedback    |
          +--------------------+
```

*Note: This diagram represents the intended complete architecture. The current prototype has implemented the frontend simulation and initial HTTP communication with FastAPI. The gesture-recognition and real-time backend integration stages are planned.*

# 4. Technology Stack

## 4.1 Frontend

**Next.js**

Used as the main frontend framework for the application.

Responsibilities:
- Dashboard and user interface.
- Application routing and layouts.
- Integration of simulation and camera components.
- Communication with backend APIs.

**React**

Used for component-based UI development and managing interface state.

**TypeScript**

Used to introduce static typing, interfaces, and structured data models.

Benefits:
- Better code maintainability.
- Reduced type-related errors.
- Clearer component contracts.
- Easier integration across modules.

**Tailwind CSS and Custom CSS**

Used for responsive styling and the dashboard interface.

## 4.2 Computer Vision

**MediaPipe Hand Landmarker — Planned**

MediaPipe will be used to detect and track hand landmarks from camera frames.

The hand landmark model provides 21 landmarks for each detected hand.

These landmarks describe important hand positions, including:
- Wrist.
- Finger joints.
- Fingertips.

The extracted landmark coordinates will be used as input for gesture classification.

**Initial classification approach:**

A landmark-based rule system will be used to identify predefined gestures through finger extension, finger position, and relative landmark geometry.

A trained machine-learning classifier may be explored later if additional robustness is required.

## 4.3 Backend

**Python**

Used for backend logic, command processing, and future simulation-related services.

**FastAPI**

Provides backend API endpoints and will handle:
- Command validation.
- Robot command processing.
- Safety-state enforcement.
- Simulation communication.
- Telemetry and command history endpoints.

**uv**

Used for Python dependency management, virtual environment management, and reproducible backend setup.

## 4.4 Simulation

**HTML Canvas API**

Used to render the 2D robot environment directly in the browser.

Responsibilities:
- Drawing the environment grid.
- Rendering the virtual robot.
- Rendering obstacles.
- Updating the robot's visual position and orientation.

**TypeScript Simulation Logic**

Responsible for:
- Robot state.
- Movement calculations.
- Animation loop.
- Boundary constraints.
- Obstacle collision detection.
- Manual simulation controls.

The initial movement model uses position, orientation, linear speed, and angular rotation. A more detailed differential-drive wheel-velocity model can be introduced as the simulator evolves.

## 4.5 Communication

**HTTP / REST API**

Used for ordinary frontend-backend requests such as health checks, configuration, and other request-response operations.

**WebSockets — Planned**

Used for persistent, bidirectional communication between the frontend and backend.

Potential uses:
- Sending robot commands.
- Broadcasting simulation status.
- Receiving telemetry.
- Communicating emergency-stop events.

## 4.6 Data Storage

**SQLite — Proposed**

A lightweight database for the initial prototype.

Potential stored information:
- Command history.
- Simulation sessions.
- Gesture recognition events.
- Execution timestamps.
- Error and collision events.

Database persistence will be introduced when command-history requirements are implemented.

# 5. Functional Architecture

## 5.1 Camera Input

The browser will request camera access through the Web MediaDevices API.

The captured video stream will be processed by the hand-landmark detection module.

Camera frames will initially be processed in the frontend to avoid unnecessarily transmitting raw video to the backend.

Alternative image or prerecorded-video input may be used during development and testing.

## 5.2 Hand Landmark Detection

MediaPipe will process camera frames and identify the hand's landmark coordinates.

The resulting landmark information will be passed to the gesture-classification module.

The recognition pipeline will be designed to handle:
- No hand detected.
- One hand detected.
- Uncertain landmark detection.
- Temporary tracking loss.

## 5.3 Gesture Classification

The gesture classifier will interpret the detected landmarks and assign a predefined gesture label.

Initial proposed gesture mapping:

| Gesture | Robot Command |
|---|---|
| Open palm | STOP |
| Thumbs up | FORWARD |
| Thumb pointing left | TURN LEFT |
| Thumb pointing right | TURN RIGHT |
| Closed fist | REVERSE |

The mapping will be finalized and tested during gesture-recognition development.

A confidence threshold and temporal stabilization mechanism will reduce accidental command changes.

## 5.4 Robot Command Interface

All input methods will use a common command interface.

Potential command types:

```typescript
type RobotCommand =
    | "FORWARD"
    | "BACKWARD"
    | "TURN_LEFT"
    | "TURN_RIGHT"
    | "STOP";
```

Input sources will include:
- Keyboard.
- Manual dashboard controls.
- Gesture recognition.

The command interface will normalize these inputs before sending them for validation and execution.

This avoids implementing separate movement logic for every input source.

## 5.5 Command Validation and Safety

Commands will pass through a validation layer before robot execution.

The safety layer will handle:
- Emergency-stop priority.
- Invalid commands.
- Low-confidence gesture results.
- Tracking loss.
- Command stabilization.
- Movement restrictions.
- Collision-related movement rejection.

Emergency stop will have priority over ordinary movement commands.

The frontend may immediately lock local controls for responsiveness, but the backend will also enforce the emergency-stop state once real-time communication is integrated.

## 5.6 Robot Simulation

The simulation engine will maintain the robot's state.

Initial state representation:

```typescript
type RobotState = {
    x: number;
    y: number;
    angle: number;
    speed: number;
};
```

The simulation will implement:
- Position updates.
- Orientation updates.
- Forward and reverse movement.
- Rotation.
- Environment boundaries.
- Static obstacles.
- Collision detection.

The current prototype uses a simplified 2D kinematic movement model.

## 5.7 Telemetry

The telemetry module will provide feedback about the robot's current state.

Initial telemetry fields:

```typescript
type RobotTelemetry = {
    x: number;
    y: number;
    angle: number;
    status: string;
};
```

Future telemetry may include:
- Active command.
- Current gesture.
- Gesture confidence.
- Collision status.
- Connection status.
- Simulation session information.

# 6. Data Flow

The complete command execution process is expected to follow these steps:

1. The user performs a hand gesture.
2. The camera captures the hand movement.
3. MediaPipe identifies the hand landmarks.
4. The gesture classifier determines the corresponding gesture.
5. The classifier produces a command candidate.
6. The command-validation layer checks its confidence and safety conditions.
7. The validated command is sent to FastAPI.
8. FastAPI checks the current safety state and processes the command.
9. The simulation receives the accepted command.
10. The robot's state is updated.
11. The simulation renders the new robot position.
12. Updated telemetry is displayed on the dashboard.

## Example: Forward Movement

```text
Thumbs Up
    |
    v
Camera Frame
    |
    v
Hand Landmark Detection
    |
    v
Gesture Classification
    |
    v
FORWARD Command
    |
    v
Safety Validation
    |
    v
FastAPI Command Processing
    |
    v
Robot Simulation
    |
    v
Robot Moves Forward
```

# 7. Development Workflow

The project will be developed incrementally in the following phases.

## Phase 1 — Project Foundation

**Status: Completed**

- Initialize Next.js frontend.
- Initialize FastAPI backend.
- Configure uv.
- Establish a unified Git repository.
- Implement the initial health-check endpoint.
- Connect the frontend to the backend.

## Phase 2 — Virtual Robot Simulation

**Status: Initial implementation completed**

- Create the 2D Canvas environment.
- Render the virtual robot.
- Implement robot movement and rotation.
- Add keyboard controls.
- Add simulation boundaries.
- Implement static obstacles.
- Implement collision detection.
- Add manual controls.
- Implement emergency stop and reset.
- Display robot telemetry.

## Phase 3 — Camera Integration

**Status: Planned**

- Access camera through browser APIs.
- Display live camera feed.
- Implement camera permission and error handling.
- Add image and prerecorded-video testing options.

## Phase 4 — Hand Tracking

**Status: Planned**

- Integrate MediaPipe Hand Landmarker.
- Detect 21 hand landmarks.
- Display landmark visualization.
- Handle tracking loss.
- Test different hand positions and orientations.

## Phase 5 — Gesture Recognition

**Status: Planned**

- Define gesture mappings.
- Implement landmark-based classification.
- Introduce confidence thresholds.
- Add temporal stabilization.
- Test gesture recognition under different conditions.

## Phase 6 — Command Processing

**Status: Planned**

- Define a unified robot command interface.
- Integrate keyboard, manual, and gesture inputs.
- Implement command validation.
- Implement emergency-stop priority.
- Handle invalid and conflicting commands.

## Phase 7 — Backend and Real-Time Integration

**Status: Planned**

- Develop FastAPI command endpoints.
- Establish WebSocket communication.
- Synchronize command execution and telemetry.
- Implement backend safety enforcement.
- Introduce command history.

## Phase 8 — Testing and Finalization

**Status: Planned**

- Test all movement commands.
- Test obstacle and boundary collisions.
- Test emergency-stop behaviour.
- Test camera and gesture failures.
- Test communication failures.
- Improve interface responsiveness.
- Complete technical documentation.
- Prepare the final demonstration.

# 8. Testing Strategy

Testing will be performed incrementally throughout development.

| Module | Testing approach |
|---|---|
| Backend | API endpoint and validation tests |
| Simulation | Movement and boundary tests |
| Collision system | Obstacle intersection scenarios |
| Manual controls | Keyboard and pointer interaction |
| Gesture recognition | Gesture samples and tracking-loss scenarios |
| Communication | API and WebSocket connection tests |
| Safety | Emergency-stop and invalid-command tests |

The system will also be tested for failure conditions, including camera unavailability, missing hand landmarks, invalid commands, and backend disconnection.

# 9. Future Scope

Potential extensions include:

- Support for multiple gesture profiles.
- Voice-based robot commands.
- More advanced robot navigation.
- 3D simulation environments.
- ROS 2 integration.
- Connection to a physical mobile robot through an abstract robot-control interface.
- More advanced machine-learning-based gesture classification.

These extensions are outside the initial software-only prototype.

# 10. Current Implementation Status

The project currently contains:

- A functioning Next.js application.
- A functioning FastAPI backend.
- Successful frontend-backend HTTP health-check communication.
- A browser-based 2D robot simulation.
- Robot movement and rotation.
- Keyboard and manual directional controls.
- Boundary and static-obstacle collision handling.
- Emergency-stop and reset functionality.
- Live robot telemetry.

Camera input, MediaPipe hand tracking, gesture classification, WebSocket communication, and backend command processing remain planned development tasks.

---

**Architecture principle:** Keep perception, command interpretation, safety validation, robot execution, and visualization as separate modules. This allows GestureBot to evolve from a manually controlled virtual robot into a vision-controlled robotic system without requiring a complete architectural rewrite.