
"use client";

import { useEffect, useRef, useState } from "react";
import "./simulation.css";

import { applyRobotCommand } from "@/lib/robot/commands";

import type {
    RobotCommand,
    RobotControls,
} from "@/lib/robot/types";

import {
    useGestureControl,
} from "@/hooks/useGestureControl";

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

const CANVAS_WIDTH = 760;
const CANVAS_HEIGHT = 560;
const GRID_SIZE = 40;
const ROBOT_RADIUS = 37;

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
    context.translate(x, y);
    context.rotate(angle);

    context.fillStyle = "#525b55";
    context.fillRect(-18, -27, 36, 9);
    context.fillRect(-18, 18, 36, 9);

    context.fillStyle = "#a5b5a7";
    context.beginPath();
    context.roundRect(-25, -18, 50, 36, 8);
    context.fill();

    context.fillStyle = "#35443a";
    context.beginPath();
    context.arc(0, 0, 5, 0, Math.PI * 2);
    context.fill();

    context.fillStyle = "#86afac";
    context.beginPath();
    context.moveTo(29, 0);
    context.lineTo(19, -7);
    context.lineTo(19, 7);
    context.closePath();
    context.fill();

    context.restore();
}

function checkCollision(
    x: number,
    y: number,
    obstacle: Obstacle
): boolean {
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
        distanceX * distanceX + distanceY * distanceY
        <= ROBOT_RADIUS * ROBOT_RADIUS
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

    const [telemetry, setTelemetry] = useState<Telemetry>({
        x: CANVAS_WIDTH / 2,
        y: CANVAS_HEIGHT / 2,
        angle: 0,
        status: "IDLE",
    });

    const gesture = useGestureControl({
        enabled: mode === "GESTURE",
        confidenceThreshold: 0.30,
        stablePredictions: 3,
        predictionTimeoutMs: 1500,
    });

    function setControl(
        control: keyof RobotControls,
        pressed: boolean
    ) {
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

        applyRobotCommand(
            controlsRef.current,
            commandMap[control],
            pressed
        );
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

    // Apply only validated gesture commands.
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

            case "STOP":
            default:
                clearControls(controls);
                break;
        }
    }, [
        mode,
        gesture.connection,
        gesture.acceptedCommand,
        gesture.isUncertain,
        resumeRevision,
    ]);

    // Canvas animation and manual keyboard controls.
    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;

        const context = canvas.getContext("2d");
        if (!context) return;

        const drawingContext: CanvasRenderingContext2D = context;

        let animationId: number;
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

            if (
                [
                    "w", "a", "s", "d",
                    "arrowup", "arrowdown",
                    "arrowleft", "arrowright",
                ].includes(key)
            ) {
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

            if (controls.left) {
                robot.angle -= rotationSpeed * deltaTime;
            }

            if (controls.right) {
                robot.angle += rotationSpeed * deltaTime;
            }

            let movement = 0;

            if (controls.forward) movement += 1;
            if (controls.backward) movement -= 1;

            const nextX =
                robot.x +
                Math.cos(robot.angle) *
                robot.speed *
                movement *
                deltaTime;

            const nextY =
                robot.y +
                Math.sin(robot.angle) *
                robot.speed *
                movement *
                deltaTime;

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

            if (!horizontalCollision) {
                robot.x = boundedX;
            }

            const verticalCollision = obstacles.some((obstacle) =>
                checkCollision(robot.x, boundedY, obstacle)
            );

            if (!verticalCollision) {
                robot.y = boundedY;
            }
        }

        function animate(timestamp: number) {
            if (previousTime === 0) {
                previousTime = timestamp;
            }

            const deltaTime = Math.min(
                (timestamp - previousTime) / 1000,
                0.05
            );

            previousTime = timestamp;

            updateRobot(deltaTime);
            drawEnvironment(drawingContext, robotRef.current);

            if (timestamp - lastTelemetryUpdate >= 100) {
                const robot = robotRef.current;

                const isMoving =
                    controls.forward ||
                    controls.backward ||
                    controls.left ||
                    controls.right;

                let status: Telemetry["status"] = "IDLE";

                if (emergencyStopRef.current) {
                    status = "STOPPED";
                } else if (isMoving) {
                    status = "MOVING";
                }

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
        gesture.prediction?.confidence_percent ?? 0;

    const gestureStatus =
        mode === "MANUAL"
            ? "Manual control"
            : gesture.connection === "CONNECTED"
                ? gesture.isUncertain
                    ? "Waiting for a reliable gesture"
                    : "Gesture accepted"
                : gesture.connection;

    return (
        <div className="simulation-container">
            <div className="simulation-header">
                <div>
                    <h2>Robot Simulation</h2>
                    <p>2D Virtual Environment</p>
                </div>

                <span className="simulation-indicator">
                    SIMULATION
                </span>
            </div>

            <div className="simulation-body">
                <div className="simulation-stage">
                    <canvas
                        ref={canvasRef}
                        width={CANVAS_WIDTH}
                        height={CANVAS_HEIGHT}
                        className="robot-canvas"
                        aria-label="2D robot simulation environment"
                    />
                </div>

                <aside className="simulation-sidebar">
                    <div className="telemetry-panel">
                        <div className="telemetry-heading">
                            <h3>Robot Telemetry</h3>

                            <span
                                className={`telemetry-status ${telemetry.status.toLowerCase()}`}
                            >
                                {telemetry.status}
                            </span>
                        </div>

                        <div className="telemetry-grid">
                            <div className="telemetry-item">
                                <span>Position X</span>
                                <strong>{telemetry.x.toFixed(1)} px</strong>
                            </div>

                            <div className="telemetry-item">
                                <span>Position Y</span>
                                <strong>{telemetry.y.toFixed(1)} px</strong>
                            </div>

                            <div className="telemetry-item">
                                <span>Orientation</span>
                                <strong>{telemetry.angle.toFixed(1)} deg</strong>
                            </div>
                        </div>
                    </div>

                    <div className="robot-controls">
                        <div className="controls-heading">
                            <h3>Control Source</h3>
                            <span>Select one control mode</span>
                        </div>

                        <div className="controls-layout">
                            <button
                                type="button"
                                aria-pressed={mode === "MANUAL"}
                                onClick={() => changeMode("MANUAL")}
                                disabled={emergencyStopped}
                            >
                                Manual
                            </button>

                            <button
                                type="button"
                                aria-pressed={mode === "GESTURE"}
                                onClick={() => changeMode("GESTURE")}
                                disabled={emergencyStopped}
                            >
                                AI Gesture
                            </button>
                        </div>
                    </div>

                    {mode === "GESTURE" && (
                        <div className="telemetry-panel">
                            <div className="telemetry-heading">
                                <h3>Gesture Recognition</h3>

                                <span className="telemetry-status">
                                    {gesture.connection}
                                </span>
                            </div>

                            <div className="telemetry-grid">
                                <div className="telemetry-item">
                                    <span>Prediction</span>
                                    <strong>
                                        {gesture.prediction?.gesture ?? "—"}
                                    </strong>
                                </div>

                                <div className="telemetry-item">
                                    <span>Confidence</span>
                                    <strong>{confidence.toFixed(1)}%</strong>
                                </div>

                                <div className="telemetry-item">
                                    <span>Accepted command</span>
                                    <strong>
                                        {gesture.acceptedCommand}
                                    </strong>
                                </div>
                            </div>

                            <p>{gestureStatus}</p>

                            {gesture.connection !== "CONNECTED" && (
                                <p>
                                    Check that the FastAPI backend is running.
                                </p>
                            )}
                        </div>
                    )}

                    {mode === "MANUAL" && (
                        <div className="robot-controls">
                            <div className="controls-heading">
                                <h3>Manual Controls</h3>
                                <span>WASD / Arrow Keys supported</span>
                            </div>

                            <div className="controls-layout">
                                <div className="direction-pad">
                                    <button
                                        onPointerDown={() => setControl("forward", true)}
                                        onPointerUp={() => setControl("forward", false)}
                                        onPointerLeave={() => setControl("forward", false)}
                                        onPointerCancel={() => setControl("forward", false)}
                                        aria-label="Move forward"
                                    >
                                        ↑
                                    </button>

                                    <div className="direction-middle">
                                        <button
                                            onPointerDown={() => setControl("left", true)}
                                            onPointerUp={() => setControl("left", false)}
                                            onPointerLeave={() => setControl("left", false)}
                                            onPointerCancel={() => setControl("left", false)}
                                            aria-label="Turn left"
                                        >
                                            ←
                                        </button>

                                        <button
                                            onPointerDown={() => setControl("right", true)}
                                            onPointerUp={() => setControl("right", false)}
                                            onPointerLeave={() => setControl("right", false)}
                                            onPointerCancel={() => setControl("right", false)}
                                            aria-label="Turn right"
                                        >
                                            →
                                        </button>
                                    </div>

                                    <button
                                        onPointerDown={() => setControl("backward", true)}
                                        onPointerUp={() => setControl("backward", false)}
                                        onPointerLeave={() => setControl("backward", false)}
                                        onPointerCancel={() => setControl("backward", false)}
                                        aria-label="Move backward"
                                    >
                                        ↓
                                    </button>
                                </div>
                            </div>
                        </div>
                    )}

                    <div className="robot-controls">
                        <div className="controls-heading">
                            <h3>Safety Controls</h3>
                        </div>

                        <div className="controls-layout">
                            <button
                                type="button"
                                onClick={stopRobot}
                                className={`stop-button ${emergencyStopped ? "active" : ""}`}
                                aria-label="Emergency stop"
                                aria-pressed={emergencyStopped}
                            >
                                {emergencyStopped ? "STOPPED" : "EMERGENCY STOP"}
                            </button>

                            <button
                                type="button"
                                onClick={resumeRobot}
                                className="stop-button"
                                disabled={!emergencyStopped}
                            >
                                Resume
                            </button>

                            <button
                                type="button"
                                onClick={resetRobot}
                                className="reset-button"
                            >
                                Reset Simulation
                            </button>
                        </div>
                    </div>
                </aside>
            </div>
        </div>
    );
}
