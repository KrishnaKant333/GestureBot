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