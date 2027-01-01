"use client";

import { useEffect, useRef, useState } from "react";
import "./simulation.css";

import { applyRobotCommand } from "@/lib/robot/commands";
import type { RobotCommand, RobotControls } from "@/lib/robot/types";
import { useGestureControl } from "@/hooks/useGestureControl";

type RobotState = {
    x: number;
    y: number;
    angle: number;
    speed: number;
};

type Obstacle = {
    x: number;
    y: number;
    width: number;
    height: number;
};

type Telemetry = {
    x: number;
    y: number;
    angle: number;
    status: "IDLE" | "MOVING" | "STOPPED";
};

type ControlMode = "MANUAL" | "GESTURE";

type CameraDevice = {
    index: number;
    name: string;
    width?: number;
    height?: number;
    active?: boolean;
};

type LandmarkPoint = { x: number; y: number };

const HAND_CONNECTIONS: Array<[number, number]> = [
    [0, 1], [1, 2], [2, 3], [3, 4],
    [0, 5], [5, 6], [6, 7], [7, 8],
    [5, 9], [9, 10], [10, 11], [11, 12],
    [9, 13], [13, 14], [14, 15], [15, 16],
    [13, 17], [17, 18], [18, 19], [19, 20],
    [0, 17],
];

const CANVAS_WIDTH = 760;
const CANVAS_HEIGHT = 560;
const GRID_SIZE = 40;
const ROBOT_RADIUS = 37;

const API_BASE =
    process.env.NEXT_PUBLIC_GESTURE_API_URL ?? "http://127.0.0.1:8000";

const obstacles: Obstacle[] = [
    { x: 130, y: 120, width: 85, height: 75 },
    { x: 470, y: 240, width: 100, height: 65 },
    { x: 250, y: 410, width: 75, height: 90 },
];

function drawRobot(
    context: CanvasRenderingContext2D,
    x: number,
    y: number,
    angle: number
) {
    context.save();
    // translatio of origin from 0,0 to x,y
    context.translate(x, y);

    context.rotate(angle);
    // angle in radian = deg x pi/180;

    // left wheel
    context.fillStyle = "#525b55";
    context.fillRect(-18, -27, 36, 9);
    // right 
    context.fillRect(-18, 18, 36, 9);

    // chassis
    context.fillStyle = "#a5b5a7";
    context.beginPath();
    context.roundRect(-25, -18, 50, 36, 8);
    context.fill();

    //center
    context.fillStyle = "#35443a";
    context.beginPath();
    context.arc(0, 0, 5, 0, Math.PI*2);
    context.fill();

    //front
    context.fillStyle = "#86afac";
    context.beginPath();
    context.moveTo(29, 0);
    context.lineTo(19, -7);
    context.lineTo(19, 7);
    context.closePath();
    context.fill();

    context.restore();
}

function checkCollision(x: number, y: number, obstacle: Obstacle): boolean {
    const closestX = Math.max(
        obstacle.x,
        Math.min(x, obstacle.x + obstacle.width)
    );
    const closestY = Math.max(
        obstacle.y,
        Math.min(y, obstacle.y + obstacle.height)
    );

    const distanceX = x - closestX;
    const distanceY = y - closestY;

    return (
        distanceX * distanceX + distanceY * distanceY <=
        ROBOT_RADIUS * ROBOT_RADIUS
    );
}

function drawEnvironment(
    context: CanvasRenderingContext2D,
    robot: RobotState
) {
    context.fillStyle = "#0b0f0d";
    context.fillRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

    context.strokeStyle = "#202923";
    context.lineWidth = 1;

    for (let x = 0; x <= CANVAS_WIDTH; x += GRID_SIZE) {
        context.beginPath();
        context.moveTo(x, 0);
        context.lineTo(x, CANVAS_HEIGHT);
        context.stroke();
    }

    for (let y = 0; y <= CANVAS_HEIGHT; y += GRID_SIZE) {
        context.beginPath();
        context.moveTo(0, y);
        context.lineTo(CANVAS_WIDTH, y);
        context.stroke();
    }

    obstacles.forEach((obstacle) => {
        context.fillStyle = "#343d37";
        context.fillRect(
            obstacle.x,
            obstacle.y,
            obstacle.width,
            obstacle.height
        );

        context.strokeStyle = "#657268";
        context.lineWidth = 1.5;
        context.strokeRect(
            obstacle.x,
            obstacle.y,
            obstacle.width,
            obstacle.height
        );
    });

    drawRobot(context, robot.x, robot.y, robot.angle);
}

function clearControls(controls: RobotControls) {
    controls.forward = false;
    controls.backward = false;
    controls.left = false;
    controls.right = false;
}

export default function RobotCanvas() {
    const canvasRef = useRef<HTMLCanvasElement | null>(null);
    const robotRef = useRef<RobotState>({
        x: CANVAS_WIDTH / 2,
        y: CANVAS_HEIGHT / 2,
        angle: 0,
        speed: 120,
    });

    const controlsRef = useRef<RobotControls>({
        forward: false,
        backward: false,
        left: false,
        right: false,
    });

    const emergencyStopRef = useRef(false);
    const modeRef = useRef<ControlMode>("MANUAL");

    const [mode, setMode] = useState<ControlMode>("MANUAL");
    const [emergencyStopped, setEmergencyStopped] = useState(false);
    const [resumeRevision, setResumeRevision] = useState(0);
    const [selectedCamera, setSelectedCamera] = useState(1);
    const [cameras, setCameras] = useState<CameraDevice[]>([]);
    const [cameraLoading, setCameraLoading] = useState(false);
    const [cameraError, setCameraError] = useState<string | null>(null);
    const [showManualPad, setShowManualPad] = useState(false);
    const cameraImageRef = useRef<HTMLImageElement | null>(null);
    const landmarkCanvasRef = useRef<HTMLCanvasElement | null>(null);

    const [telemetry, setTelemetry] = useState<Telemetry>({
        x: CANVAS_WIDTH / 2,
        y: CANVAS_HEIGHT / 2,
        angle: 0,
        status: "IDLE",
    });

    const gesture = useGestureControl({
        enabled: mode === "GESTURE" && !emergencyStopped,
        cameraIndex: selectedCamera,
        confidenceThreshold: 0.30,
        stablePredictions: 3,
        predictionTimeoutMs: 1500,
    });

    useEffect(() => {
        const canvas = landmarkCanvasRef.current;
        const image = cameraImageRef.current;
        if (!canvas) return;

        const ctx = canvas.getContext("2d");
        if (!ctx) return;

        const width = image?.clientWidth ?? 0;
        const height = image?.clientHeight ?? 0;
        if (canvas.width !== width || canvas.height !== height) {
            canvas.width = width;
            canvas.height = height;
        }

        ctx.clearRect(0, 0, canvas.width, canvas.height);

        const landmarks = (gesture.prediction?.landmarks ?? []) as LandmarkPoint[];
        if (
            mode !== "GESTURE" ||
            !gesture.cameraPreview ||
            gesture.connection !== "CONNECTED" ||
            landmarks.length !== 21 ||
            !image
        ) {
            return;
        }

        // Map normalized landmark coords to the actual rendered image content,
        // accounting for object-fit: contain letterboxing.
        const naturalW = image.naturalWidth || width;
        const naturalH = image.naturalHeight || height;
        const scale = Math.min(width / naturalW, height / naturalH) || 1;
        const drawW = naturalW * scale;
        const drawH = naturalH * scale;
        const offsetX = (width - drawW) / 2;
        const offsetY = (height - drawH) / 2;
        const toPx = (point: LandmarkPoint) => ({
            x: offsetX + point.x * drawW,
            y: offsetY + point.y * drawH,
        });

        ctx.lineWidth = 2;
        ctx.strokeStyle = "#43d17a";
        ctx.fillStyle = "#d8ffe8";

        for (const [a, b] of HAND_CONNECTIONS) {
            const p1 = landmarks[a];
            const p2 = landmarks[b];
            if (!p1 || !p2) continue;
            const A = toPx(p1);
            const B = toPx(p2);
            ctx.beginPath();
            ctx.moveTo(A.x, A.y);
            ctx.lineTo(B.x, B.y);
            ctx.stroke();
        }

        for (const point of landmarks) {
            const p = toPx(point);
            ctx.beginPath();
            ctx.arc(p.x, p.y, 3, 0, Math.PI * 2);
            ctx.fill();
        }
    }, [gesture.prediction?.landmarks, gesture.cameraPreview, mode]);

    // Discover cameras through FastAPI. This runs asynchronously so React state is updated in the fetch callback, not synchronously in the effect.
    useEffect(() => {
        const controller = new AbortController();

        async function loadCameras() {
            setCameraLoading(true);
            setCameraError(null);

            try {
                const response = await fetch(`${API_BASE}/api/cameras`, {
                    signal: controller.signal,
                    cache: "no-store",
                });

                if (!response.ok) {
                    throw new Error(`Camera discovery failed (${response.status})`);
                }

                const result: { cameras?: CameraDevice[] } =
                    await response.json();

                const discovered = Array.isArray(result.cameras)
                    ? result.cameras
                    : [];

                setCameras(discovered);

                if (
                    discovered.length > 0 &&
                    !discovered.some((camera) => camera.index === selectedCamera)
                ) {
                    setSelectedCamera(discovered[0].index);
                }

                if (discovered.length === 0) {
                    setCameraError("No cameras detected. Check camera permissions and connections.");
                }
            } catch (error) {
                if (error instanceof Error && error.name === "AbortError") {
                    return;
                }

                setCameraError(
                    error instanceof Error
                        ? error.message
                        : "Unable to discover cameras."
                );
            } finally {
                if (!controller.signal.aborted) {
                    setCameraLoading(false);
                }
            }
        }

        void loadCameras();

        return () => controller.abort();
        // Camera discovery is intentionally performed once on mount.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    function setControl(control: keyof RobotControls, pressed: boolean) {
        if (
            modeRef.current !== "MANUAL" ||
            (emergencyStopRef.current && pressed)
        ) {
            return;
        }

        const commandMap: Record<keyof RobotControls, RobotCommand> = {
            forward: "FORWARD",
            backward: "BACKWARD",
            left: "TURN_LEFT",
            right: "TURN_RIGHT",
        };

        applyRobotCommand(controlsRef.current, commandMap[control], pressed);
    }

    function stopRobot() {
        clearControls(controlsRef.current);
        emergencyStopRef.current = true;
        setEmergencyStopped(true);
    }

    function resumeRobot() {
        clearControls(controlsRef.current);
        emergencyStopRef.current = false;
        setEmergencyStopped(false);
        setResumeRevision((revision) => revision + 1);
    }

    function resetRobot() {
        clearControls(controlsRef.current);
        emergencyStopRef.current = false;
        setEmergencyStopped(false);

        robotRef.current.x = CANVAS_WIDTH / 2;
        robotRef.current.y = CANVAS_HEIGHT / 2;
        robotRef.current.angle = 0;
    }

    function changeMode(nextMode: ControlMode) {
        clearControls(controlsRef.current);
        modeRef.current = nextMode;
        setMode(nextMode);
    }

    useEffect(() => {
        const controls = controlsRef.current;

        if (
            mode !== "GESTURE" ||
            emergencyStopRef.current ||
            gesture.connection !== "CONNECTED" ||
            gesture.isUncertain
        ) {
            clearControls(controls);
            return;
        }

        clearControls(controls);

        switch (gesture.acceptedCommand) {
            case "FORWARD":
                applyRobotCommand(controls, "FORWARD", true);
                break;
            case "BACKWARD":
                applyRobotCommand(controls, "BACKWARD", true);
                break;
            case "TURN_LEFT":
                applyRobotCommand(controls, "TURN_LEFT", true);
                break;
            case "TURN_RIGHT":
                applyRobotCommand(controls, "TURN_RIGHT", true);
                break;
            default:
                clearControls(controls);
        }
    }, [
        mode,
        gesture.connection,
        gesture.acceptedCommand,
        gesture.isUncertain,
        resumeRevision,
    ]);

    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;

        const context = canvas.getContext("2d");
        if (!context) return;
        const ctx = context;

        let animationId = 0;
        let previousTime = 0;
        let lastTelemetryUpdate = 0;
        const controls = controlsRef.current;

        function handleKeyDown(event: KeyboardEvent) {
            if (
                modeRef.current !== "MANUAL" ||
                emergencyStopRef.current
            ) {
                return;
            }

            const key = event.key.toLowerCase();
            const movementKeys = [
                "w", "a", "s", "d",
                "arrowup", "arrowdown",
                "arrowleft", "arrowright",
            ];

            if (movementKeys.includes(key)) {
                event.preventDefault();
            }

            if (key === "w" || key === "arrowup") {
                applyRobotCommand(controls, "FORWARD", true);
            }
            if (key === "s" || key === "arrowdown") {
                applyRobotCommand(controls, "BACKWARD", true);
            }
            if (key === "a" || key === "arrowleft") {
                applyRobotCommand(controls, "TURN_LEFT", true);
            }
            if (key === "d" || key === "arrowright") {
                applyRobotCommand(controls, "TURN_RIGHT", true);
            }
        }

        function handleKeyUp(event: KeyboardEvent) {
            const key = event.key.toLowerCase();

            if (key === "w" || key === "arrowup") {
                applyRobotCommand(controls, "FORWARD", false);
            }
            if (key === "s" || key === "arrowdown") {
                applyRobotCommand(controls, "BACKWARD", false);
            }
            if (key === "a" || key === "arrowleft") {
                applyRobotCommand(controls, "TURN_LEFT", false);
            }
            if (key === "d" || key === "arrowright") {
                applyRobotCommand(controls, "TURN_RIGHT", false);
            }
        }

        function handleBlur() {
            clearControls(controls);
        }

        function updateRobot(deltaTime: number) {
            const robot = robotRef.current;
            if (emergencyStopRef.current) return;

            const rotationSpeed = Math.PI;

            if (controls.left) robot.angle -= rotationSpeed * deltaTime;
            if (controls.right) robot.angle += rotationSpeed * deltaTime;

            let movement = 0;
            if (controls.forward) movement += 1;
            if (controls.backward) movement -= 1;

            const nextX =
                robot.x +
                Math.cos(robot.angle) * robot.speed * movement * deltaTime;
            const nextY =
                robot.y +
                Math.sin(robot.angle) * robot.speed * movement * deltaTime;

            const boundedX = Math.max(
                ROBOT_RADIUS,
                Math.min(CANVAS_WIDTH - ROBOT_RADIUS, nextX)
            );
            const boundedY = Math.max(
                ROBOT_RADIUS,
                Math.min(CANVAS_HEIGHT - ROBOT_RADIUS, nextY)
            );

            const horizontalCollision = obstacles.some((obstacle) =>
                checkCollision(boundedX, robot.y, obstacle)
            );
            if (!horizontalCollision) robot.x = boundedX;

            const verticalCollision = obstacles.some((obstacle) =>
                checkCollision(robot.x, boundedY, obstacle)
            );
            if (!verticalCollision) robot.y = boundedY;
        }

        function animate(timestamp: number) {
            if (previousTime === 0) previousTime = timestamp;

            const deltaTime = Math.min(
                (timestamp - previousTime) / 1000,
                0.05
            );
            previousTime = timestamp;

            updateRobot(deltaTime);
            drawEnvironment(ctx, robotRef.current);

            if (timestamp - lastTelemetryUpdate >= 100) {
                const robot = robotRef.current;
                const isMoving =
                    controls.forward ||
                    controls.backward ||
                    controls.left ||
                    controls.right;

                const status: Telemetry["status"] = emergencyStopRef.current
                    ? "STOPPED"
                    : isMoving
                      ? "MOVING"
                      : "IDLE";

                setTelemetry({
                    x: robot.x,
                    y: robot.y,
                    angle:
                        ((robot.angle * 180 / Math.PI) % 360 + 360) % 360,
                    status,
                });

                lastTelemetryUpdate = timestamp;
            }

            animationId = requestAnimationFrame(animate);
        }

        window.addEventListener("keydown", handleKeyDown);
        window.addEventListener("keyup", handleKeyUp);
        window.addEventListener("blur", handleBlur);
        animationId = requestAnimationFrame(animate);

        return () => {
            cancelAnimationFrame(animationId);
            window.removeEventListener("keydown", handleKeyDown);
            window.removeEventListener("keyup", handleKeyUp);
            window.removeEventListener("blur", handleBlur);
            clearControls(controls);
        };
    }, []);

    const confidence =
        gesture.prediction?.confidence_percent ??
        (gesture.prediction?.confidence ?? 0) * 100;

    const cameraName =
        cameras.find((camera) => camera.index === selectedCamera)?.name ??
        `Camera ${selectedCamera}`;

    const connectionLabel =
        gesture.connection === "CONNECTED"
            ? "Camera stream active"
            : gesture.connection === "CONNECTING"
              ? "Connecting"
              : gesture.connection === "ERROR"
                ? "Connection error"
                : "Disconnected";

    const commandLabel = gesture.isUncertain
        ? "UNKNOWN · STOPPED"
        : gesture.acceptedCommand;

    return (
        <main className="gb-shell">
            <section className="gb-workspace">
                <div className="gb-main-column">
                    <section className="gb-panel gb-simulation-panel">
                        <div className="gb-panel-heading">
                            <div>
                                <p className="gb-eyebrow">VIRTUAL ENVIRONMENT</p>
                                <h2>Robot simulation</h2>
                            </div>
                            <span className={`gb-state-pill ${telemetry.status.toLowerCase()}`}>
                                {telemetry.status}
                            </span>
                        </div>

                        <div className="gb-canvas-wrap">
                            <canvas
                                ref={canvasRef}
                                width={CANVAS_WIDTH}
                                height={CANVAS_HEIGHT}
                                className="robot-canvas"
                                aria-label="2D robot simulation environment"
                            />
                        </div>

                        <div className="gb-telemetry-strip">
                            <div>
                                <span>POSITION X</span>
                                <strong>{telemetry.x.toFixed(1)} <small>px</small></strong>
                            </div>
                            <div>
                                <span>POSITION Y</span>
                                <strong>{telemetry.y.toFixed(1)} <small>px</small></strong>
                            </div>
                            <div>
                                <span>HEADING</span>
                                <strong>{telemetry.angle.toFixed(1)} <small>deg</small></strong>
                            </div>
                            <button type="button" className="gb-quiet-button" onClick={resetRobot}>
                                Reset position
                            </button>
                        </div>
                    </section>

                    <section className="gb-panel gb-camera-panel">
                        <div className="gb-panel-heading">
                            <div>
                                <p className="gb-eyebrow">VISION INPUT</p>
                                <h2>Camera preview</h2>
                            </div>
                            <span className={`gb-state-pill ${gesture.connection === "CONNECTED" ? "online" : ""}`}>
                                {connectionLabel}
                            </span>
                        </div>

                        <div className="gb-camera-content">
                            <div className="gb-camera-frame">
                                {gesture.cameraPreview && mode === "GESTURE" ? (
                                    <>
                                        {/* MJPEG stream from backend; landmarks drawn on overlay canvas. */}
                                        {/* eslint-disable-next-line @next/next/no-img-element */}
                                        <img
                                            ref={cameraImageRef}
                                            src={gesture.cameraPreview}
                                            alt="Live camera preview"
                                            onLoad={() => {
                                                const img = cameraImageRef.current;
                                                const canvas = landmarkCanvasRef.current;
                                                if (!img || !canvas) return;
                                                canvas.width = img.clientWidth;
                                                canvas.height = img.clientHeight;
                                            }}
                                        />
                                        <canvas
                                            ref={landmarkCanvasRef}
                                            className="gb-landmark-overlay"
                                            aria-hidden="true"
                                        />
                                    </>
                                ) : (
                                    <div className="gb-camera-placeholder">
                                        <span className="gb-camera-icon">◎</span>
                                        <strong>
                                            {mode === "GESTURE"
                                                ? "Waiting for camera stream"
                                                : "Camera preview is paused"}
                                        </strong>
                                        <p>
                                            {mode === "GESTURE"
                                                ? "Select a camera and activate AI Gesture mode."
                                                : "Switch to AI Gesture mode to start the camera."}
                                        </p>
                                    </div>
                                )}
                                {mode === "GESTURE" && gesture.cameraPreview && (
                                    <span className="gb-preview-label">
                                        <span className="gb-live-dot" /> LIVE
                                    </span>
                                )}
                            </div>

                            <div className="gb-camera-controls">
                                <label htmlFor="gb-camera-select">INPUT DEVICE</label>
                                <select
                                    id="gb-camera-select"
                                    value={selectedCamera}
                                    onChange={(event) =>
                                        setSelectedCamera(Number(event.target.value))
                                    }
                                    disabled={cameraLoading || cameras.length === 0}
                                >
                                    {cameras.length === 0 && (
                                        <option value={selectedCamera}>
                                            {cameraLoading ? "Detecting cameras..." : "Camera"}
                                        </option>
                                    )}
                                    {cameras.map((camera) => (
                                        <option key={camera.index} value={camera.index}>
                                            {camera.name}{camera.width && camera.height ? ` · ${camera.width}×${camera.height}` : ""}
                                        </option>
                                    ))}
                                </select>

                                <button
                                    type="button"
                                    className="gb-quiet-button"
                                    onClick={() => window.location.reload()}
                                    disabled={mode === "GESTURE"}
                                >
                                    Refresh devices
                                </button>

                                {cameraError && (
                                    <p className="gb-error-text">{cameraError}</p>
                                )}
                                <p className="gb-help-text">
                                    Switching cameras will reconnect the live stream.
                                </p>
                            </div>
                        </div>
                    </section>
                </div>

                <aside className="gb-sidebar">
                    <section className="gb-panel gb-control-panel">
                        <div className="gb-panel-heading">
                            <div>
                                <p className="gb-eyebrow">CONTROL</p>
                                <h2>Operating mode</h2>
                            </div>
                        </div>

                        <div className="gb-mode-switch">
                            <button
                                type="button"
                                className={mode === "MANUAL" ? "active" : ""}
                                aria-pressed={mode === "MANUAL"}
                                onClick={() => changeMode("MANUAL")}
                                disabled={emergencyStopped}
                            >
                                Manual
                            </button>
                            <button
                                type="button"
                                className={mode === "GESTURE" ? "active" : ""}
                                aria-pressed={mode === "GESTURE"}
                                onClick={() => changeMode("GESTURE")}
                                disabled={emergencyStopped}
                            >
                                AI Gesture
                            </button>
                        </div>

                        <div className="gb-command-card">
                            <div className="gb-command-topline">
                                <span>RECOGNIZED GESTURE</span>
                                <span className={gesture.isUncertain ? "gb-uncertain" : "gb-accepted"}>
                                    {gesture.isUncertain ? "UNCERTAIN" : "ACCEPTED"}
                                </span>
                            </div>
                            <strong className="gb-command-name">
                                {mode === "MANUAL"
                                    ? "MANUAL"
                                    : gesture.prediction?.gesture?.toUpperCase() ?? "—"}
                            </strong>
                            <div className="gb-confidence-row">
                                <span>Confidence</span>
                                <strong>
                                    {mode === "GESTURE" && gesture.prediction
                                        ? `${confidence.toFixed(1)}%`
                                        : "—"}
                                </strong>
                            </div>
                            <div className="gb-confidence-track">
                                <div
                                    className="gb-confidence-fill"
                                    style={{
                                        width: `${mode === "GESTURE" ? Math.max(0, Math.min(100, confidence)) : 0}%`,
                                    }}
                                />
                            </div>
                            <div className="gb-accepted-command">
                                <span>ROBOT COMMAND</span>
                                <strong className={gesture.isUncertain && mode === "GESTURE" ? "gb-uncertain" : ""}>
                                    {mode === "MANUAL" ? "KEYBOARD / PAD" : commandLabel}
                                </strong>
                            </div>
                        </div>

                        {mode === "MANUAL" ? (
                            <div className="gb-manual-section">
                                <div className="gb-section-title">
                                    <h3>Manual drive</h3>
                                    <button
                                        type="button"
                                        className="gb-text-button"
                                        onClick={() => setShowManualPad((value) => !value)}
                                    >
                                        {showManualPad ? "Hide pad" : "Show pad"}
                                    </button>
                                </div>
                                {showManualPad && (
                                    <div className="gb-direction-pad">
                                        <button
                                            type="button"
                                            className="gb-dir-up"
                                            onPointerDown={() => setControl("forward", true)}
                                            onPointerUp={() => setControl("forward", false)}
                                            onPointerLeave={() => setControl("forward", false)}
                                            onPointerCancel={() => setControl("forward", false)}
                                            aria-label="Move forward"
                                        >↑</button>
                                        <button
                                            type="button"
                                            className="gb-dir-left"
                                            onPointerDown={() => setControl("left", true)}
                                            onPointerUp={() => setControl("left", false)}
                                            onPointerLeave={() => setControl("left", false)}
                                            onPointerCancel={() => setControl("left", false)}
                                            aria-label="Turn left"
                                        >←</button>
                                        <button
                                            type="button"
                                            className="gb-dir-down"
                                            onPointerDown={() => setControl("backward", true)}
                                            onPointerUp={() => setControl("backward", false)}
                                            onPointerLeave={() => setControl("backward", false)}
                                            onPointerCancel={() => setControl("backward", false)}
                                            aria-label="Move backward"
                                        >↓</button>
                                        <button
                                            type="button"
                                            className="gb-dir-right"
                                            onPointerDown={() => setControl("right", true)}
                                            onPointerUp={() => setControl("right", false)}
                                            onPointerLeave={() => setControl("right", false)}
                                            onPointerCancel={() => setControl("right", false)}
                                            aria-label="Turn right"
                                        >→</button>
                                    </div>
                                )}
                                <p className="gb-help-text">Use W A S D or arrow keys to drive.</p>
                            </div>
                        ) : (
                            <div className="gb-manual-section">
                                <div className="gb-section-title">
                                    <h3>Gesture input</h3>
                                    <span className="gb-small-status">
                                        {gesture.connection}
                                    </span>
                                </div>
                                <p className="gb-help-text">
                                    {gesture.connection === "CONNECTED"
                                        ? gesture.isUncertain
                                            ? "No reliable command. Robot movement is cleared."
                                            : "Stable gesture accepted by the controller."
                                        : "Connect the backend and selected camera to begin."}
                                </p>
                            </div>
                        )}
                    </section>

                    <section className="gb-panel gb-safety-panel">
                        <div className="gb-panel-heading">
                            <div>
                                <p className="gb-eyebrow">SAFETY OVERRIDE</p>
                                <h2>Robot controls</h2>
                            </div>
                        </div>

                        <button
                            type="button"
                            className={`gb-emergency-button ${emergencyStopped ? "is-stopped" : ""}`}
                            onClick={stopRobot}
                            aria-pressed={emergencyStopped}
                        >
                            <span className="gb-stop-symbol">■</span>
                            {emergencyStopped ? "EMERGENCY STOP ACTIVE" : "EMERGENCY STOP"}
                        </button>

                        <div className="gb-safety-actions">
                            <button
                                type="button"
                                className="gb-secondary-button"
                                onClick={resumeRobot}
                                disabled={!emergencyStopped}
                            >
                                Resume
                            </button>
                            <button
                                type="button"
                                className="gb-secondary-button"
                                onClick={resetRobot}
                            >
                                Reset robot
                            </button>
                        </div>
                        {emergencyStopped && (
                            <p className="gb-warning-text">
                                Movement is locked. Resume deliberately to re-enable control.
                            </p>
                        )}
                    </section>
                </aside>
            </section>
        </main>
    );
}
