import { useState, useEffect } from 'react';
import { Activity, TrendingUp, TrendingDown, Minus, Calendar, Award, AlertTriangle, BarChart3 } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * HealthChart - Financial Health Timeline and Metrics
 * The "cardiac monitor" of business health
 */
export default function HealthChart() {
    const [history, setHistory] = useState([]);
    const [summary, setSummary] = useState(null);
    const [loading, setLoading] = useState(true);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}` };

    useEffect(() => {
        const fetchHealth = async () => {
            try {
                const [histRes, summRes] = await Promise.all([
                    fetch(`${API_URL}/health/history?days=90`, { headers }),
                    fetch(`${API_URL}/health/summary?days=90`, { headers })
                ]);

                if (histRes.ok) {
                    const data = await histRes.json();
                    setHistory(data.history || []);
                }
                if (summRes.ok) {
                    setSummary(await summRes.json());
                }
            } catch (e) {
                console.error('HealthChart error:', e);
            } finally {
                setLoading(false);
            }
        };
        fetchHealth();
    }, []);

    if (loading) {
        return (
            <div className="space-y-4">
                <div className="bg-white rounded-xl border p-6 animate-pulse">
                    <div className="h-48 bg-slate-100 rounded"></div>
                </div>
            </div>
        );
    }

    if (!summary?.has_data) {
        return (
            <div className="bg-slate-50 rounded-xl border p-8 text-center">
                <Activity size={48} className="mx-auto mb-4 text-slate-300" />
                <h3 className="font-bold text-slate-600 mb-2">No Health Data Yet</h3>
                <p className="text-slate-500 text-sm">
                    Health snapshots are recorded daily at midnight.<br />
                    Check back tomorrow to see your first data point.
                </p>
            </div>
        );
    }

    // Get trend icon and color
    const getTrendDisplay = (trend) => {
        if (!trend) return { icon: <Minus size={16} />, color: 'text-slate-500', bg: 'bg-slate-100' };
        if (trend.direction === 'improving')
            return { icon: <TrendingUp size={16} />, color: 'text-green-600', bg: 'bg-green-100' };
        if (trend.direction === 'declining')
            return { icon: <TrendingDown size={16} />, color: 'text-red-600', bg: 'bg-red-100' };
        return { icon: <Minus size={16} />, color: 'text-slate-500', bg: 'bg-slate-100' };
    };

    const trend7d = getTrendDisplay(summary.trend_7d);
    const trend14d = getTrendDisplay(summary.trend_14d);

    // Score color zones
    const getScoreColor = (score) => {
        if (score <= 20) return '#ef4444';  // red
        if (score <= 40) return '#f97316';  // orange
        if (score <= 60) return '#eab308';  // yellow
        if (score <= 80) return '#22c55e';  // green
        return '#3b82f6';  // blue
    };

    return (
        <div className="space-y-6">
            {/* Timeline Chart */}
            <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
                <div className="p-4 border-b bg-gradient-to-r from-purple-50 to-indigo-50">
                    <h3 className="font-bold text-slate-800 flex items-center gap-2">
                        <Activity className="text-purple-600" size={20} />
                        Health Score Timeline (90 Days)
                    </h3>
                </div>

                <div className="p-4">
                    {/* Simple SVG Chart */}
                    <div className="relative h-48">
                        {/* Color zone backgrounds */}
                        <div className="absolute inset-0 flex flex-col">
                            <div className="flex-1 bg-blue-50 border-b border-blue-100" title="Excellent (81-100)"></div>
                            <div className="flex-1 bg-green-50 border-b border-green-100" title="Healthy (61-80)"></div>
                            <div className="flex-1 bg-yellow-50 border-b border-yellow-100" title="Medium (41-60)"></div>
                            <div className="flex-1 bg-orange-50 border-b border-orange-100" title="High Risk (21-40)"></div>
                            <div className="flex-1 bg-red-50" title="Critical (0-20)"></div>
                        </div>

                        {/* Data points */}
                        <svg className="absolute inset-0 w-full h-full" preserveAspectRatio="none">
                            {history.length > 1 && (
                                <polyline
                                    fill="none"
                                    stroke="#6366f1"
                                    strokeWidth="2"
                                    points={history.map((h, i) => {
                                        const x = (i / (history.length - 1)) * 100;
                                        const y = 100 - h.score;
                                        return `${x}%,${y}%`;
                                    }).join(' ')}
                                />
                            )}
                            {history.map((h, i) => (
                                <circle
                                    key={i}
                                    cx={`${(i / Math.max(1, history.length - 1)) * 100}%`}
                                    cy={`${100 - h.score}%`}
                                    r="4"
                                    fill={getScoreColor(h.score)}
                                    className="cursor-pointer hover:r-6 transition-all"
                                >
                                    <title>{h.date}: {h.score}/100</title>
                                </circle>
                            ))}
                        </svg>

                        {/* Y-axis labels */}
                        <div className="absolute right-0 inset-y-0 flex flex-col justify-between text-xs text-slate-400 pr-1">
                            <span>100</span>
                            <span>80</span>
                            <span>60</span>
                            <span>40</span>
                            <span>20</span>
                            <span>0</span>
                        </div>
                    </div>

                    {/* Legend */}
                    <div className="flex justify-center gap-4 mt-3 text-xs">
                        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-blue-500"></span> Excellent</span>
                        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-green-500"></span> Healthy</span>
                        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-yellow-500"></span> Medium</span>
                        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-orange-500"></span> High Risk</span>
                        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-red-500"></span> Critical</span>
                    </div>
                </div>
            </div>

            {/* Metrics Cards */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {/* Best Score */}
                <div className="bg-white rounded-xl border p-4">
                    <div className="flex items-center gap-2 mb-2">
                        <Award size={16} className="text-blue-500" />
                        <span className="text-xs text-slate-500">Best Score Ever</span>
                    </div>
                    <p className="text-2xl font-bold text-blue-600">{summary.best_ever?.score}</p>
                    <p className="text-xs text-slate-400">{summary.best_ever?.date}</p>
                </div>

                {/* Worst Moment */}
                <div className="bg-white rounded-xl border p-4">
                    <div className="flex items-center gap-2 mb-2">
                        <AlertTriangle size={16} className="text-amber-500" />
                        <span className="text-xs text-slate-500">Worst Moment</span>
                    </div>
                    <p className="text-2xl font-bold text-amber-600">{summary.worst_moment?.score}</p>
                    <p className="text-xs text-slate-400">{summary.worst_moment?.date}</p>
                </div>

                {/* 7-Day Trend */}
                <div className="bg-white rounded-xl border p-4">
                    <div className="flex items-center gap-2 mb-2">
                        <span className={`p-1 rounded ${trend7d.bg}`}>
                            <span className={trend7d.color}>{trend7d.icon}</span>
                        </span>
                        <span className="text-xs text-slate-500">7-Day Trend</span>
                    </div>
                    <p className={`text-lg font-bold capitalize ${trend7d.color}`}>
                        {summary.trend_7d?.direction || 'N/A'}
                    </p>
                    <p className="text-xs text-slate-400">
                        {summary.trend_7d?.slope > 0 ? '+' : ''}{summary.trend_7d?.slope || 0} pts/day
                    </p>
                </div>

                {/* Stability Index */}
                <div className="bg-white rounded-xl border p-4">
                    <div className="flex items-center gap-2 mb-2">
                        <BarChart3 size={16} className="text-indigo-500" />
                        <span className="text-xs text-slate-500">Stability Index</span>
                    </div>
                    <p className="text-2xl font-bold text-indigo-600">{summary.stability_index}</p>
                    <p className="text-xs text-slate-400">
                        {summary.stability_index >= 80 ? 'Very Stable' :
                            summary.stability_index >= 60 ? 'Stable' :
                                summary.stability_index >= 40 ? 'Moderate' : 'Volatile'}
                    </p>
                </div>
            </div>

            {/* Additional Stats */}
            <div className="bg-white rounded-xl border p-4">
                <h4 className="font-medium text-slate-700 mb-3">Period Statistics ({summary.data_points} data points)</h4>
                <div className="grid grid-cols-3 gap-4 text-center">
                    <div>
                        <p className="text-slate-500 text-sm">Min Score</p>
                        <p className="font-bold text-lg">{summary.min_score}</p>
                    </div>
                    <div>
                        <p className="text-slate-500 text-sm">Average</p>
                        <p className="font-bold text-lg">{summary.avg_score}</p>
                    </div>
                    <div>
                        <p className="text-slate-500 text-sm">Max Score</p>
                        <p className="font-bold text-lg">{summary.max_score}</p>
                    </div>
                </div>
                {summary.score_change !== 0 && (
                    <div className="mt-4 pt-3 border-t text-center">
                        <span className={`font-medium ${summary.score_change > 0 ? 'text-green-600' : 'text-red-600'}`}>
                            {summary.score_change > 0 ? '↑' : '↓'} {Math.abs(summary.score_change)} points
                        </span>
                        <span className="text-slate-500 text-sm"> since first snapshot</span>
                    </div>
                )}
            </div>
        </div>
    );
}
