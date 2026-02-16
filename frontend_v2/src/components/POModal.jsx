import { useState, useEffect, useMemo } from 'react';
import { X, DollarSign, Calendar, Shield, AlertTriangle, CheckCircle, TrendingDown, Zap } from 'lucide-react';
import { toast } from 'sonner';
import AIAdvisorPanel from './AIAdvisorPanel';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * Enhanced PO Modal with Cashflow Intelligence
 * Shows financial impact, risk visualization, and safe/risky actions
 */
export default function POModal({ poData, onClose, onApprove }) {
    const [items, setItems] = useState(poData?.items || []);
    const [impact, setImpact] = useState(null);
    const [loading, setLoading] = useState(true);
    const [cashflowStatus, setCashflowStatus] = useState(null);
    const [riskImpact, setRiskImpact] = useState(null);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    // Calculate total order cost
    const totalCost = useMemo(() => {
        return items.reduce((acc, item) => acc + (item.qty * item.unit_cost), 0);
    }, [items]);

    // Fetch cashflow status and impact
    useEffect(() => {
        const fetchImpact = async () => {
            setLoading(true);
            try {
                const [statusRes, impactRes, riskRes] = await Promise.all([
                    fetch(`${API_URL}/cashflow/status`, { headers }),
                    fetch(`${API_URL}/cashflow/impact?amount=${totalCost}`, { headers }),
                    fetch(`${API_URL}/cashflow/decision-impact?po_cost=${totalCost}`, { headers })
                ]);

                if (statusRes.ok) setCashflowStatus(await statusRes.json());
                if (impactRes.ok) setImpact(await impactRes.json());
                if (riskRes.ok) setRiskImpact(await riskRes.json());
            } catch (e) {
                console.error('Impact fetch error:', e);
            } finally {
                setLoading(false);
            }
        };

        if (totalCost > 0) {
            fetchImpact();
        }
    }, [totalCost]);

    const updateItemQty = (idx, newQty) => {
        const newItems = [...items];
        newItems[idx] = { ...newItems[idx], qty: Math.max(0, parseInt(newQty) || 0) };
        setItems(newItems);
    };

    const reduceToSafe = async () => {
        if (!impact || !cashflowStatus) return;

        const maxSafe = cashflowStatus.max_safe_purchase;
        const currentTotal = totalCost;
        const originalQty = items.reduce((sum, i) => sum + i.qty, 0);

        if (currentTotal <= maxSafe) {
            toast.info('Order is already within safe limits');
            return;
        }

        // Calculate reduction ratio
        const ratio = maxSafe / currentTotal;

        // Apply ratio to all items
        const newItems = items.map(item => ({
            ...item,
            qty: Math.floor(item.qty * ratio)
        }));

        const finalQty = newItems.reduce((sum, i) => sum + i.qty, 0);

        // Track the decision
        try {
            await fetch(`${API_URL}/decisions/track`, {
                method: 'POST',
                headers,
                body: JSON.stringify({
                    decision_type: 'PO_REDUCED_SAFE',
                    order_cost: maxSafe,
                    balance_before: cashflowStatus.bank_balance,
                    balance_after: cashflowStatus.bank_balance - maxSafe,
                    runway_before: cashflowStatus.runway_days,
                    runway_after: impact.runway_after,
                    risk_level: 'LOW',
                    sku_count: items.length,
                    original_qty: originalQty,
                    final_qty: finalQty
                })
            });

            // Log the value saved
            const valueRes = await fetch(`${API_URL}/decisions/value/log`, {
                method: 'POST',
                headers,
                body: JSON.stringify({
                    decision_type: 'PO_REDUCED_SAFE',
                    original_amount: currentTotal,
                    final_amount: maxSafe,
                    sku_count: items.length
                })
            });

            if (valueRes.ok) {
                const valueData = await valueRes.json();
                if (valueData.logged) {
                    toast.success(`💰 Saved €${valueData.cash_saved.toLocaleString()} from this decision!`);
                }
            }
        } catch (e) {
            console.error('Tracking error:', e);
        }

        setItems(newItems);
        toast.success(`Order reduced to safe limit (€${maxSafe.toLocaleString()})`);
    };

    const getRiskColor = (level) => ({
        LOW: { bg: 'bg-green-500', text: 'text-green-700', border: 'border-green-300', light: 'bg-green-50' },
        MEDIUM: { bg: 'bg-yellow-500', text: 'text-yellow-700', border: 'border-yellow-300', light: 'bg-yellow-50' },
        HIGH: { bg: 'bg-orange-500', text: 'text-orange-700', border: 'border-orange-300', light: 'bg-orange-50' },
        CRITICAL: { bg: 'bg-red-500', text: 'text-red-700', border: 'border-red-300', light: 'bg-red-50' }
    })[level] || { bg: 'bg-slate-500', text: 'text-slate-700', border: 'border-slate-300', light: 'bg-slate-50' };

    const riskColors = impact ? getRiskColor(impact.risk_level) : getRiskColor('LOW');

    // Calculate "liquidity thermometer" percentage
    const liquidityPct = impact && cashflowStatus?.bank_balance > 0
        ? Math.max(0, Math.min(100, (impact.balance_after / cashflowStatus.bank_balance) * 100))
        : 100;

    return (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 z-50">
            <div className="bg-white rounded-2xl max-w-4xl w-full max-h-[90vh] overflow-hidden shadow-2xl flex flex-col">
                {/* Header */}
                <div className="bg-gradient-to-r from-blue-600 to-indigo-600 text-white p-6 flex justify-between items-start">
                    <div>
                        <h2 className="text-2xl font-bold flex items-center gap-2">
                            <Zap size={24} /> AI Procurement Order
                        </h2>
                        <p className="text-blue-100 mt-1">Review financial impact before confirming</p>
                    </div>
                    <button onClick={onClose} className="p-2 hover:bg-white/20 rounded-lg transition">
                        <X size={24} />
                    </button>
                </div>

                {/* Content */}
                <div className="flex-1 overflow-y-auto p-6">
                    {/* AI Advisor Panel */}
                    <div className="mb-6">
                        <AIAdvisorPanel
                            contextType="purchase_order"
                            contextData={{ amount: totalCost }}
                        />
                    </div>

                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                        {/* Left: Order Table */}
                        <div className="lg:col-span-2">
                            <h3 className="font-bold text-slate-800 mb-3">Order Items</h3>
                            <div className="border rounded-xl overflow-hidden">
                                <table className="w-full text-sm">
                                    <thead className="bg-slate-50 text-slate-600">
                                        <tr>
                                            <th className="p-3 text-left">Product</th>
                                            <th className="p-3 text-right">Unit Cost</th>
                                            <th className="p-3 text-center">Qty</th>
                                            <th className="p-3 text-right">Total</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y">
                                        {items.map((item, idx) => (
                                            <tr key={idx} className="hover:bg-slate-50">
                                                <td className="p-3 font-medium">{item.name}</td>
                                                <td className="p-3 text-right">€{item.unit_cost}</td>
                                                <td className="p-3 text-center">
                                                    <input
                                                        type="number"
                                                        className="w-20 border rounded-lg p-2 text-center focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                                        value={item.qty}
                                                        onChange={(e) => updateItemQty(idx, e.target.value)}
                                                        min="0"
                                                    />
                                                </td>
                                                <td className="p-3 text-right font-bold">
                                                    €{(item.qty * item.unit_cost).toLocaleString()}
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                    <tfoot className="bg-slate-100 font-bold">
                                        <tr>
                                            <td colSpan="3" className="p-3 text-right">Grand Total:</td>
                                            <td className="p-3 text-right text-lg">€{totalCost.toLocaleString()}</td>
                                        </tr>
                                    </tfoot>
                                </table>
                            </div>
                        </div>

                        {/* Right: Financial Impact Panel */}
                        <div className="space-y-4">
                            <h3 className="font-bold text-slate-800">💰 Financial Impact</h3>

                            {loading ? (
                                <div className="space-y-3">
                                    {[1, 2, 3, 4].map(i => (
                                        <div key={i} className="h-16 bg-slate-100 animate-pulse rounded-lg"></div>
                                    ))}
                                </div>
                            ) : impact?.is_configured === false ? (
                                <div className="bg-amber-50 border border-amber-200 p-4 rounded-xl">
                                    <p className="text-amber-800 text-sm">
                                        <a href="/cashflow" className="font-bold underline">Configure financial settings</a> to see impact analysis
                                    </p>
                                </div>
                            ) : (
                                <>
                                    {/* KPI Cards */}
                                    <div className="grid grid-cols-2 gap-3">
                                        <div className="bg-slate-50 p-3 rounded-xl border">
                                            <DollarSign size={16} className="text-blue-500 mb-1" />
                                            <p className="text-xs text-slate-500">Order Cost</p>
                                            <p className="font-bold text-lg">€{totalCost.toLocaleString()}</p>
                                        </div>
                                        <div className="bg-slate-50 p-3 rounded-xl border">
                                            <TrendingDown size={16} className="text-purple-500 mb-1" />
                                            <p className="text-xs text-slate-500">Balance After</p>
                                            <p className={`font-bold text-lg ${impact?.balance_after < 0 ? 'text-red-600' : ''}`}>
                                                €{impact?.balance_after?.toLocaleString()}
                                            </p>
                                        </div>
                                        <div className="bg-slate-50 p-3 rounded-xl border">
                                            <Calendar size={16} className="text-green-500 mb-1" />
                                            <p className="text-xs text-slate-500">Runway After</p>
                                            <p className="font-bold text-lg">
                                                {impact?.runway_after > 365 ? '∞' : impact?.runway_after} days
                                            </p>
                                        </div>
                                        <div className={`p-3 rounded-xl border ${riskColors.light} ${riskColors.border}`}>
                                            <AlertTriangle size={16} className={riskColors.text} />
                                            <p className="text-xs text-slate-500">Risk Level</p>
                                            <p className={`font-bold text-lg ${riskColors.text}`}>
                                                {impact?.risk_level}
                                            </p>
                                        </div>
                                    </div>

                                    {/* Liquidity Thermometer */}
                                    <div className="bg-slate-50 p-4 rounded-xl border">
                                        <div className="flex justify-between text-xs text-slate-500 mb-2">
                                            <span>Liquidity Impact</span>
                                            <span className={impact?.balance_change_pct < -30 ? 'text-red-600 font-bold' : ''}>
                                                {impact?.balance_change_pct}% of balance
                                            </span>
                                        </div>
                                        <div className="h-4 bg-slate-200 rounded-full overflow-hidden relative">
                                            <div
                                                className={`h-full transition-all duration-500 ${liquidityPct > 60 ? 'bg-green-500' :
                                                    liquidityPct > 30 ? 'bg-yellow-500' :
                                                        liquidityPct > 15 ? 'bg-orange-500' : 'bg-red-500'
                                                    }`}
                                                style={{ width: `${liquidityPct}%` }}
                                            ></div>
                                            {/* Safety line marker */}
                                            <div
                                                className="absolute top-0 bottom-0 w-0.5 bg-red-600"
                                                style={{ left: '30%' }}
                                                title="Safety threshold"
                                            ></div>
                                        </div>
                                        <div className="flex justify-between text-xs mt-1">
                                            <span className="text-red-600">Critical</span>
                                            <span className="text-green-600">Healthy</span>
                                        </div>
                                    </div>

                                    {/* Max Safe Info */}
                                    <div className={`p-4 rounded-xl border ${riskColors.light} ${riskColors.border}`}>
                                        <div className="flex items-start gap-3">
                                            {impact?.is_safe ? (
                                                <CheckCircle className="text-green-600 mt-0.5" size={20} />
                                            ) : (
                                                <AlertTriangle className={`${riskColors.text} mt-0.5`} size={20} />
                                            )}
                                            <div>
                                                <p className={`font-medium ${riskColors.text}`}>
                                                    {impact?.recommendation}
                                                </p>
                                                <p className="text-xs text-slate-500 mt-1">
                                                    Max safe purchase: €{cashflowStatus?.max_safe_purchase?.toLocaleString()}
                                                </p>
                                            </div>
                                        </div>
                                    </div>

                                    {/* Decision Risk Impact */}
                                    {riskImpact && riskImpact.before?.score !== null && (
                                        <div className="bg-gradient-to-r from-slate-50 to-blue-50 p-4 rounded-xl border">
                                            <p className="text-xs text-slate-500 mb-2 font-medium">🎯 Decision Risk Impact</p>
                                            <div className="flex items-center justify-between">
                                                <div className="text-center">
                                                    <span className="text-2xl">{riskImpact.before?.emoji}</span>
                                                    <p className="font-bold text-lg">{riskImpact.before?.score}</p>
                                                    <p className="text-xs text-slate-400">Before</p>
                                                </div>
                                                <div className="flex-1 px-4">
                                                    <div className={`text-center font-bold text-lg ${riskImpact.impact >= 0 ? 'text-green-600' :
                                                        riskImpact.impact >= -10 ? 'text-yellow-600' :
                                                            riskImpact.impact >= -20 ? 'text-orange-600' : 'text-red-600'
                                                        }`}>
                                                        {riskImpact.impact_text}
                                                    </div>
                                                    <div className="h-2 bg-slate-200 rounded-full overflow-hidden mt-1">
                                                        <div
                                                            className={`h-full rounded-full transition-all ${riskImpact.impact >= 0 ? 'bg-green-500' :
                                                                riskImpact.impact >= -10 ? 'bg-yellow-500' :
                                                                    riskImpact.impact >= -20 ? 'bg-orange-500' : 'bg-red-500'
                                                                }`}
                                                            style={{ width: `${Math.max(5, 100 + riskImpact.impact)}%` }}
                                                        />
                                                    </div>
                                                </div>
                                                <div className="text-center">
                                                    <span className="text-2xl">{riskImpact.after?.emoji}</span>
                                                    <p className="font-bold text-lg">{riskImpact.after?.score}</p>
                                                    <p className="text-xs text-slate-400">After</p>
                                                </div>
                                            </div>
                                        </div>
                                    )}
                                </>
                            )}
                        </div>
                    </div>
                </div>

                {/* Footer Actions */}
                <div className={`p-4 border-t flex justify-between items-center ${!impact?.is_safe && impact ? riskColors.light : 'bg-slate-50'}`}>
                    <button
                        onClick={onClose}
                        className="px-4 py-2 text-slate-600 hover:bg-slate-100 rounded-lg transition"
                    >
                        Cancel
                    </button>

                    <div className="flex gap-3">
                        {impact && !impact.is_safe && (
                            <button
                                onClick={reduceToSafe}
                                className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white font-medium rounded-lg flex items-center gap-2 transition"
                            >
                                <Shield size={18} /> Reduce to Safe
                            </button>
                        )}

                        <button
                            onClick={async () => {
                                // Track the decision
                                const decisionType = impact?.is_safe ? 'PO_CREATED' : 'PO_RISK_ACCEPTED';
                                const totalQty = items.reduce((sum, i) => sum + i.qty, 0);

                                try {
                                    await fetch(`${API_URL}/decisions/track`, {
                                        method: 'POST',
                                        headers,
                                        body: JSON.stringify({
                                            decision_type: decisionType,
                                            order_cost: totalCost,
                                            balance_before: cashflowStatus?.bank_balance || 0,
                                            balance_after: impact?.balance_after || 0,
                                            runway_before: cashflowStatus?.runway_days || 0,
                                            runway_after: impact?.runway_after || 0,
                                            risk_level: impact?.risk_level || 'LOW',
                                            sku_count: items.length,
                                            original_qty: totalQty,
                                            final_qty: totalQty
                                        })
                                    });
                                } catch (e) {
                                    console.error('Tracking error:', e);
                                }

                                onApprove?.(items);
                                toast.success('Purchase Order approved and sent!');
                                onClose();
                            }}
                            className={`px-6 py-2 font-medium rounded-lg flex items-center gap-2 transition ${impact?.is_safe
                                ? 'bg-blue-600 hover:bg-blue-700 text-white'
                                : 'bg-orange-500 hover:bg-orange-600 text-white'
                                }`}
                        >
                            {impact?.is_safe ? (
                                <><CheckCircle size={18} /> Approve & Send</>
                            ) : (
                                <><AlertTriangle size={18} /> Proceed with Risk</>
                            )}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}
