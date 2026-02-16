import { useState, useEffect } from 'react';
import { ShieldCheck, TrendingUp, Wallet, Timer, Package } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * RiskScore - Financial Risk Score display component
 * Shows the 0-100 score with breakdown visualization
 */
export default function RiskScore({ compact = false }) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);

    const token = localStorage.getItem('prescripto_token');

    useEffect(() => {
        const fetchScore = async () => {
            try {
                const res = await fetch(`${API_URL}/cashflow/risk-score`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                if (res.ok) {
                    setData(await res.json());
                }
            } catch (e) {
                console.error('RiskScore error:', e);
            } finally {
                setLoading(false);
            }
        };
        fetchScore();
    }, []);

    if (loading) {
        return (
            <div className="bg-white rounded-xl border p-4 animate-pulse">
                <div className="h-20 bg-slate-100 rounded"></div>
            </div>
        );
    }

    if (!data || data.score === null) {
        return (
            <div className="bg-slate-50 rounded-xl border p-4 text-center text-slate-500">
                <ShieldCheck size={24} className="mx-auto mb-2 opacity-50" />
                <p className="text-sm">Configure Cashflow to see Risk Score</p>
            </div>
        );
    }

    const { score, level, color, emoji, breakdown, interpretation } = data;

    // Color mapping for Tailwind classes
    const colorMap = {
        red: { bg: 'bg-red-50', border: 'border-red-200', text: 'text-red-700', ring: 'ring-red-500' },
        orange: { bg: 'bg-orange-50', border: 'border-orange-200', text: 'text-orange-700', ring: 'ring-orange-500' },
        yellow: { bg: 'bg-yellow-50', border: 'border-yellow-200', text: 'text-yellow-700', ring: 'ring-yellow-500' },
        green: { bg: 'bg-green-50', border: 'border-green-200', text: 'text-green-700', ring: 'ring-green-500' },
        blue: { bg: 'bg-blue-50', border: 'border-blue-200', text: 'text-blue-700', ring: 'ring-blue-500' }
    };

    const colors = colorMap[color] || colorMap.yellow;

    // Compact version for CashflowBar
    if (compact) {
        return (
            <div className={`flex items-center gap-2 px-3 py-2 rounded-lg ${colors.bg} ${colors.border} border`}>
                <span className="text-lg">{emoji}</span>
                <div>
                    <span className={`font-bold ${colors.text}`}>{score}</span>
                    <span className="text-slate-500 text-sm">/100</span>
                </div>
            </div>
        );
    }

    // Full version for dashboard
    return (
        <div className={`rounded-xl border overflow-hidden ${colors.border} ${colors.bg}`}>
            {/* Header */}
            <div className="p-4 border-b border-slate-100 bg-white">
                <div className="flex items-center justify-between">
                    <h3 className="font-bold text-slate-800 flex items-center gap-2">
                        <ShieldCheck className={colors.text} size={20} />
                        Financial Risk Score
                    </h3>
                    <div className={`px-3 py-1 rounded-full text-sm font-medium ${colors.bg} ${colors.text}`}>
                        {level.replace('_', ' ')}
                    </div>
                </div>
            </div>

            {/* Score Display */}
            <div className="p-6 text-center">
                <div className="relative inline-block">
                    {/* Circular progress background */}
                    <svg className="w-32 h-32 transform -rotate-90">
                        <circle
                            cx="64" cy="64" r="56"
                            stroke="#e2e8f0"
                            strokeWidth="12"
                            fill="none"
                        />
                        <circle
                            cx="64" cy="64" r="56"
                            stroke={color === 'red' ? '#ef4444' :
                                color === 'orange' ? '#f97316' :
                                    color === 'yellow' ? '#eab308' :
                                        color === 'green' ? '#22c55e' : '#3b82f6'}
                            strokeWidth="12"
                            fill="none"
                            strokeDasharray={`${(score / 100) * 352} 352`}
                            strokeLinecap="round"
                        />
                    </svg>
                    <div className="absolute inset-0 flex items-center justify-center">
                        <div>
                            <span className="text-4xl font-bold text-slate-800">{score}</span>
                            <span className="text-slate-400">/100</span>
                        </div>
                    </div>
                </div>

                <p className="mt-4 text-sm text-slate-600 max-w-sm mx-auto">
                    {interpretation}
                </p>
            </div>

            {/* Breakdown */}
            {breakdown && (
                <div className="p-4 bg-white border-t grid grid-cols-2 gap-3">
                    <SubscoreBar
                        icon={<Wallet size={14} />}
                        label="Liquidity"
                        score={breakdown.liquidity.score}
                        weight={breakdown.liquidity.weight}
                    />
                    <SubscoreBar
                        icon={<Timer size={14} />}
                        label="Runway"
                        score={breakdown.runway.score}
                        weight={breakdown.runway.weight}
                    />
                    <SubscoreBar
                        icon={<TrendingUp size={14} />}
                        label="Purchase Pressure"
                        score={breakdown.purchase_pressure.score}
                        weight={breakdown.purchase_pressure.weight}
                    />
                    <SubscoreBar
                        icon={<Package size={14} />}
                        label="Inventory Exposure"
                        score={breakdown.inventory_exposure.score}
                        weight={breakdown.inventory_exposure.weight}
                    />
                </div>
            )}
        </div>
    );
}

function SubscoreBar({ icon, label, score, weight }) {
    const barColor = score >= 70 ? 'bg-green-500' :
        score >= 50 ? 'bg-yellow-500' :
            score >= 30 ? 'bg-orange-500' : 'bg-red-500';

    return (
        <div className="text-sm">
            <div className="flex items-center justify-between mb-1">
                <span className="flex items-center gap-1 text-slate-600">
                    {icon} {label}
                </span>
                <span className="font-medium text-slate-700">{Math.round(score)}</span>
            </div>
            <div className="w-full h-1.5 bg-slate-200 rounded-full overflow-hidden">
                <div
                    className={`h-full rounded-full ${barColor} transition-all`}
                    style={{ width: `${score}%` }}
                />
            </div>
            <div className="text-xs text-slate-400 mt-0.5">
                Weight: {Math.round(weight * 100)}%
            </div>
        </div>
    );
}
