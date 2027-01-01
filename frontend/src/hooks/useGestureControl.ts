"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export type GestureCommand =
  | "FORWARD"
  | "BACKWARD"
  | "TURN_LEFT"
  | "TURN_RIGHT"
  | "STOP";

export type GestureState =
  | "CONNECTING"
  | "CONNECTED"
  | "DISCONNECTED"
  | "ERROR";

export type HandLandmark = {
  x: number;
  y: number;
};

export type GesturePrediction = {
  gesture: string;
  confidence: number;
  confidence_percent?: number;
  command?: string;
  landmarks?: HandLandmark[];
};

type BackendMessage = {
  type?: string;
  status?: string;
  gesture?: string;
  confidence?: number;
  confidence_percent?: number;
  command?: string;
  message?: string;
  landmarks?: HandLandmark[];
};

type GestureControlOptions = {
  enabled: boolean;
  cameraIndex: number;
  confidenceThreshold?: number;
  stablePredictions?: number;
  predictionTimeoutMs?: number;
};

const WS_BASE =
  process.env.NEXT_PUBLIC_GESTURE_WS_URL ??
  "ws://127.0.0.1:8000/ws/gestures";

const API_BASE =
  process.env.NEXT_PUBLIC_GESTURE_API_URL ??
  "http://127.0.0.1:8000";

function mapGesture(gesture: string): GestureCommand | null {
  const mapping: Record<string, GestureCommand> = {
    stop: "STOP",
    neutral: "STOP",
    backward: "BACKWARD",
    forward: "FORWARD",
    left: "TURN_LEFT",
    right: "TURN_RIGHT",
  };
  return mapping[gesture.toLowerCase()] ?? null;
}

export function useGestureControl({
  enabled,
  cameraIndex,
  confidenceThreshold = 0.30,
  stablePredictions = 3,
  predictionTimeoutMs = 1500,
}: GestureControlOptions) {
  const [connection, setConnection] =
    useState<GestureState>("DISCONNECTED");
  const [prediction, setPrediction] =
    useState<GesturePrediction | null>(null);
  const [acceptedCommand, setAcceptedCommand] =
    useState<GestureCommand>("STOP");
  const [isUncertain, setIsUncertain] = useState(true);

  const candidateRef = useRef<string | null>(null);
  const candidateCountRef = useRef(0);
  const lastPredictionAtRef = useRef(0);

  // Independent MJPEG stream: no Base64 preview updates through React state.
  const cameraPreview = enabled
    ? `${API_BASE}/api/camera/stream?camera_index=${cameraIndex}`
    : null;

  const clearMovement = useCallback(() => {
    setAcceptedCommand("STOP");
  }, []);

  const resetCandidate = useCallback(() => {
    candidateRef.current = null;
    candidateCountRef.current = 0;
  }, []);

  const stopSafely = useCallback(() => {
    resetCandidate();
    clearMovement();
    setIsUncertain(true);
  }, [resetCandidate, clearMovement]);

  useEffect(() => {
    if (!enabled) {
      queueMicrotask(() => {
        setConnection("DISCONNECTED");
        setPrediction(null);
        stopSafely();
      });
      return;
    }

    let socket: WebSocket;
    try {
      const url = new URL(WS_BASE);
      url.searchParams.set("camera_index", String(cameraIndex));
      socket = new WebSocket(url.toString());
    } catch {
      queueMicrotask(() => {
        setConnection("ERROR");
        stopSafely();
      });
      return;
    }

    queueMicrotask(() => {
      setConnection("CONNECTING");
      setPrediction(null);
      stopSafely();
    });

    socket.onopen = () => {
      lastPredictionAtRef.current = Date.now();
      setConnection("CONNECTED");
    };

    socket.onmessage = (event: MessageEvent) => {
      let data: BackendMessage;
      try {
        data = JSON.parse(event.data);
      } catch {
        stopSafely();
        return;
      }

      if (data.type === "status") {
        setConnection("CONNECTED");
        return;
      }
      if (data.type === "error") {
        stopSafely();
        setConnection("ERROR");
        return;
      }
      if (data.type !== "prediction") return;

      if (
        typeof data.gesture !== "string" ||
        typeof data.confidence !== "number" ||
        !Number.isFinite(data.confidence) ||
        data.confidence < 0 ||
        data.confidence > 1
      ) {
        stopSafely();
        return;
      }

      lastPredictionAtRef.current = Date.now();
      const gesture = data.gesture.toLowerCase();
      const confidence = data.confidence;
      const command = mapGesture(gesture);

      const landmarks = Array.isArray(data.landmarks)
        ? data.landmarks.filter(
            (point): point is HandLandmark =>
              !!point &&
              typeof point.x === "number" &&
              typeof point.y === "number" &&
              Number.isFinite(point.x) &&
              Number.isFinite(point.y)
          )
        : [];

      setPrediction({
        gesture,
        confidence,
        confidence_percent: data.confidence_percent ?? confidence * 100,
        command: data.command,
        landmarks,
      });

      if (!command || confidence < confidenceThreshold) {
        stopSafely();
        return;
      }
      if (command === "STOP") {
        stopSafely();
        setIsUncertain(false);
        return;
      }

      if (candidateRef.current === gesture) {
        candidateCountRef.current += 1;
      } else {
        candidateRef.current = gesture;
        candidateCountRef.current = 1;
      }

      if (candidateCountRef.current >= stablePredictions) {
        setAcceptedCommand(command);
        setIsUncertain(false);
      } else {
        clearMovement();
        setIsUncertain(true);
      }
    };

    socket.onerror = () => {
      setConnection("ERROR");
      stopSafely();
    };
    socket.onclose = () => {
      setConnection("DISCONNECTED");
      stopSafely();
    };

    const watchdog = window.setInterval(() => {
      const lastPrediction = lastPredictionAtRef.current;
      if (
        lastPrediction > 0 &&
        Date.now() - lastPrediction > predictionTimeoutMs
      ) {
        stopSafely();
      }
    }, 250);

    return () => {
      window.clearInterval(watchdog);
      socket.onopen = null;
      socket.onmessage = null;
      socket.onerror = null;
      socket.onclose = null;
      socket.close();
      stopSafely();
    };
  }, [
    enabled,
    cameraIndex,
    confidenceThreshold,
    stablePredictions,
    predictionTimeoutMs,
    clearMovement,
    stopSafely,
  ]);

  return {
    connection,
    prediction,
    cameraPreview,
    acceptedCommand,
    isUncertain,
  };
}
