import { useState, useEffect } from 'react';
import {
    Bot, Sparkles, AlertTriangle, CheckCircle, TrendingDown,
    ArrowRight, Calculator, ShieldCheck, XCircle
} from 'lucide-react';
import { toast } from 'sonner';

/**
 * AIAdvisorPanel - Intelligent Financial Recommendations
 * Sprint 17: AI Financial Advisor 2.0
 */
export default function AIAdvisorPanel({ contextType = 'general', contextData = {}, compact = false }) {
    const [recommendation, setRecommendation] = useState(null);
    const [loading, setLoading] = useState(true);

    const token = localStorage.getItem('prescripto_token');

    useEffect(() => {
        fetchRecommendation();
    }, [contextData, contextType]);

    const fetchRecommendation = async () => {
        try {
            setLoading(true);
            const res = await fetch(`${import.meta.env.VITE_API_URL}/ai/recommendation`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    context_type: contextType,
                    context_data: contextData
                })
            });

            if (res.ok) {
                setRecommendation(await res.json());
            }
        } catch (e) {
            console.error('AI Error:', e);
        } finally {
            setLoading(false);
        }
    };

    if (loading) {
        return (
            <div className={`flex items-center gap-3 p-4 rounded-xl border bg-slate-50 animate-pulse ${compact ? 'text-sm' : ''}`}>
                <div className="w-8 h-8 rounded-full bg-slate-200"></div>
                <div className="flex-1 space-y-2">
                    <div className="h-4 bg-slate-200 rounded w-3/4"></div>
                    <div className="h-3 bg-slate-200 rounded w-1/2"></div>
                </div>
            </div>
        );
    }

    if (!recommendation) return null;

    const riskColors = {
        low: 'bg-emerald-50 border-emerald-200 text-emerald-800',
        medium: 'bg-amber-50 border-amber-200 text-amber-800',
        high: 'bg-orange-50 border-orange-200 text-orange-800',
        critical: 'bg-red-50 border-red-200 text-red-800',
        unknown: 'bg-slate-50 border-slate-200 text-slate-800'
    };

    const theme = riskColors[recommendation.risk_level] || riskColors.unknown;

    return (
        <div className={`relative overflow-hidden rounded-xl border ${theme} transition-all duration-300`}>
            {/* Header */}
            <div className="p-4 flex items-start gap-4">
                <div className="p-2 rounded-lg bg-white/50 backdrop-blur-sm shadow-sm shrink-0">
                    {recommendation.risk_level === 'low' ? (
                        <Sparkles className="text-emerald-600" size={24} />
                    ) : recommendation.risk_level === 'critical' ? (
                        <XCircle className="text-red-600" size={24} />
                    ) : (
                        <Bot className="text-indigo-600" size={24} />
                    )}
                </div>

                <div className="flex-1">
                    <div className="flex items-center justify-between mb-1">
                        <h3 className="font-bold flex items-center gap-2">
                            {recommendation.title || 'AI Advisor'}
                            <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-white/50 border border-current uppercase">
                                {recommendation.risk_level} Risk
                            </span>
                        </h3>
                    </div>
                    <p className="text-sm font-medium opacity-90 leading-relaxed">
                        "{recommendation.summary}"
                    </p>

                    {/* Insights List */}
                    {recommendation.insights && recommendation.insights.length > 0 && !compact && (
                        <ul className="mt-3 space-y-1">
                            {recommendation.insights.map((insight, i) => (
                                <li key={i} className="flex items-start gap-2 text-sm opacity-80">
                                    <ArrowRight size={14} className="mt-1 shrink-0" />
                                    <span>{insight}</span>
                                </li>
                            ))}
                        </ul>
                    )}
                </div>
            </div>

            {/* Actions Footer */}
            {!compact && recommendation.actions && recommendation.actions.length > 0 && (
                <div className="px-4 py-3 bg-white/40 border-t border-black/5 flex gap-2">
                    {recommendation.actions.map((action, i) => (
                        <button
                            key={i}
                            className="flex-1 bg-white hover:bg-white/80 transition shadow-sm border border-black/5 rounded-lg px-3 py-1.5 text-sm font-medium text-slate-700 flex items-center justify-center gap-2"
                            onClick={() => toast.info('Action triggered: ' + action.label)}
                        >
                            {action.label}
                            {action.impact && (
                                <span className={`text-xs ml-1 ${action.impact.includes('+') ? 'text-emerald-600 font-bold' : 'text-slate-500'
                                    }`}>
                                    ({action.impact})
                                </span>
                            )}
                        </button>
                    ))}
                </div>
            )}

            {/* Decorative Background */}
            <div className="absolute top-0 right-0 p-8 opacity-5 pointer-events-none">
                <Bot size={120} />
            </div>
        </div>
    );
}
