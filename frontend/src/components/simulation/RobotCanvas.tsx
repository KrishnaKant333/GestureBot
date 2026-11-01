"use client";

import { useEffect, useRef } from "react";
import "./simulation.css";

const CANVAS_WIDTH = 760;
const CANVAS_HEIGHT = 560;
const GRID_SIZE = 40;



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

export default function RobotCanvas(){
    const canvasRef = useRef<HTMLCanvasElement | null>(null);

    useEffect(()=>{

        const canvas = canvasRef.current;
        if(!canvas) return;

        const context = canvas.getContext("2d");
        if(!context) return;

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

        // robot draw
        drawRobot(
            context,
            CANVAS_WIDTH/2,
            CANVAS_HEIGHT/2,
            0
        );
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