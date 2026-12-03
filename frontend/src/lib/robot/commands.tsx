import type { 
    RobotCommand,
    CommandSource,
    RobotControls,
    CommandRequest,
} from "./types";

// convert any command to staandarized command req
export function createCommand(
    command: RobotCommand,
    source: CommandSource
): CommandRequest {
    return {
        command, 
        source,
        timestamp: Date.now(),
    };
}

// apply command to robot's control state
export function applyRobotCommand(
    controls: RobotControls,
    command: RobotCommand,
    active: boolean
): void {
    const commandMap: Partial<
    Record<RobotCommand, keyof RobotControls>
    > = {
        FORWARD: "forward",
        BACKWARD: "backward",
        TURN_LEFT: "left",
        TURN_RIGHT: "right",
    };

    if(command == "STOP" && active){
        controls.forward = false;
        controls.backward = false;
        controls.left = false;
        controls.right = false;
        return;
    }
    const control = commandMap[command];
    
    if (control){
        controls[control] = active;
    }
}