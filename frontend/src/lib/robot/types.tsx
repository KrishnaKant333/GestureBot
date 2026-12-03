export type RobotCommand = 
    | "FORWARD"
    | "BACKWARD"
    | "TURN_LEFT"
    | "TURN_RIGHT"
    | "STOP";

export type CommandSource = 
    | "KEYBOARD"
    | "MANUAL"
    | "GESTURE";

export type RobotControls = {
    forward: boolean;
    backward: boolean;
    left: boolean;
    right: boolean;
};

export type CommandRequest = {
    command: RobotCommand;
    source: CommandSource;
    timestamp: number;
};