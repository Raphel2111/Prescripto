import React, { useState, useEffect } from 'react';
import { CloudRain, PartyPopper, Zap, AlertTriangle, RotateCcw, TrendingUp, Ship, Activity } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function SimulationPanel() {
    const [delay, setDelay] = useState(0);
    const [surge, setSurge] = useState(0);
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        runSimulation();
    }, [delay, surge]);

    const runSimulation = async () => {
        setLoading(true);
        try {
            const token = localStorage.getItem("prescripto_token");
            const res = await fetch(`${API_URL}/simulation/what-if`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({
                    current_stock: 500,
                    daily_sales: 15,
                    incoming_stock: 600,
                    lead_time: 20, // Incoming normally in 20 days
                    delay_days: delay,
                    surge_pct: surge
                })
            });
            const data = await res.json();
            setResult(data);
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    // Simple SVG Line Chart Helper
    const renderChart = () => {
        if (!result) return null;
        const maxVal = Math.max(...result.baseline, ...result.scenario, 800);
        const pointsBase = result.baseline.map((val, i) => `${i * 10},${100 - (val / maxVal * 100)}`).join(" ");
        const pointsScen = result.scenario.map((val, i) => `${i * 10},${100 - (val / maxVal * 100)}`).join(" ");

        return (
            <svg viewBox={`0 0 ${result.baseline.length * 10} 100`} className="w-full h-full overflow-visible">
                {/* Baseline (Green) */}
                <polyline fill="none" stroke="#10b981" strokeWidth="2" strokeDasharray="4" points={pointsBase} />

                {/* Scenario (Red) */}
                <polyline fill="none" stroke="#ef4444" strokeWidth="3" points={pointsScen} />

                {/* Zero Line */}
                <line x1="0" y1="100" x2="600" y2="100" stroke="#cbd5e1" strokeWidth="1" />
            </svg>
        );
    };

    return (
        <div className="bg-white p-6 rounded-xl border border-slate-200 mb-8 shadow-sm">
            <div className="flex items-center justify-between mb-6">
                <h3 className="font-bold text-slate-900 flex items-center gap-2 text-xl">
                    <Activity className="text-purple-600" /> "What-If" Scenario Planner
                </h3>
                <button onClick={() => { setDelay(0); setSurge(0); }} className="text-xs flex items-center gap-1 text-slate-400 hover:text-slate-600 font-bold uppercase">
                    <RotateCcw size={12} /> Reset to Normal
                </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* CONTROLS */}
                <div className="space-y-6 bg-slate-50 p-6 rounded-xl border border-slate-100">
                    <div>
                        <label className="text-sm font-bold text-slate-700 flex justify-between mb-2">
                            <span className="flex items-center gap-2"><Ship size={16} /> Supplier Delay</span>
                            <span className="text-blue-600">{delay} Days</span>
                        </label>
                        <input
                            type="range" min="0" max="45" value={delay}
                            onChange={e => setDelay(parseInt(e.target.value))}
                            className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                        />
                        <p className="text-xs text-slate-400 mt-1">Simulate port strikes or shipping delays.</p>
                    </div>

                    <div>
                        <label className="text-sm font-bold text-slate-700 flex justify-between mb-2">
                            <span className="flex items-center gap-2"><TrendingUp size={16} /> Demand Surge</span>
                            <span className="text-orange-600">+{surge}%</span>
                        </label>
                        <input
                            type="range" min="0" max="200" value={surge}
                            onChange={e => setSurge(parseInt(e.target.value))}
                            className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-orange-600"
                        />
                        <p className="text-xs text-slate-400 mt-1">Simulate viral trends or seasonal spikes.</p>
                    </div>

                    <div className="pt-4 border-t border-slate-200">
                        <div className="text-xs text-slate-500 font-bold uppercase mb-2">Risk Analysis</div>
                        {result?.summary?.revenue_at_risk > 0 ? (
                            <div className="bg-red-50 border border-red-100 p-3 rounded-lg">
                                <div className="text-red-800 font-bold text-lg">${result.summary.revenue_at_risk.toLocaleString()}</div>
                                <div className="text-red-600 text-xs">Revenue at Risk</div>
                            </div>
                        ) : (
                            <div className="bg-emerald-50 border border-emerald-100 p-3 rounded-lg flex items-center gap-2">
                                <Zap size={16} className="text-emerald-600" />
                                <span className="text-emerald-700 font-bold text-sm">Supply Chain Safe</span>
                            </div>
                        )}
                    </div>
                </div>

                {/* GRAPH */}
                <div className="lg:col-span-2 relative h-64 bg-slate-50 rounded-xl border border-slate-100 flex flex-col justify-end p-4 overflow-hidden group">
                    {/* Legend */}
                    <div className="absolute top-4 left-4 flex gap-4 text-xs font-bold z-10">
                        <span className="flex items-center gap-1 text-emerald-600"><div className="w-3 h-0.5 bg-emerald-500"></div> Expected (Baseline)</span>
                        <span className="flex items-center gap-1 text-red-600"><div className="w-3 h-0.5 bg-red-500"></div> "What-If" Scenario</span>
                    </div>

                    {loading ? (
                        <div className="absolute inset-0 flex items-center justify-center text-slate-400 text-sm animate-pulse">Running Simulation...</div>
                    ) : (
                        <div className="h-48 w-full">
                            {renderChart()}
                        </div>
                    )}

                    {/* Recommendation Overlay */}
                    {result?.summary?.revenue_at_risk > 0 && (
                        <div className="absolute bottom-4 right-4 bg-white/90 backdrop-blur border border-red-200 shadow-lg p-3 rounded-lg max-w-xs animate-in slide-in-from-bottom-2">
                            <div className="flex items-start gap-2">
                                <AlertTriangle className="text-red-500 shrink-0" size={18} />
                                <div>
                                    <div className="font-bold text-red-700 text-sm">Action Required</div>
                                    <div className="text-xs text-slate-600 mt-0.5">{result.summary.recommendation}</div>
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
