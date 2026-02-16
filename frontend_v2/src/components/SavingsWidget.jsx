import { useState, useEffect } from 'react';
import { Wallet, TrendingUp, Calendar, Shield, Award } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * SavingsWidget - "Money Protected" cumulative display
 * Shows total € saved from protective financial decisions
 */
export default function SavingsWidget({ compact = false }) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);

    const token = localStorage.getItem('prescripto_token');

    useEffect(() => {
        const fetchSavings = async () => {
            try {
                const res = await fetch(`${API_URL}/decisions/value/summary?days=365`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                if (res.ok) {
                    setData(await res.json());
                }
            } catch (e) {
                console.error('SavingsWidget error:', e);
            } finally {
                setLoading(false);
            }
        };
        fetchSavings();
    }, []);

    if (loading) {
        return (
            <div className="bg-white rounded-xl border p-4 animate-pulse">
                <div className="h-16 bg-slate-100 rounded"></div>
            </div>
        );
    }

    if (!data?.has_data) {
        return (
            <div className="bg-gradient-to-br from-emerald-50 to-teal-50 rounded-xl border border-emerald-200 p-4">
                <div className="flex items-center gap-2 mb-2">
                    <Wallet size={18} className="text-emerald-600" />
                    <span className="text-sm font-medium text-emerald-800">Money Protected</span>
                </div>
                <p className="text-slate-500 text-sm">
                    Start making smart decisions to see your savings
                </p>
            </div>
        );
    }

    const { total_cash_protected, total_runway_protected, decision_count, this_week, avg_per_decision } = data;

    // Compact version for sidebar/dashboard
    if (compact) {
        return (
            <div className="bg-gradient-to-br from-emerald-50 to-teal-50 rounded-xl border border-emerald-200 p-4">
                <div className="flex items-center gap-2 mb-1">
                    <Wallet size={16} className="text-emerald-600" />
                    <span className="text-xs text-emerald-700 font-medium">Money Protected</span>
                </div>
                <p className="text-2xl font-bold text-emerald-700">
                    €{total_cash_protected.toLocaleString()}
                </p>
                {this_week > 0 && (
                    <p className="text-xs text-emerald-600 flex items-center gap-1">
                        <TrendingUp size={12} />
                        +€{this_week.toLocaleString()} this week
                    </p>
                )}
            </div>
        );
    }

    // Full version for Cashflow tab
    return (
        <div className="bg-gradient-to-br from-emerald-50 via-teal-50 to-cyan-50 rounded-xl border border-emerald-200 overflow-hidden">
            {/* Header */}
            <div className="p-4 border-b border-emerald-100 bg-white/50">
                <h3 className="font-bold text-emerald-800 flex items-center gap-2">
                    <Wallet className="text-emerald-600" size={20} />
                    Money Protected
                </h3>
                <p className="text-xs text-emerald-600 mt-1">
                    Value saved from smart financial decisions
                </p>
            </div>

            {/* Main Value */}
            <div className="p-6 text-center">
                <p className="text-4xl font-bold text-emerald-700">
                    €{total_cash_protected.toLocaleString()}
                </p>
                {this_week > 0 && (
                    <p className="text-sm text-emerald-600 mt-2 flex items-center justify-center gap-1">
                        <TrendingUp size={14} />
                        +€{this_week.toLocaleString()} this week
                    </p>
                )}
            </div>

            {/* Breakdown */}
            <div className="p-4 bg-white/30 border-t border-emerald-100 grid grid-cols-3 gap-3 text-center">
                <div>
                    <div className="flex items-center justify-center gap-1 text-emerald-600 mb-1">
                        <Shield size={14} />
                    </div>
                    <p className="font-bold text-slate-800">{decision_count}</p>
                    <p className="text-xs text-slate-500">Decisions</p>
                </div>
                <div>
                    <div className="flex items-center justify-center gap-1 text-emerald-600 mb-1">
                        <Calendar size={14} />
                    </div>
                    <p className="font-bold text-slate-800">{total_runway_protected} days</p>
                    <p className="text-xs text-slate-500">Runway Saved</p>
                </div>
                <div>
                    <div className="flex items-center justify-center gap-1 text-emerald-600 mb-1">
                        <Award size={14} />
                    </div>
                    <p className="font-bold text-slate-800">€{avg_per_decision.toLocaleString()}</p>
                    <p className="text-xs text-slate-500">Avg/Decision</p>
                </div>
            </div>

            {/* Best Decision */}
            {data.best_decision && (
                <div className="p-3 bg-emerald-100/50 text-center text-xs">
                    <span className="text-emerald-700">
                        🏆 Best decision: €{data.best_decision.cash_saved.toLocaleString()} saved
                    </span>
                </div>
            )}
        </div>
    );
}


/**
 * DecisionValuePreview - Shows in POModal before confirming
 * "This decision protects..."
 */
export function DecisionValuePreview({ originalAmount, finalAmount }) {
    const [preview, setPreview] = useState(null);
    const [loading, setLoading] = useState(true);

    const token = localStorage.getItem('prescripto_token');

    useEffect(() => {
        const fetchPreview = async () => {
            if (originalAmount <= finalAmount) {
                setPreview(null);
                setLoading(false);
                return;
            }

            try {
                const res = await fetch(
                    `${API_URL}/decisions/value/preview?original=${originalAmount}&final=${finalAmount}`,
                    { headers: { 'Authorization': `Bearer ${token}` } }
                );
                if (res.ok) {
                    setPreview(await res.json());
                }
            } catch (e) {
                console.error('Preview error:', e);
            } finally {
                setLoading(false);
            }
        };

        fetchPreview();
    }, [originalAmount, finalAmount]);

    if (loading || !preview || preview.cash_saved <= 0) {
        return null;
    }

    return (
        <div className="bg-gradient-to-r from-emerald-50 to-teal-50 border border-emerald-200 rounded-xl p-4 mt-4">
            <p className="text-sm font-medium text-emerald-800 mb-3">
                🎯 This decision protects:
            </p>
            <div className="grid grid-cols-3 gap-2 text-center">
                <div className="bg-white/60 rounded-lg p-2">
                    <p className="text-xl font-bold text-emerald-700">
                        €{preview.cash_saved.toLocaleString()}
                    </p>
                    <p className="text-xs text-slate-500">Cash</p>
                </div>
                <div className="bg-white/60 rounded-lg p-2">
                    <p className="text-xl font-bold text-emerald-700">
                        +{preview.runway_saved_days}
                    </p>
                    <p className="text-xs text-slate-500">Days Runway</p>
                </div>
                {preview.risk_reduction > 0 && (
                    <div className="bg-white/60 rounded-lg p-2">
                        <p className="text-xl font-bold text-emerald-700">
                            +{preview.risk_reduction}
                        </p>
                        <p className="text-xs text-slate-500">Risk Points</p>
                    </div>
                )}
            </div>
        </div>
    );
}
