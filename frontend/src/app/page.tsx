"use client";

import { useState } from "react";
import { checkBackendHealth } from "@/lib/api";
import RobotCanvas from "@/components/simulation/RobotCanvas";

type BackendState = "Not checked" | "Checking..." | "Connected" | "Connection failed";

export default function Home() {
    const [status, setStatus] = useState<BackendState>("Not checked");
    const [loading, setLoading] = useState(false);

    async function handleHealthCheck() {
        try {
            setLoading(true);
            setStatus("Checking...");

            const data = await checkBackendHealth();
            setStatus(data.status === "healthy" ? "Connected" : "Connection failed");
        } catch (error) {
            console.error(error);
            setStatus("Connection failed");
        } finally {
            setLoading(false);
        }
    }

    const isConnected = status === "Connected";

    return (
        <main className="app-shell">
            <header className="app-header">
                <div className="app-brand">
                    <div className="app-brand-mark">G</div>
                    <div>
                        <p className="app-kicker">INNOVATION & ROBOTICS LAB</p>
                        <h1>GestureBot</h1>
                    </div>
                </div>

                <div className="app-header-actions">
                    <div className={`backend-indicator ${isConnected ? "is-online" : status === "Connection failed" ? "is-error" : ""}`}>
                        <span className="status-dot" />
                        <strong>{status}</strong>
                    </div>
                    <button
                        type="button"
                        className="health-check-button"
                        onClick={handleHealthCheck}
                        disabled={loading}
                    >
                        {loading ? "Checking…" : "Check API"}
                    </button>
                </div>
            </header>

            <RobotCanvas />

            <footer className="app-footer">
                <span>GESTUREBOT · VISION-BASED CONTROL</span>
                <span>Software simulation only</span>
            </footer>
        </main>
    );
}
