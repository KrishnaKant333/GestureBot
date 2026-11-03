"use client";

import { useState } from "react";
import { checkBackendHealth } from "@/lib/api";

import RobotCanvas from "@/components/simulation/RobotCanvas";

export default function Home() {
    const [status, setStatus] = useState("Not checked");
    const [loading, setLoading] = useState(false);

    async function handleHealthCheck() {
        try {
            setLoading(true);
            setStatus("Checking...");

            const data = await checkBackendHealth();

            setStatus(data.status);
            // this data.status is definede in app.py last block ye status aur useStatus ka status different
        } catch (error) {
            console.error(error);
            setStatus("Connection failed");
        } finally {
            setLoading(false);
        }
    }

    return (
        <main className="min-h-screen bg-zinc-950 text-white px-4 py-10">
            <div className="w-full max-w-[1440px] mx-auto px-6 lg:px-10 space-y-8">

                <header>
                    <h1 className="text-4xl font-bold">
                        GestureBot
                    </h1>

                    <p className="text-zinc-400 mt-2">
                        Vision-Controlled Robot Command System
                    </p>
                </header>

                <section className="border border-zinc-800 rounded-xl p-6 space-y-5">
                    <h2 className="text-xl font-semibold">
                        System Status
                    </h2>

                    <div className="flex items-center justify-between">
                        <span className="text-zinc-400">
                            Backend Connection
                        </span>

                        <span className="font-medium">
                            {status}
                        </span>
                    </div>

                    <button
                        onClick={handleHealthCheck}
                        disabled={loading}
                        className="bg-white text-black px-5 py-2 rounded-md hover:bg-zinc-200 disabled:opacity-50"
                    >
                        {loading ? "Checking..." : "Check Backend"}
                    </button>
                </section>

                <RobotCanvas />
            </div>
        </main>
    );
}