"use client";

import { useEffect, useRef, useState } from "react";
import "./simulation.css";
import { 
    applyRobotCommand,
} from "@/lib/robot/commands";

import type {
    RobotCommand,
    RobotControls,
} from "@/lib/robot/types";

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
    x: number,
    y: number,
    angle: number,
    status: "IDLE" | "MOVING" | "STOPPED";
}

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
){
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
    context.fillStyle = "a5b5a7";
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

    // restore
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

    const distanceSquared =
        distanceX * distanceX +
        distanceY * distanceY;

    return distanceSquared <= ROBOT_RADIUS * ROBOT_RADIUS;
}

function drawEnvironment(
    context: CanvasRenderingContext2D,
    robot: RobotState
){
    context.fillStyle = "#0b0f0d";
    context.fillRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

    context.strokeStyle = "#202923";
    context.lineWidth = 1;

    // horizontal lines
    for(let x = 0; x <= CANVAS_WIDTH; x += GRID_SIZE){
        context.beginPath();
        context.moveTo(x, 0);
        context.lineTo(x, CANVAS_HEIGHT);
        context.stroke();
    }
    
    // vertical lines
    for(let y = 0; y <= CANVAS_HEIGHT; y += GRID_SIZE){
        context.beginPath();
        context.moveTo(0, y);
        context.lineTo(CANVAS_WIDTH, y);
        context.stroke();
    }

    // draw obstacle
    obstacles.forEach((obstacle)=>{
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

    // robot draw
    drawRobot(
        context,
        robot.x,
        robot.y,
        robot.angle
    );
}

export default function RobotCanvas(){
    const canvasRef = useRef<HTMLCanvasElement | null>(null);

    const robotRef = useRef<RobotState>({
        x: CANVAS_WIDTH / 2,
        y: CANVAS_HEIGHT / 2,
        angle: 0,
        speed: 120,
    });
    const emergencyStopRef = useRef(false);
    const [emergencyStopped, setEmergencyStopped] = useState(false);

    const controlsRef = useRef<RobotControls>({
        forward: false,
        backward: false,
        left: false,
        right: false,
    });

    const [telemetry, setTelemetry] = useState<Telemetry>({
        x:CANVAS_WIDTH/2,
        y:CANVAS_HEIGHT/2,
        angle: 0,
        status: "IDLE",
    });

    function setControl(
        control: keyof RobotControls,
        pressed: boolean
    ) {
        if (emergencyStopRef.current && pressed) {
            return;
        }

        const commandMap : Record<
        keyof RobotControls,
        RobotCommand
        > = {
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

    function stopRobot(){
        controlsRef.current.forward = false;
        controlsRef.current.backward = false;
        controlsRef.current.left = false;
        controlsRef.current.right = false;

        emergencyStopRef.current = true;
        setEmergencyStopped(true);
    }

    function resetRobot() {
        controlsRef.current.forward = false;
        controlsRef.current.backward = false;
        controlsRef.current.left = false;
        controlsRef.current.right = false;

        emergencyStopRef.current = false;
        setEmergencyStopped(false);

        robotRef.current.x = CANVAS_WIDTH / 2;
        robotRef.current.y = CANVAS_HEIGHT / 2;
        robotRef.current.angle = 0;
    }

    function resumeRobot(){
        emergencyStopRef.current = false;
        setEmergencyStopped(false);
    }

    useEffect(()=>{

        const canvas = canvasRef.current;
        if(!canvas) return;

        const context = canvas.getContext("2d");
        if(!context) return;
        
        let animationId: number;
        let previousTime = 0;
        let lastTelemetryUpdate = 0;

        const controls = controlsRef.current;

        // key press
        function handleKeyDown(event: KeyboardEvent){
            if (emergencyStopRef.current) {
                return;
            }
            const key = event.key.toLowerCase();

            if(["w", "a", "s", "d", "arrowup", "arrowdown", "arrowleft", "arrowright"].includes(key)){
                event.preventDefault();
            }

            if(key == "w" || key == "arrowup"){
                applyRobotCommand(controls, "FORWARD", true);
            }

            if(key == "s" || key == "arrowdown"){
                applyRobotCommand(controls, "BACKWARD", true);
            }

            if(key == "a" || key == "arrowleft"){
                applyRobotCommand(controls, "TURN_LEFT", true);
            }

            if(key == "d" || key == "arrowright"){
                applyRobotCommand(controls, "TURN_RIGHT", true);
            }
        }

        // key release
        function handleKeyUp(event: KeyboardEvent){
            const key = event.key.toLowerCase();

            if(key == "w" || key == "arrowup"){
                applyRobotCommand(controls, "FORWARD", false);
            }

            if(key == "s" || key == "arrowdown"){
                applyRobotCommand(controls, "BACKWARD", false);
            }

            if(key == "a" || key == "arrowleft"){
                applyRobotCommand(controls, "TURN_LEFT", false);
            }

            if(key == "d" || key == "arrowright"){
                applyRobotCommand(controls, "TURN_RIGHT", false);
            }
        }

        // prevent movement to continue if window loses focus
        function handleBlur(){
            controls.forward = false;
            controls.backward = false;
            controls.left = false;
            controls.right = false;
        }

        // update robot posisiton
        function updateRobot(deltaTime: number){
            const robot = robotRef.current;

            const rotationSpeed = Math.PI;

            if(emergencyStopRef.current){
                return;
            }

            if(controls.left){
                robot.angle -= rotationSpeed*deltaTime;
            }

            if(controls.right){
                robot.angle += rotationSpeed*deltaTime;
            }

            let movement = 0;

            if(controls.forward) movement += 1;
            if(controls.backward) movement -= 1;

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

            // Horizontal collision check
            const horizontalCollision = obstacles.some((obstacle) =>
                checkCollision(boundedX, robot.y, obstacle)
            );

            if (!horizontalCollision) {
                robot.x = boundedX;
            }

            // Vertical collision check
            const verticalCollision = obstacles.some((obstacle) =>
                checkCollision(robot.x, boundedY, obstacle)
            );

            if (!verticalCollision) {
                robot.y = boundedY;
            }
        }
        
        function animate(timestamp: number){
            if(previousTime === 0){
                previousTime = timestamp;
            }

            const deltaTime = Math.min(
                (timestamp - previousTime) / 1000,
                0.05
            )

            previousTime = timestamp;

            updateRobot(deltaTime);

            drawEnvironment(context, robotRef.current);

            // update telemetry every 100 ms
            if(timestamp - lastTelemetryUpdate >= 100){
                const robot = robotRef.current;
                const controls = controlsRef.current;

                const isMoving = 
                    controls.forward ||
                    controls.backward ||
                    controls.left ||
                    controls.right;
                
                let status: Telemetry["status"] = "IDLE";

                if(emergencyStopRef.current){
                    status = "STOPPED";
                } else if(isMoving){
                    status = "MOVING";
                }

                setTelemetry({
                    x: robot.x,
                    y: robot.y,
                    angle: ((robot.angle*180/Math.PI)%360 + 360)%360,
                    // first mod 360 for range, + 360 to eat up negative angles, last mod 360 for range again if broken in adding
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
        
        return()=>{
            cancelAnimationFrame(animationId);
            
            window.removeEventListener("keydown", handleKeyDown);
            window.removeEventListener("keyup", handleKeyUp);
            window.removeEventListener("blur", handleBlur);

            
        };

    }, []);
    
    return(
        <div className="simulation-container">
            {/* header */}
            <div className="simulation-header">
                <div>
                    <h2>Robot Simulation</h2>
                    <p>2D Virtual Environment</p>
                </div>
                <span className="simulation-indicator">
                    SIMULATION
                </span>
            </div>

            {/* canvas */}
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
                {/* telemetry */}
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

        {/* control panel */}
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
                                        onClick={stopRobot}
                                        className={`stop-button ${emergencyStopped ? "active" : ""}`}
                                        aria-label="Emergency stop"
                                        aria-pressed={emergencyStopped}
                                    >
                                        {emergencyStopped ? "STOPPED" : "STOP"}
                                    </button>
                                    <button 
                                        onClick={resumeRobot}
                                        className="stop-button"
                                        aria-label="Emergency stop"
                                    >
                                        Resume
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
                            <button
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