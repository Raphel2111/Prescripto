import { useState, useEffect } from 'react';
import { DollarSign, Calendar, Shield, AlertTriangle, TrendingUp, TrendingDown, Save, RefreshCw, History, Bell, Activity, Building } from 'lucide-react';
import { toast } from 'sonner';
import DecisionHistory from './DecisionHistory';
import AlertSettings from './AlertSettings';
import RiskScore from './RiskScore';
import HealthChart from './HealthChart';
import SavingsWidget from './SavingsWidget';
import BankingPanel from './BankingPanel';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

export default function Cashflow() {
    const [status, setStatus] = useState(null);
    const [settings, setSettings] = useState({
        bank_balance: 0,
        monthly_fixed_costs: 0,
        average_margin: 35,
        logistics_cost_per_unit: 2.5
    });
    const [projection, setProjection] = useState(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [activeTab, setActiveTab] = useState('overview');

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    useEffect(() => {
        fetchAll();
    }, []);

    const fetchAll = async () => {
        setLoading(true);
        try {
            const [statusRes, settingsRes, projRes] = await Promise.all([
                fetch(`${API_URL}/cashflow/status`, { headers }),
                fetch(`${API_URL}/cashflow/settings`, { headers }),
                fetch(`${API_URL}/cashflow/projection?days=30`, { headers })
            ]);

            if (statusRes.ok) setStatus(await statusRes.json());
            if (settingsRes.ok) {
                const s = await settingsRes.json();
                if (s.is_configured !== false) setSettings(s);
            }
            if (projRes.ok) setProjection(await projRes.json());
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    const saveSettings = async () => {
        setSaving(true);
        try {
            const res = await fetch(`${API_URL}/cashflow/settings`, {
                method: 'POST',
                headers,
                body: JSON.stringify(settings)
            });
            if (res.ok) {
                toast.success('Financial settings saved!');
                fetchAll();
            } else {
                toast.error('Failed to save settings');
            }
        } catch (e) {
            toast.error('Error saving settings');
        } finally {
            setSaving(false);
        }
    };

    const getRiskBadge = (level, color) => {
        const colors = {
            green: 'bg-green-100 text-green-800 border-green-300',
            yellow: 'bg-yellow-100 text-yellow-800 border-yellow-300',
            orange: 'bg-orange-100 text-orange-800 border-orange-300',
            red: 'bg-red-100 text-red-800 border-red-300'
        };
        return (
            <span className={`px-3 py-1 rounded-full text-sm font-bold border ${colors[color] || colors.green}`}>
                {level}
            </span>
        );
    };

    if (loading) {
        return (
            <div className="p-8 animate-pulse">
                <div className="h-8 bg-slate-200 rounded w-1/3 mb-6"></div>
                <div className="grid grid-cols-4 gap-4 mb-6">
                    {[1, 2, 3, 4].map(i => <div key={i} className="h-24 bg-slate-200 rounded"></div>)}
                </div>
            </div>
        );
    }

    return (
        <div className="p-6 max-w-7xl mx-auto">
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <div>
                    <h1 className="text-2xl font-bold text-slate-800">💰 Cashflow Intelligence</h1>
                    <p className="text-slate-500">Financial awareness for every inventory decision</p>
                </div>
                <button onClick={fetchAll} className="flex items-center gap-2 px-4 py-2 bg-slate-100 hover:bg-slate-200 rounded-lg transition">
                    <RefreshCw size={16} /> Refresh
                </button>
            </div>

            {/* Tab Navigation */}
            <div className="flex gap-2 mb-6 border-b">
                {[
                    { key: 'overview', label: 'Overview', icon: DollarSign },
                    { key: 'health', label: 'Health', icon: Activity },
                    { key: 'banking', label: 'Banking', icon: Building },
                    { key: 'history', label: 'Decision History', icon: History },
                    { key: 'alerts', label: 'Alert Settings', icon: Bell }
                ].map(tab => (
                    <button
                        key={tab.key}
                        onClick={() => setActiveTab(tab.key)}
                        className={`flex items-center gap-2 px-4 py-2 font-medium transition border-b-2 -mb-[2px] ${activeTab === tab.key
                            ? 'border-blue-600 text-blue-600'
                            : 'border-transparent text-slate-500 hover:text-slate-700'
                            }`}
                    >
                        <tab.icon size={16} /> {tab.label}
                    </button>
                ))}
            </div>

            {/* Tab Content */}
            {activeTab === 'health' ? (
                <HealthChart />
            ) : activeTab === 'banking' ? (
                <BankingPanel />
            ) : activeTab === 'history' ? (
                <DecisionHistory />
            ) : activeTab === 'alerts' ? (
                <AlertSettings />
            ) : (
                <>

                    {/* Intelligence Cards Grid */}
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
                        <RiskScore />
                        <SavingsWidget />
                    </div>

                    {/* KPI Cards */}
                    {status?.is_configured && (
                        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
                            <div className="bg-white rounded-xl shadow-sm border p-5">
                                <div className="flex items-center gap-3 mb-2">
                                    <div className="p-2 bg-blue-100 rounded-lg"><DollarSign className="text-blue-600" size={20} /></div>
                                    <span className="text-slate-500 text-sm">Bank Balance</span>
                                </div>
                                <p className="text-2xl font-bold text-slate-800">€{status.bank_balance?.toLocaleString()}</p>
                            </div>

                            <div className="bg-white rounded-xl shadow-sm border p-5">
                                <div className="flex items-center gap-3 mb-2">
                                    <div className="p-2 bg-purple-100 rounded-lg"><Calendar className="text-purple-600" size={20} /></div>
                                    <span className="text-slate-500 text-sm">Runway</span>
                                </div>
                                <p className="text-2xl font-bold text-slate-800">{status.runway_days} days</p>
                            </div>

                            <div className="bg-white rounded-xl shadow-sm border p-5">
                                <div className="flex items-center gap-3 mb-2">
                                    <div className="p-2 bg-green-100 rounded-lg"><Shield className="text-green-600" size={20} /></div>
                                    <span className="text-slate-500 text-sm">Max Safe Purchase</span>
                                </div>
                                <p className="text-2xl font-bold text-slate-800">€{status.max_safe_purchase?.toLocaleString()}</p>
                            </div>

                            <div className="bg-white rounded-xl shadow-sm border p-5">
                                <div className="flex items-center gap-3 mb-2">
                                    <div className="p-2 bg-orange-100 rounded-lg"><AlertTriangle className="text-orange-600" size={20} /></div>
                                    <span className="text-slate-500 text-sm">Risk Level</span>
                                </div>
                                <div className="mt-1">{getRiskBadge(status.risk_level, status.risk_color)}</div>
                            </div>
                        </div>
                    )}

                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                        {/* Settings Panel */}
                        <div className="bg-white rounded-xl shadow-sm border p-6">
                            <h2 className="text-lg font-semibold text-slate-800 mb-4">⚙️ Financial Settings</h2>
                            <p className="text-sm text-slate-500 mb-4">Enter your current financial position (manual input - no bank integration)</p>

                            <div className="space-y-4">
                                <div>
                                    <label className="block text-sm font-medium text-slate-700 mb-1">Bank Balance (€)</label>
                                    <input
                                        type="number"
                                        value={settings.bank_balance}
                                        onChange={e => setSettings({ ...settings, bank_balance: parseFloat(e.target.value) || 0 })}
                                        className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                        placeholder="21000"
                                    />
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-slate-700 mb-1">Monthly Fixed Costs (€)</label>
                                    <input
                                        type="number"
                                        value={settings.monthly_fixed_costs}
                                        onChange={e => setSettings({ ...settings, monthly_fixed_costs: parseFloat(e.target.value) || 0 })}
                                        className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                        placeholder="8500"
                                    />
                                    <p className="text-xs text-slate-400 mt-1">Rent, salaries, SaaS subscriptions, etc.</p>
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-slate-700 mb-1">Average Margin (%)</label>
                                    <input
                                        type="number"
                                        value={settings.average_margin}
                                        onChange={e => setSettings({ ...settings, average_margin: parseFloat(e.target.value) || 0 })}
                                        className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                        placeholder="35"
                                    />
                                </div>

                                <div>
                                    <label className="block text-sm font-medium text-slate-700 mb-1">Logistics Cost per Unit (€)</label>
                                    <input
                                        type="number"
                                        step="0.1"
                                        value={settings.logistics_cost_per_unit}
                                        onChange={e => setSettings({ ...settings, logistics_cost_per_unit: parseFloat(e.target.value) || 0 })}
                                        className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                        placeholder="2.50"
                                    />
                                </div>

                                <button
                                    onClick={saveSettings}
                                    disabled={saving}
                                    className="w-full flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-medium py-3 rounded-lg transition disabled:opacity-50"
                                >
                                    <Save size={18} /> {saving ? 'Saving...' : 'Save Settings'}
                                </button>
                            </div>

                            {settings.updated_at && (
                                <p className="text-xs text-slate-400 mt-4 text-center">
                                    Last updated: {new Date(settings.updated_at).toLocaleString()}
                                </p>
                            )}
                        </div>

                        {/* Projection Chart */}
                        <div className="bg-white rounded-xl shadow-sm border p-6">
                            <h2 className="text-lg font-semibold text-slate-800 mb-4">📈 30-Day Projection</h2>

                            {projection?.is_configured ? (
                                <>
                                    <div className="h-64 relative">
                                        <svg viewBox="0 0 400 200" className="w-full h-full">
                                            {/* Safety line */}
                                            <line x1="0" y1="140" x2="400" y2="140" stroke="#f59e0b" strokeWidth="2" strokeDasharray="5,5" />
                                            <text x="5" y="135" fill="#f59e0b" fontSize="10">Safety Buffer</text>

                                            {/* Projection line */}
                                            <polyline
                                                fill="none"
                                                stroke="#3b82f6"
                                                strokeWidth="3"
                                                points={projection.projection.map((p, i) =>
                                                    `${(i / 30) * 380 + 10},${180 - (p.balance / (status?.bank_balance || 1)) * 150}`
                                                ).join(' ')}
                                            />

                                            {/* Fill below line */}
                                            <polygon
                                                fill="rgba(59, 130, 246, 0.1)"
                                                points={`10,180 ${projection.projection.map((p, i) =>
                                                    `${(i / 30) * 380 + 10},${180 - (p.balance / (status?.bank_balance || 1)) * 150}`
                                                ).join(' ')} 390,180`}
                                            />
                                        </svg>
                                    </div>

                                    <div className="flex items-center justify-between mt-4 text-sm">
                                        <span className="text-slate-500">Today</span>
                                        <div className="flex items-center gap-2">
                                            {projection.trend === 'growing' ? (
                                                <><TrendingUp className="text-green-500" size={18} /> <span className="text-green-600 font-medium">Growing</span></>
                                            ) : projection.trend === 'declining' ? (
                                                <><TrendingDown className="text-red-500" size={18} /> <span className="text-red-600 font-medium">Declining</span></>
                                            ) : (
                                                <span className="text-slate-500">Stable</span>
                                            )}
                                        </div>
                                        <span className="text-slate-500">+30 days</span>
                                    </div>

                                    {projection.breakeven_day && (
                                        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
                                            <p className="text-red-700 font-medium">
                                                ⚠️ Critical: Cash depletes in {projection.breakeven_day} days at current rate
                                            </p>
                                        </div>
                                    )}
                                </>
                            ) : (
                                <div className="h-64 flex items-center justify-center bg-slate-50 rounded-lg">
                                    <p className="text-slate-500">Configure settings to see projection</p>
                                </div>
                            )}
                        </div>
                    </div>

                    {/* Additional Stats */}
                    {status?.is_configured && (
                        <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
                            <div className="bg-slate-50 rounded-lg p-4">
                                <p className="text-sm text-slate-500">Daily Revenue (avg)</p>
                                <p className="text-xl font-bold text-slate-800">€{status.daily_revenue?.toLocaleString()}</p>
                            </div>
                            <div className="bg-slate-50 rounded-lg p-4">
                                <p className="text-sm text-slate-500">Daily Costs</p>
                                <p className="text-xl font-bold text-slate-800">€{status.daily_costs?.toLocaleString()}</p>
                            </div>
                            <div className="bg-slate-50 rounded-lg p-4">
                                <p className="text-sm text-slate-500">Capital Trapped in Stock</p>
                                <p className="text-xl font-bold text-slate-800">€{status.capital_trapped?.toLocaleString()}</p>
                            </div>
                        </div>
                    )}
                </>
            )}
        </div>
    );
}
