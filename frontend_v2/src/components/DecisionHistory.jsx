import { useState, useEffect } from 'react';
import { History, TrendingUp, AlertTriangle, CheckCircle, Shield, Clock, DollarSign, ChevronDown, ChevronUp } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * DecisionHistory - Shows tracked financial decisions and metrics
 */
export default function DecisionHistory() {
    const [history, setHistory] = useState([]);
    const [metrics, setMetrics] = useState(null);
    const [loading, setLoading] = useState(true);
    const [showAll, setShowAll] = useState(false);
    const [filter, setFilter] = useState(null);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}` };

    useEffect(() => {
        const fetchData = async () => {
            try {
                const [historyRes, metricsRes] = await Promise.all([
                    fetch(`${API_URL}/decisions/history?limit=20${filter ? `&decision_type=${filter}` : ''}`, { headers }),
                    fetch(`${API_URL}/decisions/metrics?days=30`, { headers })
                ]);

                if (historyRes.ok) setHistory(await historyRes.json());
                if (metricsRes.ok) setMetrics(await metricsRes.json());
            } catch (e) {
                console.error('DecisionHistory error:', e);
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, [filter]);

    const getDecisionIcon = (type) => {
        const icons = {
            PO_CREATED: { icon: CheckCircle, color: 'text-blue-600 bg-blue-100' },
            PO_REDUCED_SAFE: { icon: Shield, color: 'text-green-600 bg-green-100' },
            PO_RISK_ACCEPTED: { icon: AlertTriangle, color: 'text-orange-600 bg-orange-100' },
            ALERT_VIEWED: { icon: Clock, color: 'text-purple-600 bg-purple-100' },
            ALERT_DISMISSED: { icon: ChevronDown, color: 'text-slate-600 bg-slate-100' }
        };
        return icons[type] || icons.PO_CREATED;
    };

    const formatDecisionType = (type) => {
        const labels = {
            PO_CREATED: 'Order Created',
            PO_REDUCED_SAFE: 'Reduced to Safe',
            PO_RISK_ACCEPTED: 'Risk Accepted',
            ALERT_VIEWED: 'Alert Viewed',
            ALERT_DISMISSED: 'Alert Dismissed'
        };
        return labels[type] || type;
    };

    if (loading) {
        return (
            <div className="bg-white rounded-xl border p-6 animate-pulse">
                <div className="h-6 bg-slate-200 rounded w-1/3 mb-4"></div>
                <div className="space-y-3">
                    {[1, 2, 3].map(i => <div key={i} className="h-16 bg-slate-100 rounded"></div>)}
                </div>
            </div>
        );
    }

    return (
        <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
            {/* Metrics Summary */}
            {metrics && (
                <div className="bg-gradient-to-r from-indigo-50 to-purple-50 p-4 border-b">
                    <h3 className="font-bold text-slate-800 mb-3 flex items-center gap-2">
                        <TrendingUp size={18} className="text-indigo-600" />
                        30-Day Decision Metrics
                    </h3>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                        <div className="bg-white/80 p-3 rounded-lg">
                            <p className="text-xs text-slate-500">Total Decisions</p>
                            <p className="font-bold text-lg">{metrics.total_decisions}</p>
                        </div>
                        <div className="bg-white/80 p-3 rounded-lg">
                            <p className="text-xs text-slate-500">Adjustment Rate</p>
                            <p className="font-bold text-lg text-green-600">{metrics.adjustment_rate_pct}%</p>
                        </div>
                        <div className="bg-white/80 p-3 rounded-lg">
                            <p className="text-xs text-slate-500">Money Saved</p>
                            <p className="font-bold text-lg text-emerald-600">€{metrics.money_saved_by_adjustments?.toLocaleString()}</p>
                        </div>
                        <div className="bg-white/80 p-3 rounded-lg">
                            <p className="text-xs text-slate-500">Alert Engagement</p>
                            <p className="font-bold text-lg">{metrics.alert_engagement_pct}%</p>
                        </div>
                    </div>
                </div>
            )}

            {/* Filter Tabs */}
            <div className="flex gap-2 p-4 border-b overflow-x-auto">
                {[
                    { key: null, label: 'All' },
                    { key: 'PO_CREATED', label: 'Orders' },
                    { key: 'PO_REDUCED_SAFE', label: 'Reduced' },
                    { key: 'PO_RISK_ACCEPTED', label: 'Risk Accepted' }
                ].map(f => (
                    <button
                        key={f.key || 'all'}
                        onClick={() => setFilter(f.key)}
                        className={`px-3 py-1.5 rounded-full text-sm font-medium transition ${filter === f.key
                                ? 'bg-indigo-600 text-white'
                                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                            }`}
                    >
                        {f.label}
                    </button>
                ))}
            </div>

            {/* History List */}
            <div className="divide-y max-h-96 overflow-y-auto">
                {history.length === 0 ? (
                    <div className="p-8 text-center text-slate-500">
                        <History size={40} className="mx-auto mb-2 text-slate-300" />
                        <p>No decisions recorded yet</p>
                        <p className="text-sm">Your PO and alert activity will appear here</p>
                    </div>
                ) : (
                    (showAll ? history : history.slice(0, 5)).map((decision, idx) => {
                        const { icon: Icon, color } = getDecisionIcon(decision.type);
                        return (
                            <div key={idx} className="p-4 hover:bg-slate-50 flex items-start gap-3">
                                <div className={`p-2 rounded-full ${color}`}>
                                    <Icon size={16} />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <div className="flex justify-between items-start">
                                        <div>
                                            <p className="font-medium text-slate-800">
                                                {formatDecisionType(decision.type)}
                                            </p>
                                            {decision.order_cost > 0 && (
                                                <p className="text-sm text-slate-500">
                                                    €{decision.order_cost?.toLocaleString()} order •
                                                    {decision.sku_count} SKUs
                                                </p>
                                            )}
                                        </div>
                                        <span className={`text-xs font-bold px-2 py-0.5 rounded ${decision.risk_level === 'LOW' ? 'bg-green-100 text-green-800' :
                                                decision.risk_level === 'MEDIUM' ? 'bg-yellow-100 text-yellow-800' :
                                                    decision.risk_level === 'HIGH' ? 'bg-orange-100 text-orange-800' :
                                                        'bg-red-100 text-red-800'
                                            }`}>
                                            {decision.risk_level}
                                        </span>
                                    </div>
                                    {decision.type === 'PO_REDUCED_SAFE' && decision.original_qty > 0 && (
                                        <p className="text-xs text-green-600 mt-1">
                                            Reduced from {decision.original_qty} to {decision.final_qty} units
                                        </p>
                                    )}
                                    <p className="text-xs text-slate-400 mt-1">
                                        {new Date(decision.created_at).toLocaleString()}
                                    </p>
                                </div>
                            </div>
                        );
                    })
                )}
            </div>

            {/* Show More */}
            {history.length > 5 && (
                <div className="p-3 border-t">
                    <button
                        onClick={() => setShowAll(!showAll)}
                        className="w-full text-sm text-indigo-600 hover:text-indigo-700 font-medium flex items-center justify-center gap-1"
                    >
                        {showAll ? 'Show Less' : `Show All (${history.length})`}
                        {showAll ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                    </button>
                </div>
            )}
        </div>
    );
}
