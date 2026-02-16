import React, { useEffect, useState } from 'react';
import { DollarSign, Trash2, TrendingDown, ArrowRight, AlertTriangle } from 'lucide-react';
import Skeleton from './Skeleton';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function Profitability({ token }) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [liquidatedAmount, setLiquidatedAmount] = useState(0);

    useEffect(() => {
        fetchHealth();
    }, []);

    const fetchHealth = async () => {
        try {
            // Parallel Fetch
            const [healthRes, profitRes] = await Promise.all([
                fetch(`${API_URL}/analytics/inventory`, { headers: { 'Authorization': `Bearer ${token}` } }),
                fetch(`${API_URL}/analytics/profit`, { headers: { 'Authorization': `Bearer ${token}` } })
            ]);

            const health = await healthRes.json();
            const profit = await profitRes.json();

            // Merge Data
            setData({ ...health, profit });
            setLoading(false);
        } catch (e) {
            console.error(e);
            setLoading(false);
        }
    };

    const handleLiquidation = (value) => {
        // Simulate liquidation (Cash recovery)
        setLiquidatedAmount(prev => prev + (value * 0.7)); // Recover 70%
    };

    if (loading) return <Skeleton className="h-64 w-full rounded-xl" />;

    return (
        <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm animate-in fade-in">
            <div className="flex items-center justify-between mb-6">
                <div>
                    <h2 className="text-xl font-bold text-slate-800 flex items-center gap-2">
                        <DollarSign className="text-emerald-600" /> Hidden Money Finder
                    </h2>
                    <p className="text-slate-500 text-sm">We found money trapped in unsold products. Let's get it back.</p>
                </div>
                {data?.total_trapped_cash > 0 && (
                    <div className="bg-red-50 text-red-700 px-4 py-2 rounded-lg text-sm font-bold flex items-center gap-2 border border-red-100">
                        <AlertTriangle size={16} />
                        ${data.total_trapped_cash.toLocaleString()} Trapped in Dead Stock
                    </div>
                )}
            </div>

            {liquidatedAmount > 0 && (
                <div className="mb-6 bg-emerald-50 border border-emerald-100 p-4 rounded-lg flex items-center justify-between animate-in slide-in-from-top-2">
                    <div className="flex items-center gap-3">
                        <div className="bg-emerald-100 p-2 rounded-full text-emerald-600">
                            <TrendingDown size={20} className="rotate-180" /> {/* Arrow Up actually */}
                        </div>
                        <div>
                            <h4 className="font-bold text-emerald-800">Cashflow Recovered</h4>
                            <p className="text-emerald-600 text-sm">Simulated recovery from liquidation campaign.</p>
                        </div>
                    </div>
                    <span className="text-2xl font-bold text-emerald-700">+${liquidatedAmount.toLocaleString([], { maximumFractionDigits: 0 })}</span>
                </div>
            )}

            <div className="space-y-4">
                <h3 className="font-bold text-slate-700 text-sm uppercase tracking-wide">Liquidation Opportunities</h3>

                {data?.dead_stock_items?.length === 0 ? (
                    <p className="text-slate-400 text-sm italic py-4">Great job! No dead stock detected.</p>
                ) : (
                    <div className="border border-slate-100 rounded-lg overflow-hidden">
                        <table className="w-full text-sm text-left">
                            <thead className="bg-slate-50 text-slate-500 font-medium">
                                <tr>
                                    <th className="p-3">Product</th>
                                    <th className="p-3">Stock (Unsold &gt;90d)</th>
                                    <th className="p-3">Trapped Value</th>
                                    <th className="p-3 text-right">Action</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100">
                                {data?.dead_stock_items?.map(item => (
                                    <tr key={item.id} className="group hover:bg-slate-50 transition">
                                        <td className="p-3 font-medium text-slate-700">{item.name}</td>
                                        <td className="p-3 text-slate-500">{item.qty} units</td>
                                        <td className="p-3 text-red-600 font-mono font-bold">${item.total_value.toLocaleString()}</td>
                                        <td className="p-3 text-right">
                                            <button
                                                onClick={(e) => {
                                                    handleLiquidation(item.total_value);
                                                    e.currentTarget.disabled = true;
                                                    e.currentTarget.textContent = "Campaign Active";
                                                }}
                                                className="bg-white border border-slate-200 text-slate-600 px-3 py-1 rounded hover:bg-emerald-50 hover:text-emerald-600 hover:border-emerald-200 text-xs font-bold transition flex items-center gap-1 ml-auto disabled:opacity-50 disabled:bg-slate-100 disabled:text-slate-400"
                                            >
                                                <DollarSign size={12} /> Clear Stock & Get Cash
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
            {/* Margin Analysis Section */}
            <div className="mt-8 border-t border-slate-100 pt-8 animate-in fade-in slide-in-from-top-4 duration-500 delay-100">
                <div className="flex items-center justify-between mb-4">
                    <div>
                        <h3 className="text-lg font-bold text-slate-800 flex items-center gap-2">
                            <TrendingDown size={20} className="text-blue-600" /> True Margin Inspector
                        </h3>
                        <p className="text-slate-500 text-xs">Based on (Price - Cost).</p>
                    </div>
                    <div className="text-right">
                        <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Avg Margin</span>
                        <div className="text-2xl font-bold text-slate-700">{data?.profit?.average_margin}%</div>
                    </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Negative Margins (Losers) */}
                    <div className="bg-red-50 rounded-lg p-4 border border-red-100">
                        <h4 className="font-bold text-red-800 text-sm flex items-center gap-2 mb-3">
                            <AlertTriangle size={16} /> Stop Selling These (Negative Margin)
                        </h4>
                        {data?.profit?.negative_items?.length === 0 ? (
                            <p className="text-slate-400 text-xs italic">All products are profitable! 🎉</p>
                        ) : (
                            <ul className="space-y-2">
                                {data?.profit?.negative_items?.map(p => (
                                    <li key={p.id} className="bg-white p-2 rounded border border-red-100 flex justify-between items-center">
                                        <span className="text-sm font-medium text-slate-700">{p.name}</span>
                                        <span className="text-xs font-bold text-red-600">Loss: ${Math.abs(p.profit)}/unit</span>
                                    </li>
                                ))}
                            </ul>
                        )}
                    </div>

                    {/* Cash Cows (Winners) */}
                    <div className="bg-emerald-50 rounded-lg p-4 border border-emerald-100">
                        <h4 className="font-bold text-emerald-800 text-sm flex items-center gap-2 mb-3">
                            <ArrowRight size={16} /> Your Cash Cows (Top Margin)
                        </h4>
                        <ul className="space-y-2">
                            {data?.profit?.top_performers?.map(p => (
                                <li key={p.id} className="bg-white p-2 rounded border border-emerald-100 flex justify-between items-center">
                                    <span className="text-sm font-medium text-slate-700">{p.name}</span>
                                    <span className="text-xs font-bold text-emerald-600">{p.margin_pct}% Margin</span>
                                </li>
                            ))}
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    );
}
