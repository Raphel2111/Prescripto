import React, { useState, useEffect } from 'react';
import { DollarSign, TrendingUp, AlertCircle, ArrowRight, CheckCircle, Zap } from 'lucide-react';
import { toast } from 'sonner';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function SmartPricing() {
    const [analysis, setAnalysis] = useState(null);
    const [loading, setLoading] = useState(true);
    const [appliedFixes, setAppliedFixes] = useState([]);

    useEffect(() => {
        fetchAnalysis();
    }, []);

    const fetchAnalysis = async () => {
        const token = localStorage.getItem("prescripto_token");
        try {
            const res = await fetch(`${API_URL}/pricing/analysis`, { headers: { 'Authorization': `Bearer ${token}` } });
            if (!res.ok) throw new Error("Failed");
            const data = await res.json();
            setAnalysis(data);
        } catch (e) {
            console.error(e);
            toast.error("Could not load pricing data.");
        } finally {
            setLoading(false);
        }
    };

    const applyFix = (id, gain) => {
        setAppliedFixes([...appliedFixes, id]);
        toast.success(`Price updated! Projected gain: +$${gain}/mo`);
    };

    if (loading) return (
        <div className="p-10 flex flex-col items-center justify-center min-h-[60vh]">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600 mb-4"></div>
            <p className="text-slate-500 animate-pulse">Analyzing market elasticity & competitor data...</p>
        </div>
    );

    const totalLost = analysis?.summary.total_lost_profit || 0;
    const realizedGain = analysis?.opportunities
        .filter(op => appliedFixes.includes(op.id))
        .reduce((sum, op) => sum + op.impact, 0) || 0;

    return (
        <div className="max-w-6xl mx-auto space-y-8 pb-32">
            <div className="animate-in fade-in slide-in-from-top-4 duration-700">
                <h1 className="text-3xl font-bold text-slate-900 tracking-tight flex items-center gap-3">
                    <DollarSign className="text-green-600" size={32} /> Smart Pricing Engine
                </h1>
                <p className="text-slate-500 mt-1 text-lg">
                    AI-detected opportunities to increase margin without sacrificing sales.
                </p>
            </div>

            {/* HERO STATS */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Lost Profit Warning */}
                <div className="bg-gradient-to-r from-red-50 to-orange-50 p-8 rounded-2xl border border-red-100 shadow-sm flex items-center justify-between relative overflow-hidden">
                    <div className="relative z-10">
                        <h3 className="text-red-800 font-bold uppercase tracking-wider text-sm mb-2 opacity-80 flex items-center gap-2">
                            <AlertCircle size={16} /> Unrealized Profit (Monthly)
                        </h3>
                        <div className="text-5xl font-black text-red-600">
                            ${(totalLost - realizedGain).toLocaleString()}
                        </div>
                        <p className="text-red-700 mt-2 text-sm font-medium">
                            Money currently being left on the table.
                        </p>
                    </div>
                    <div className="absolute right-0 bottom-0 opacity-10">
                        <TrendingUp size={150} />
                    </div>
                </div>

                {/* Realized Gain */}
                <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm flex items-center justify-between">
                    <div>
                        <h3 className="text-emerald-800 font-bold uppercase tracking-wider text-sm mb-2 opacity-80 flex items-center gap-2">
                            <CheckCircle size={16} /> Profit Reclaimed
                        </h3>
                        <div className="text-5xl font-black text-emerald-500">
                            ${realizedGain.toLocaleString()}
                        </div>
                        <p className="text-emerald-700 mt-2 text-sm font-medium">
                            Projected annual boost: <span className="underline decoration-emerald-300 font-bold">${(realizedGain * 12).toLocaleString()}</span>
                        </p>
                    </div>
                    <div className="bg-emerald-100 p-4 rounded-full text-emerald-600">
                        <Zap size={40} fill="currentColor" />
                    </div>
                </div>
            </div>

            {/* OPPORTUNITIES TABLE */}
            <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden animate-in slide-in-from-bottom-8">
                <div className="p-6 border-b border-slate-100 flex justify-between items-center">
                    <h3 className="font-bold text-slate-800 text-lg">Active Opportunities</h3>
                    <span className="bg-blue-100 text-blue-700 px-3 py-1 rounded-full text-xs font-bold">
                        {analysis?.opportunities.length} Items Found
                    </span>
                </div>

                <div className="overflow-x-auto">
                    <table className="w-full text-left">
                        <thead className="bg-slate-50 text-slate-500 text-xs uppercase font-bold">
                            <tr>
                                <th className="p-5">Product</th>
                                <th className="p-5">Strategy</th>
                                <th className="p-5 text-right">Current Price</th>
                                <th className="p-5 text-right">Competitor</th>
                                <th className="p-5 text-right text-purple-600">AI Suggested</th>
                                <th className="p-5 text-right">Monthly Impact</th>
                                <th className="p-5 text-center">Action</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 text-sm">
                            {analysis?.opportunities.map((op) => {
                                const isFixed = appliedFixes.includes(op.id);
                                return (
                                    <tr key={op.id} className={`hover:bg-slate-50 transition ${isFixed ? 'opacity-50 bg-slate-50' : ''}`}>
                                        <td className="p-5 font-bold text-slate-700">
                                            {op.name}
                                            {isFixed && <span className="ml-2 text-green-600 text-xs border border-green-200 px-1 rounded">UPDATED</span>}
                                        </td>
                                        <td className="p-5 text-slate-500">
                                            <span className="flex items-center gap-1.5">
                                                <div className="w-1.5 h-1.5 rounded-full bg-blue-500"></div>
                                                {op.tactic}
                                            </span>
                                        </td>
                                        <td className="p-5 text-right font-mono text-slate-600">${op.current_price.toFixed(2)}</td>
                                        <td className="p-5 text-right font-mono text-slate-400 line-through">${op.competitor_price.toFixed(2)}</td>
                                        <td className="p-5 text-right font-mono font-bold text-purple-600 bg-purple-50 rounded-lg">
                                            ${op.suggested_price.toFixed(2)}
                                        </td>
                                        <td className="p-5 text-right font-bold text-emerald-600">
                                            +${op.impact.toLocaleString()}
                                        </td>
                                        <td className="p-5 text-center">
                                            <button
                                                onClick={() => applyFix(op.id, op.impact)}
                                                disabled={isFixed}
                                                className={`px-4 py-2 rounded-lg font-bold text-xs transition flex items-center justify-center gap-2 w-full
                                                    ${isFixed
                                                        ? 'bg-slate-200 text-slate-400 cursor-not-allowed'
                                                        : 'bg-green-600 text-white hover:bg-green-700 shadow-lg shadow-green-200'
                                                    }`}
                                            >
                                                {isFixed ? <CheckCircle size={14} /> : "Apply Fix"}
                                            </button>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}
