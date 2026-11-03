"use client";

import { useEffect, useRef } from "react";
import "./simulation.css";

type RobotState = {
    x: number;
    y: number;
    angle: number;
    speed: number;
};

type ControlKeys = {
    forward: boolean;
    backward: boolean;
    left: boolean;
    right: boolean;
}

type Obstacle = {
    x: number;
    y: number;
    width: number;
    height: number;
};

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

    const controlsRef = useRef<ControlKeys>({
        forward: false,
        backward: false,
        left: false,
        right: false,
    });

    useEffect(()=>{

        const canvas = canvasRef.current;
        if(!canvas) return;

        const context = canvas.getContext("2d");
        if(!context) return;
        
        let animationId: number;
        let previousTime = 0;

        const controls = controlsRef.current;

        // key press
        function handleKeyDown(event: KeyboardEvent){
            const key = event.key.toLowerCase();

            if(["w", "a", "s", "d", "arrowup", "arrowdown", "arrowleft", "arrowright"].includes(key)){
                event.preventDefault();
            }

            if(key == "w" || key == "arrowup"){
                controls.forward = true;
            }

            if(key == "s" || key == "arrowdown"){
                controls.backward = true;
            }

            if(key == "a" || key == "arrowleft"){
                controls.left = true;
            }

            if(key == "d" || key == "arrowright"){
                controls.right = true;
            }
        }

        // key release
        function handleKeyUp(event: KeyboardEvent){
            const key = event.key.toLowerCase();

            if(key == "w" || key == "arrowup"){
                controls.forward = false;
            }

            if(key == "s" || key == "arrowdown"){
                controls.backward = false;
            }

            if(key == "a" || key == "arrowleft"){
                controls.left = false;
            }

            if(key == "d" || key == "arrowright"){
                controls.right = false;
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
            <div className="simulation-header">
                <div>
                    <h2>Robot Simulation</h2>
                    <p>2D Virtual Environment</p>
                </div>
                <span className="simulation-indicator">
                    SIMULATION
                </span>
            </div>
            <canvas
                ref={canvasRef}
                width={CANVAS_WIDTH}
                height={CANVAS_HEIGHT}
                className="robot-canvas"
                aria-label="2D robot simulation environment"
            />
        </div>
    );
}