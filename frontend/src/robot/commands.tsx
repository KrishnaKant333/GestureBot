import type { RobotCommand, CommandSource } from "./types";

export type CommandRequest = {
    command : RobotCommand;
    source : CommandSource;
    timestamp : number;
}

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