import { useState, useEffect } from 'react';
import {
    Users, Key, DollarSign, Bell, Trophy, TrendingUp, TrendingDown,
    AlertTriangle, Activity, BarChart3, PieChart, Calendar, Filter,
    RefreshCw, Lock, ChevronRight
} from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';
import { useNavigate } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * AdminDashboard - Platform analytics for admins
 * Tabs: Users, API Usage, Financial, Alerts, Badges
 */
export default function AdminDashboard() {
    const [activeTab, setActiveTab] = useState('users');
    const [days, setDays] = useState(30);
    const [data, setData] = useState({});
    const [loading, setLoading] = useState(true);
    const [hasAccess, setHasAccess] = useState(true);

    const { plan } = usePlan();
    const navigate = useNavigate();
    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    useEffect(() => {
        fetchAllData();
    }, [days]);

    const fetchAllData = async () => {
        setLoading(true);
        try {
            const endpoints = ['users', 'api-usage', 'financials', 'alerts', 'badges'];
            const results = await Promise.all(
                endpoints.map(async (ep) => {
                    const url = ep === 'badges'
                        ? `${API_URL}/admin/${ep}`
                        : `${API_URL}/admin/${ep}?days=${days}`;
                    const res = await fetch(url, { headers });
                    if (res.status === 403) {
                        setHasAccess(false);
                        return null;
                    }
                    return res.ok ? await res.json() : null;
                })
            );

            setData({
                users: results[0],
                api: results[1],
                financials: results[2],
                alerts: results[3],
                badges: results[4]
            });
        } catch (e) {
            console.error('Admin fetch error:', e);
        } finally {
            setLoading(false);
        }
    };

    const tabs = [
        { key: 'users', label: 'Users & Plans', icon: Users },
        { key: 'api', label: 'API Usage', icon: Key },
        { key: 'financials', label: 'Financial', icon: DollarSign },
        { key: 'alerts', label: 'Alerts', icon: Bell },
        { key: 'badges', label: 'Badges', icon: Trophy }
    ];

    // Access denied state
    if (!hasAccess) {
        return (
            <div className="min-h-screen bg-gradient-to-br from-slate-900 to-slate-800 p-8">
                <div className="max-w-md mx-auto text-center pt-20">
                    <div className="w-20 h-20 bg-red-500/20 rounded-2xl flex items-center justify-center mx-auto mb-6">
                        <Lock className="text-red-400" size={40} />
                    </div>
                    <h1 className="text-2xl font-bold text-white mb-2">Admin Access Required</h1>
                    <p className="text-slate-400 mb-6">
                        This dashboard is only available to platform administrators.
                    </p>
                    <button
                        onClick={() => navigate('/')}
                        className="bg-slate-700 hover:bg-slate-600 text-white px-6 py-3 rounded-xl transition"
                    >
                        Return to Dashboard
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-gradient-to-br from-slate-900 to-slate-800">
            {/* Header */}
            <div className="bg-slate-800/50 border-b border-slate-700 px-8 py-6">
                <div className="max-w-7xl mx-auto flex items-center justify-between">
                    <div>
                        <h1 className="text-2xl font-bold text-white">Admin Analytics</h1>
                        <p className="text-slate-400 text-sm">Platform health and performance metrics</p>
                    </div>
                    <div className="flex items-center gap-4">
                        <select
                            value={days}
                            onChange={(e) => setDays(Number(e.target.value))}
                            className="bg-slate-700 text-white px-4 py-2 rounded-lg border border-slate-600"
                        >
                            <option value={7}>Last 7 days</option>
                            <option value={30}>Last 30 days</option>
                            <option value={90}>Last 90 days</option>
                        </select>
                        <button
                            onClick={fetchAllData}
                            disabled={loading}
                            className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg flex items-center gap-2 transition"
                        >
                            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
                            Refresh
                        </button>
                    </div>
                </div>
            </div>

            <div className="max-w-7xl mx-auto px-8 py-6">
                {/* Tab Navigation */}
                <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
                    {tabs.map(tab => (
                        <button
                            key={tab.key}
                            onClick={() => setActiveTab(tab.key)}
                            className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition whitespace-nowrap ${activeTab === tab.key
                                    ? 'bg-indigo-600 text-white'
                                    : 'bg-slate-800 text-slate-400 hover:text-white'
                                }`}
                        >
                            <tab.icon size={16} /> {tab.label}
                        </button>
                    ))}
                </div>

                {loading ? (
                    <div className="flex items-center justify-center py-20">
                        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-indigo-500"></div>
                    </div>
                ) : (
                    <>
                        {activeTab === 'users' && <UsersTab data={data.users} />}
                        {activeTab === 'api' && <APITab data={data.api} />}
                        {activeTab === 'financials' && <FinancialsTab data={data.financials} />}
                        {activeTab === 'alerts' && <AlertsTab data={data.alerts} />}
                        {activeTab === 'badges' && <BadgesTab data={data.badges} />}
                    </>
                )}
            </div>
        </div>
    );
}


// ============================================
// KPI CARD COMPONENT
// ============================================

function KPICard({ title, value, subtitle, icon: Icon, color = 'indigo', trend = null }) {
    const colors = {
        indigo: 'from-indigo-500 to-purple-600',
        emerald: 'from-emerald-500 to-teal-600',
        amber: 'from-amber-500 to-orange-600',
        red: 'from-red-500 to-rose-600',
        blue: 'from-blue-500 to-cyan-600'
    };

    return (
        <div className={`bg-gradient-to-br ${colors[color]} rounded-xl p-5 text-white`}>
            <div className="flex items-start justify-between">
                <div>
                    <p className="text-white/70 text-sm">{title}</p>
                    <p className="text-3xl font-bold mt-1">{value}</p>
                    {subtitle && <p className="text-white/60 text-xs mt-1">{subtitle}</p>}
                </div>
                <div className="bg-white/20 p-2 rounded-lg">
                    <Icon size={24} />
                </div>
            </div>
            {trend !== null && (
                <div className={`flex items-center gap-1 mt-2 text-sm ${trend >= 0 ? 'text-emerald-200' : 'text-red-200'}`}>
                    {trend >= 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
                    <span>{Math.abs(trend)}% vs last period</span>
                </div>
            )}
        </div>
    );
}


// ============================================
// USERS TAB
// ============================================

function UsersTab({ data }) {
    if (!data) return <div className="text-slate-400">No data available</div>;

    return (
        <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-4 gap-4">
                <KPICard
                    title="Total Users"
                    value={data.total_users}
                    icon={Users}
                    color="indigo"
                />
                <KPICard
                    title="Active Users"
                    value={data.active_users}
                    subtitle={`${data.period_days} day period`}
                    icon={Activity}
                    color="emerald"
                />
                <KPICard
                    title="New Users"
                    value={data.new_users_period}
                    subtitle="this period"
                    icon={TrendingUp}
                    color="blue"
                />
                <KPICard
                    title="Conversion Rate"
                    value={`${data.conversion_rate}%`}
                    subtitle="trial to paid"
                    icon={BarChart3}
                    color="amber"
                />
            </div>

            {/* Plan Distribution */}
            <div className="bg-slate-800 rounded-xl p-6">
                <h3 className="text-white font-bold mb-4">Users by Plan</h3>
                <div className="grid grid-cols-3 gap-4">
                    {['free', 'pro', 'fintech'].map(plan => (
                        <div key={plan} className="bg-slate-700/50 rounded-lg p-4">
                            <div className="flex items-center justify-between mb-2">
                                <span className="text-slate-300 capitalize">{plan}</span>
                                <span className={`px-2 py-0.5 rounded text-xs font-bold ${plan === 'fintech' ? 'bg-purple-500/30 text-purple-300' :
                                        plan === 'pro' ? 'bg-blue-500/30 text-blue-300' :
                                            'bg-slate-500/30 text-slate-300'
                                    }`}>
                                    {data.by_plan?.[plan] || 0}
                                </span>
                            </div>
                            <div className="h-2 bg-slate-600 rounded-full overflow-hidden">
                                <div
                                    className={`h-full ${plan === 'fintech' ? 'bg-purple-500' :
                                            plan === 'pro' ? 'bg-blue-500' : 'bg-slate-400'
                                        }`}
                                    style={{ width: `${((data.by_plan?.[plan] || 0) / data.total_users * 100)}%` }}
                                />
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Trial Users */}
            <div className="bg-slate-800 rounded-xl p-6">
                <div className="flex items-center justify-between">
                    <div>
                        <h3 className="text-white font-bold">Active Trials</h3>
                        <p className="text-slate-400 text-sm">Users currently in trial period</p>
                    </div>
                    <div className="text-3xl font-bold text-amber-400">{data.trial_users}</div>
                </div>
            </div>
        </div>
    );
}


// ============================================
// API TAB
// ============================================

function APITab({ data }) {
    if (!data) return <div className="text-slate-400">No data available</div>;

    return (
        <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-4 gap-4">
                <KPICard
                    title="Active API Keys"
                    value={data.active_keys}
                    icon={Key}
                    color="indigo"
                />
                <KPICard
                    title="Total Requests"
                    value={data.total_requests?.toLocaleString()}
                    icon={Activity}
                    color="emerald"
                />
                <KPICard
                    title="Error Rate"
                    value={`${data.error_rate}%`}
                    subtitle={`${data.errors_period} errors`}
                    icon={AlertTriangle}
                    color={data.error_rate > 5 ? 'red' : 'amber'}
                />
                <KPICard
                    title="Avg Response"
                    value={`${data.avg_response_ms}ms`}
                    icon={BarChart3}
                    color="blue"
                />
            </div>

            {/* Top Endpoints */}
            <div className="grid grid-cols-2 gap-6">
                <div className="bg-slate-800 rounded-xl p-6">
                    <h3 className="text-white font-bold mb-4">Top Endpoints</h3>
                    <div className="space-y-3">
                        {data.top_endpoints?.map((ep, i) => (
                            <div key={i} className="flex items-center justify-between">
                                <code className="text-sm text-slate-300">{ep.endpoint}</code>
                                <span className="text-emerald-400 font-mono">{ep.count}</span>
                            </div>
                        ))}
                    </div>
                </div>

                <div className="bg-slate-800 rounded-xl p-6">
                    <h3 className="text-white font-bold mb-4">Top Clients</h3>
                    <div className="space-y-3">
                        {data.top_clients?.map((client, i) => (
                            <div key={i} className="flex items-center justify-between">
                                <span className="text-slate-300">{client.name}</span>
                                <span className="text-blue-400 font-mono">{client.requests?.toLocaleString()}</span>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
}


// ============================================
// FINANCIALS TAB
// ============================================

function FinancialsTab({ data }) {
    if (!data || data.error) return <div className="text-slate-400">{data?.error || 'No data available'}</div>;

    return (
        <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-4 gap-4">
                <KPICard
                    title="Total Monitored Cash"
                    value={`€${(data.total_monitored_cash / 1000).toFixed(0)}K`}
                    icon={DollarSign}
                    color="emerald"
                />
                <KPICard
                    title="Avg Runway"
                    value={`${data.avg_runway_days} days`}
                    icon={Calendar}
                    color="blue"
                />
                <KPICard
                    title="Avg Health Score"
                    value={data.avg_health_score}
                    icon={Activity}
                    color={data.avg_health_score >= 60 ? 'emerald' : 'amber'}
                />
                <KPICard
                    title="Cash Saved"
                    value={`€${(data.estimated_cash_saved / 1000).toFixed(0)}K`}
                    subtitle="estimated"
                    icon={TrendingUp}
                    color="indigo"
                />
            </div>

            {/* Risk Overview */}
            <div className="bg-slate-800 rounded-xl p-6">
                <h3 className="text-white font-bold mb-4">Risk Distribution</h3>
                <div className="grid grid-cols-2 gap-6">
                    <div className="flex items-center gap-4 p-4 bg-red-500/10 rounded-lg border border-red-500/30">
                        <AlertTriangle className="text-red-400" size={32} />
                        <div>
                            <p className="text-2xl font-bold text-red-400">{data.users_critical}</p>
                            <p className="text-red-300 text-sm">Critical users (&lt;30 days runway)</p>
                        </div>
                    </div>
                    <div className="flex items-center gap-4 p-4 bg-amber-500/10 rounded-lg border border-amber-500/30">
                        <AlertTriangle className="text-amber-400" size={32} />
                        <div>
                            <p className="text-2xl font-bold text-amber-400">{data.users_at_risk}</p>
                            <p className="text-amber-300 text-sm">At-risk users (30-60 days runway)</p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Health Distribution */}
            <div className="bg-slate-800 rounded-xl p-6">
                <h3 className="text-white font-bold mb-4">Health Band Distribution</h3>
                <div className="flex gap-2">
                    {Object.entries(data.health_distribution || {}).map(([band, count]) => (
                        <div key={band} className="flex-1 text-center">
                            <div className={`h-20 rounded-lg flex items-end justify-center ${band === 'excellent' ? 'bg-emerald-500/30' :
                                    band === 'good' ? 'bg-green-500/30' :
                                        band === 'fair' ? 'bg-amber-500/30' :
                                            band === 'poor' ? 'bg-orange-500/30' :
                                                'bg-red-500/30'
                                }`}>
                                <span className="text-white font-bold mb-2">{count}</span>
                            </div>
                            <p className="text-slate-400 text-xs mt-1 capitalize">{band}</p>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}


// ============================================
// ALERTS TAB
// ============================================

function AlertsTab({ data }) {
    if (!data) return <div className="text-slate-400">No data available</div>;

    return (
        <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-4 gap-4">
                <KPICard
                    title="Total Snapshots"
                    value={data.total_snapshots}
                    icon={BarChart3}
                    color="indigo"
                />
                <KPICard
                    title="High Risk Alerts"
                    value={data.high_risk_alerts}
                    icon={AlertTriangle}
                    color="amber"
                />
                <KPICard
                    title="Critical Alerts"
                    value={data.critical_alerts}
                    icon={Bell}
                    color="red"
                />
                <KPICard
                    title="Alert Rate"
                    value={`${data.alert_rate}%`}
                    icon={Activity}
                    color="blue"
                />
            </div>

            {/* Daily Breakdown Chart */}
            <div className="bg-slate-800 rounded-xl p-6">
                <h3 className="text-white font-bold mb-4">Daily Alert Trend</h3>
                <div className="flex items-end gap-1 h-32">
                    {data.daily_breakdown?.map((day, i) => (
                        <div key={i} className="flex-1 flex flex-col items-center gap-1">
                            <div
                                className="w-full bg-red-500/50 rounded-t"
                                style={{ height: `${(day.high_risk / Math.max(1, day.total)) * 100}%` }}
                            />
                            <div
                                className="w-full bg-indigo-500/50 rounded-b"
                                style={{ height: `${((day.total - day.high_risk) / Math.max(1, day.total)) * 50}px` }}
                            />
                        </div>
                    ))}
                </div>
                <div className="flex justify-between mt-2 text-xs text-slate-500">
                    <span>{data.daily_breakdown?.[0]?.date}</span>
                    <span>{data.daily_breakdown?.[data.daily_breakdown.length - 1]?.date}</span>
                </div>
            </div>
        </div>
    );
}


// ============================================
// BADGES TAB
// ============================================

function BadgesTab({ data }) {
    if (!data) return <div className="text-slate-400">No data available</div>;

    return (
        <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-4 gap-4">
                <KPICard
                    title="Badges Unlocked"
                    value={data.total_badges_unlocked}
                    icon={Trophy}
                    color="amber"
                />
                <KPICard
                    title="Users Engaged"
                    value={data.users_with_badges}
                    icon={Users}
                    color="emerald"
                />
                <KPICard
                    title="Total Levels"
                    value={data.total_levels_achieved}
                    icon={TrendingUp}
                    color="indigo"
                />
                <KPICard
                    title="Engagement"
                    value={`${data.engagement_score}%`}
                    icon={Activity}
                    color="blue"
                />
            </div>

            {/* Badge Types */}
            <div className="bg-slate-800 rounded-xl p-6">
                <h3 className="text-white font-bold mb-4">Badges by Type</h3>
                <div className="grid grid-cols-3 gap-4">
                    {Object.entries(data.by_type || {}).map(([type, info]) => (
                        <div key={type} className="bg-slate-700/50 rounded-lg p-4">
                            <div className="flex items-center justify-between mb-2">
                                <span className="text-slate-300 capitalize">{type.replace('_', ' ')}</span>
                                <span className="text-amber-400 font-bold">{info.count}</span>
                            </div>
                            <p className="text-slate-500 text-sm">Avg level: {info.avg_level}</p>
                        </div>
                    ))}
                </div>
            </div>

            {/* Top Achievers */}
            <div className="bg-slate-800 rounded-xl p-6">
                <h3 className="text-white font-bold mb-4">Top Achievers</h3>
                <div className="space-y-3">
                    {data.top_achievers?.map((user, i) => (
                        <div key={i} className="flex items-center justify-between p-3 bg-slate-700/30 rounded-lg">
                            <div className="flex items-center gap-3">
                                <span className={`w-8 h-8 rounded-full flex items-center justify-center font-bold ${i === 0 ? 'bg-amber-500 text-amber-900' :
                                        i === 1 ? 'bg-slate-400 text-slate-900' :
                                            i === 2 ? 'bg-orange-600 text-orange-100' :
                                                'bg-slate-600 text-slate-300'
                                    }`}>
                                    {i + 1}
                                </span>
                                <span className="text-slate-300">User #{user.user_id}</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <Trophy className="text-amber-400" size={16} />
                                <span className="text-amber-400 font-bold">{user.total_levels} levels</span>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
