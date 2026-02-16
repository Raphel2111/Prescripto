import React, { useState, useEffect } from 'react';
import { AlertCircle, CheckCircle, DollarSign, Calendar, Shield, AlertTriangle, ChevronDown, ChevronUp } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * Enhanced ActionCard with Cashflow Intelligence
 * Shows financial impact for reorder recommendations
 */
export default function ActionCard({ action }) {
    const isHighPriority = action.priority === 'HIGH';
    const [showDetails, setShowDetails] = useState(false);
    const [showFinancial, setShowFinancial] = useState(false);
    const [impact, setImpact] = useState(null);
    const [loadingImpact, setLoadingImpact] = useState(false);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}` };

    // Extract order cost from action if available (parse from action text)
    const extractOrderCost = () => {
        // Try to get from action.expected_impact or calculate from qty * unit cost
        // Default estimation: 30€ per unit for demo
        const qtyMatch = action.action?.match(/(\d+)\s*units?/i);
        const qty = qtyMatch ? parseInt(qtyMatch[1]) : 100;
        return qty * 30; // Estimated cost per unit
    };

    const fetchImpact = async () => {
        if (impact) {
            setShowFinancial(!showFinancial);
            return;
        }

        setLoadingImpact(true);
        const orderCost = extractOrderCost();

        try {
            const res = await fetch(`${API_URL}/cashflow/impact?amount=${orderCost}`, { headers });
            if (res.ok) {
                const data = await res.json();
                setImpact({ ...data, order_cost: orderCost });
                setShowFinancial(true);
            }
        } catch (e) {
            console.error('Impact fetch error:', e);
        } finally {
            setLoadingImpact(false);
        }
    };

    const getRiskBadge = (level) => {
        const colors = {
            LOW: 'bg-green-100 text-green-800 border-green-300',
            MEDIUM: 'bg-yellow-100 text-yellow-800 border-yellow-300',
            HIGH: 'bg-orange-100 text-orange-800 border-orange-300',
            CRITICAL: 'bg-red-100 text-red-800 border-red-300'
        };
        return colors[level] || colors.LOW;
    };

    const isReorderAction = action.action?.toLowerCase().includes('reorder') ||
        action.action?.toLowerCase().includes('order') ||
        action.type === 'RESTOCK';

    return (
        <div className={`p-5 rounded-xl border ${isHighPriority ? 'border-red-100 bg-red-50' : 'border-slate-100 bg-white'} mb-4 transition-all hover:shadow-md`}>
            <div className="flex items-start gap-4">
                <div className={`p-2 rounded-full ${isHighPriority ? 'bg-red-100 text-red-600' : 'bg-blue-100 text-blue-600'}`}>
                    {isHighPriority ? <AlertCircle size={20} /> : <CheckCircle size={20} />}
                </div>
                <div className="flex-1">
                    <div className="flex justify-between items-start">
                        <div>
                            <h4 className="font-bold text-slate-800 text-lg">{action.action}</h4>
                            <p className="text-slate-600 font-medium">Target: {action.product_name}</p>
                        </div>
                        <div className="flex items-center gap-2">
                            {/* Show financial indicator if it's a reorder action */}
                            {isReorderAction && impact && (
                                <span className={`text-xs font-bold px-2 py-1 rounded border ${getRiskBadge(impact.risk_level)}`}>
                                    €€
                                </span>
                            )}
                            <span className={`text-xs font-bold px-2 py-1 rounded uppercase ${isHighPriority ? 'bg-red-200 text-red-800' : 'bg-blue-100 text-blue-800'}`}>
                                {action.priority}
                            </span>
                        </div>
                    </div>

                    <div className="mt-3 flex gap-3 flex-wrap">
                        <button
                            onClick={() => setShowDetails(!showDetails)}
                            className="text-xs font-bold flex items-center gap-1 text-slate-500 hover:text-blue-600"
                        >
                            🧠 AI Analysis {showDetails ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                        </button>

                        {/* Financial Impact Button - only for reorder actions */}
                        {isReorderAction && (
                            <button
                                onClick={fetchImpact}
                                disabled={loadingImpact}
                                className="text-xs font-bold flex items-center gap-1 text-emerald-600 hover:text-emerald-700"
                            >
                                💰 {loadingImpact ? 'Loading...' : 'Financial Impact'}
                                {showFinancial ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                            </button>
                        )}
                    </div>

                    {/* AI Analysis Panel */}
                    {showDetails && (
                        <div className="mt-3 bg-white/50 p-3 rounded-lg border border-slate-200 text-sm space-y-2 animate-in fade-in slide-in-from-top-2">
                            <p className="flex items-center gap-2">
                                <span className="font-bold text-slate-700">Why?</span>
                                <span className="font-medium text-slate-600">
                                    {action.reason?.includes('<') ? "Your stock is dangerously low." : action.reason}
                                </span>
                            </p>
                            <p className="flex items-start gap-2">
                                <span className="font-bold text-slate-700 whitespace-nowrap">Impact:</span>
                                <span className="text-slate-600">Prevents lost sales.</span>
                            </p>
                        </div>
                    )}

                    {/* Financial Impact Panel */}
                    {showFinancial && impact && (
                        <div className="mt-3 bg-gradient-to-br from-slate-50 to-slate-100 p-4 rounded-lg border border-slate-200 animate-in fade-in slide-in-from-top-2">
                            <h5 className="font-bold text-slate-700 mb-3 flex items-center gap-2">
                                <DollarSign size={16} className="text-emerald-600" />
                                Financial Impact Preview
                            </h5>

                            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
                                <div className="bg-white p-2 rounded-lg border">
                                    <p className="text-xs text-slate-500">Order Cost</p>
                                    <p className="font-bold text-slate-800">€{impact.order_cost?.toLocaleString()}</p>
                                </div>
                                <div className="bg-white p-2 rounded-lg border">
                                    <p className="text-xs text-slate-500">Balance After</p>
                                    <p className={`font-bold ${impact.balance_after < 0 ? 'text-red-600' : 'text-slate-800'}`}>
                                        €{impact.balance_after?.toLocaleString()}
                                    </p>
                                </div>
                                <div className="bg-white p-2 rounded-lg border">
                                    <p className="text-xs text-slate-500">Runway After</p>
                                    <p className="font-bold text-slate-800">
                                        {impact.runway_after > 365 ? '∞' : impact.runway_after} days
                                    </p>
                                </div>
                                <div className="bg-white p-2 rounded-lg border">
                                    <p className="text-xs text-slate-500">Risk</p>
                                    <span className={`text-xs font-bold px-2 py-0.5 rounded border ${getRiskBadge(impact.risk_level)}`}>
                                        {impact.risk_level}
                                    </span>
                                </div>
                            </div>

                            {/* Balance change bar */}
                            <div className="mb-3">
                                <div className="flex justify-between text-xs text-slate-500 mb-1">
                                    <span>Balance change</span>
                                    <span className={impact.balance_change_pct < 0 ? 'text-red-600' : 'text-green-600'}>
                                        {impact.balance_change_pct}%
                                    </span>
                                </div>
                                <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                                    <div
                                        className={`h-full transition-all ${impact.is_safe ? 'bg-green-500' : 'bg-orange-500'}`}
                                        style={{ width: `${Math.min(100, Math.max(0, 100 + impact.balance_change_pct))}%` }}
                                    ></div>
                                </div>
                            </div>

                            {/* Recommendation */}
                            <div className={`p-2 rounded-lg text-sm ${impact.is_safe ? 'bg-green-50 text-green-800' : 'bg-orange-50 text-orange-800'}`}>
                                <p className="flex items-center gap-2">
                                    {impact.is_safe ? <CheckCircle size={16} /> : <AlertTriangle size={16} />}
                                    <span className="font-medium">{impact.recommendation}</span>
                                </p>
                            </div>

                            {/* Actions */}
                            {!impact.is_safe && (
                                <div className="mt-3 flex gap-2">
                                    <button className="flex-1 px-3 py-2 bg-green-600 hover:bg-green-700 text-white text-sm font-medium rounded-lg transition">
                                        Reduce to Safe
                                    </button>
                                    <button className="flex-1 px-3 py-2 bg-orange-100 hover:bg-orange-200 text-orange-800 text-sm font-medium rounded-lg transition">
                                        Proceed with Risk
                                    </button>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
