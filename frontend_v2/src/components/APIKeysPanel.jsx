import { useState, useEffect } from 'react';
import { Key, Plus, Trash2, Copy, Eye, EyeOff, Activity, Lock, AlertTriangle, Check, X } from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';
import { useNavigate } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * APIKeysPanel - API Key management for Fintech Plan
 * Features: Create keys, view usage, revoke, copy key
 */
export default function APIKeysPanel() {
    const [keys, setKeys] = useState([]);
    const [stats, setStats] = useState(null);
    const [loading, setLoading] = useState(true);
    const [showCreateModal, setShowCreateModal] = useState(false);
    const [newKey, setNewKey] = useState(null);

    const { plan } = usePlan();
    const navigate = useNavigate();
    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    const isFintechPlan = plan?.plan === 'fintech' || plan?.is_trial;

    useEffect(() => {
        if (isFintechPlan) {
            fetchData();
        } else {
            setLoading(false);
        }
    }, [isFintechPlan]);

    const fetchData = async () => {
        try {
            const [keysRes, statsRes] = await Promise.all([
                fetch(`${API_URL}/keys`, { headers }),
                fetch(`${API_URL}/keys/stats`, { headers })
            ]);

            if (keysRes.ok) setKeys(await keysRes.json());
            if (statsRes.ok) setStats(await statsRes.json());
        } catch (e) {
            console.error('API Keys error:', e);
        } finally {
            setLoading(false);
        }
    };

    const revokeKey = async (keyId) => {
        if (!confirm('Revoke this API key? This action cannot be undone.')) return;

        try {
            const res = await fetch(`${API_URL}/keys/${keyId}`, {
                method: 'DELETE',
                headers
            });
            if (res.ok) {
                toast.success('API key revoked');
                fetchData();
            }
        } catch (e) {
            toast.error('Failed to revoke key');
        }
    };

    const copyToClipboard = (text) => {
        navigator.clipboard.writeText(text);
        toast.success('Copied to clipboard');
    };

    // Locked state for non-Fintech plans
    if (!isFintechPlan) {
        return (
            <div className="bg-gradient-to-br from-slate-50 to-indigo-50 rounded-xl border-2 border-dashed border-indigo-200 p-8">
                <div className="text-center max-w-md mx-auto">
                    <div className="w-16 h-16 bg-indigo-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                        <Lock className="text-indigo-600" size={32} />
                    </div>
                    <h3 className="text-xl font-bold text-slate-800 mb-2">
                        Public API Access
                    </h3>
                    <p className="text-slate-600 mb-4">
                        Connect your ERP, apps, and external systems to PrescriptoAI.
                        Available in the Fintech Plan.
                    </p>
                    <p className="text-sm text-slate-500 mb-6">
                        OAuth-style keys • Rate limiting • Audit logging • What-If simulation
                    </p>
                    <button
                        onClick={() => navigate('/upgrade')}
                        className="bg-indigo-600 hover:bg-indigo-700 text-white px-6 py-3 rounded-xl font-medium transition"
                    >
                        Upgrade to Fintech Plan
                    </button>
                </div>
            </div>
        );
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center py-12">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Stats Overview */}
            <div className="grid grid-cols-3 gap-4">
                <div className="bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl p-5 text-white">
                    <p className="text-indigo-100 text-sm">Active Keys</p>
                    <p className="text-3xl font-bold">{stats?.active_keys || 0}</p>
                    <p className="text-xs text-indigo-200 mt-1">of 5 max</p>
                </div>
                <div className="bg-gradient-to-br from-emerald-500 to-teal-600 rounded-xl p-5 text-white">
                    <p className="text-emerald-100 text-sm">Total Requests</p>
                    <p className="text-3xl font-bold">{(stats?.total_requests || 0).toLocaleString()}</p>
                    <p className="text-xs text-emerald-200 mt-1">all time</p>
                </div>
                <div className="bg-gradient-to-br from-amber-500 to-orange-600 rounded-xl p-5 text-white">
                    <p className="text-amber-100 text-sm">Rate Limit</p>
                    <p className="text-3xl font-bold">1,000</p>
                    <p className="text-xs text-amber-200 mt-1">requests / hour</p>
                </div>
            </div>

            {/* API Keys List */}
            <div className="bg-white rounded-xl border p-6">
                <div className="flex items-center justify-between mb-4">
                    <h3 className="font-bold text-slate-800">API Keys</h3>
                    <button
                        onClick={() => setShowCreateModal(true)}
                        disabled={keys.length >= 5}
                        className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 transition disabled:opacity-50"
                    >
                        <Plus size={16} /> Create Key
                    </button>
                </div>

                {keys.length === 0 ? (
                    <div className="text-center py-8 text-slate-500">
                        <Key className="mx-auto mb-2 text-slate-300" size={40} />
                        <p>No API keys yet</p>
                        <p className="text-sm">Create your first key to start integrating</p>
                    </div>
                ) : (
                    <div className="space-y-3">
                        {keys.map(key => (
                            <div
                                key={key.id}
                                className="flex items-center justify-between p-4 rounded-xl border-2 border-slate-100 hover:border-slate-200 transition"
                            >
                                <div className="flex items-center gap-4">
                                    <div className="w-12 h-12 bg-gradient-to-br from-indigo-100 to-purple-100 rounded-xl flex items-center justify-center">
                                        <Key className="text-indigo-600" size={24} />
                                    </div>
                                    <div>
                                        <p className="font-bold text-slate-800">{key.name}</p>
                                        <p className="text-sm text-slate-500 font-mono">{key.prefix}...</p>
                                    </div>
                                </div>

                                <div className="flex items-center gap-6">
                                    <div className="text-right">
                                        <p className="text-sm text-slate-600">
                                            <Activity size={12} className="inline mr-1" />
                                            {key.request_count.toLocaleString()} requests
                                        </p>
                                        <p className="text-xs text-slate-400">
                                            {key.last_used_at
                                                ? `Last used ${new Date(key.last_used_at).toLocaleDateString()}`
                                                : 'Never used'}
                                        </p>
                                    </div>

                                    <div className="flex gap-2 flex-wrap">
                                        {key.scopes?.slice(0, 3).map(scope => (
                                            <span key={scope} className="text-xs bg-slate-100 text-slate-600 px-2 py-1 rounded-full">
                                                {scope.replace('read_', '')}
                                            </span>
                                        ))}
                                    </div>

                                    <button
                                        onClick={() => revokeKey(key.id)}
                                        className="p-2 text-slate-400 hover:text-red-500 transition"
                                        title="Revoke key"
                                    >
                                        <Trash2 size={16} />
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* API Endpoints Documentation */}
            <div className="bg-white rounded-xl border p-6">
                <h3 className="font-bold text-slate-800 mb-4">Available Endpoints</h3>
                <div className="space-y-2">
                    {[
                        { method: 'GET', path: '/api/public/inventory', desc: 'List SKUs, stock, lead time' },
                        { method: 'GET', path: '/api/public/cashflow', desc: 'Balance, runway, risk score' },
                        { method: 'GET', path: '/api/public/health', desc: 'Timeline, trends, stability' },
                        { method: 'GET', path: '/api/public/badges', desc: 'Achievement status' },
                        { method: 'POST', path: '/api/public/what-if', desc: 'Simulate PO impact' }
                    ].map(endpoint => (
                        <div key={endpoint.path} className="flex items-center gap-4 p-3 rounded-lg bg-slate-50">
                            <span className={`px-2 py-1 rounded text-xs font-bold ${endpoint.method === 'GET' ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'
                                }`}>
                                {endpoint.method}
                            </span>
                            <code className="font-mono text-sm text-slate-700 flex-1">{endpoint.path}</code>
                            <span className="text-sm text-slate-500">{endpoint.desc}</span>
                        </div>
                    ))}
                </div>

                <div className="mt-4 p-4 bg-indigo-50 rounded-lg">
                    <p className="text-sm text-indigo-700">
                        <strong>Authentication:</strong> Include <code className="bg-indigo-100 px-1 rounded">X-API-Key</code> header with your API key.
                    </p>
                </div>
            </div>

            {/* Recent Activity */}
            {stats?.recent_activity?.length > 0 && (
                <div className="bg-white rounded-xl border p-6">
                    <h3 className="font-bold text-slate-800 mb-4">Recent Activity</h3>
                    <div className="space-y-2">
                        {stats.recent_activity.map((log, i) => (
                            <div key={i} className="flex items-center justify-between p-2 rounded-lg bg-slate-50">
                                <div className="flex items-center gap-3">
                                    <span className={`w-2 h-2 rounded-full ${log.status === 200 ? 'bg-emerald-500' : 'bg-red-500'
                                        }`} />
                                    <code className="text-sm text-slate-600">{log.endpoint}</code>
                                </div>
                                <div className="flex items-center gap-4 text-sm text-slate-500">
                                    <span>{log.time_ms}ms</span>
                                    <span>{new Date(log.date).toLocaleString()}</span>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Create Key Modal */}
            {showCreateModal && (
                <CreateKeyModal
                    onClose={() => { setShowCreateModal(false); setNewKey(null); }}
                    onSuccess={(key) => {
                        setNewKey(key);
                        fetchData();
                    }}
                    newKey={newKey}
                    headers={headers}
                />
            )}
        </div>
    );
}


// ============================================
// CREATE KEY MODAL
// ============================================

function CreateKeyModal({ onClose, onSuccess, newKey, headers }) {
    const [name, setName] = useState('');
    const [scopes, setScopes] = useState(['read_inventory', 'read_cashflow', 'read_health', 'read_badges']);
    const [creating, setCreating] = useState(false);
    const [showKey, setShowKey] = useState(false);

    const availableScopes = [
        { key: 'read_inventory', label: 'Inventory', desc: 'Read products and stock' },
        { key: 'read_cashflow', label: 'Cashflow', desc: 'Read balance and runway' },
        { key: 'read_health', label: 'Health', desc: 'Read financial health data' },
        { key: 'read_badges', label: 'Badges', desc: 'Read achievements' },
        { key: 'simulate_po', label: 'What-If', desc: 'Run simulations' }
    ];

    const toggleScope = (scope) => {
        setScopes(prev =>
            prev.includes(scope)
                ? prev.filter(s => s !== scope)
                : [...prev, scope]
        );
    };

    const handleCreate = async () => {
        if (!name.trim()) return;

        setCreating(true);
        try {
            const res = await fetch(`${API_URL}/keys/create`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ name: name.trim(), scopes })
            });
            if (res.ok) {
                const data = await res.json();
                onSuccess(data);
            } else {
                const err = await res.json();
                toast.error(err.detail || 'Failed to create key');
            }
        } catch (e) {
            toast.error('Failed to create key');
        } finally {
            setCreating(false);
        }
    };

    const copyKey = () => {
        navigator.clipboard.writeText(newKey.key);
        toast.success('API key copied!');
    };

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl max-w-lg w-full shadow-xl">
                <div className="flex items-center justify-between p-6 border-b">
                    <h3 className="font-bold text-lg text-slate-800">
                        {newKey ? '🔑 API Key Created!' : 'Create API Key'}
                    </h3>
                    <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
                        <X size={20} />
                    </button>
                </div>

                {newKey ? (
                    <div className="p-6 space-y-4">
                        <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl">
                            <div className="flex items-start gap-3">
                                <AlertTriangle className="text-amber-600 mt-0.5" size={20} />
                                <div>
                                    <p className="font-medium text-amber-800">Save this key now!</p>
                                    <p className="text-sm text-amber-700">You won't be able to see it again.</p>
                                </div>
                            </div>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Your API Key</label>
                            <div className="flex gap-2">
                                <div className="flex-1 relative">
                                    <input
                                        type={showKey ? 'text' : 'password'}
                                        value={newKey.key}
                                        readOnly
                                        className="w-full px-4 py-3 border rounded-lg bg-slate-50 font-mono text-sm pr-10"
                                    />
                                    <button
                                        onClick={() => setShowKey(!showKey)}
                                        className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400"
                                    >
                                        {showKey ? <EyeOff size={18} /> : <Eye size={18} />}
                                    </button>
                                </div>
                                <button
                                    onClick={copyKey}
                                    className="px-4 py-3 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition"
                                >
                                    <Copy size={18} />
                                </button>
                            </div>
                        </div>

                        <div className="flex gap-2 flex-wrap">
                            {newKey.scopes?.map(scope => (
                                <span key={scope} className="text-xs bg-emerald-100 text-emerald-700 px-2 py-1 rounded-full flex items-center gap-1">
                                    <Check size={12} /> {scope}
                                </span>
                            ))}
                        </div>

                        <button
                            onClick={onClose}
                            className="w-full bg-slate-100 hover:bg-slate-200 text-slate-700 py-3 rounded-xl font-medium transition"
                        >
                            Done
                        </button>
                    </div>
                ) : (
                    <div className="p-6 space-y-4">
                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Key Name</label>
                            <input
                                type="text"
                                value={name}
                                onChange={(e) => setName(e.target.value)}
                                placeholder="ERP Integration, Mobile App, etc."
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-2">Scopes</label>
                            <div className="space-y-2">
                                {availableScopes.map(scope => (
                                    <button
                                        key={scope.key}
                                        onClick={() => toggleScope(scope.key)}
                                        className={`w-full p-3 rounded-lg border-2 text-left transition flex items-center justify-between ${scopes.includes(scope.key)
                                                ? 'border-indigo-500 bg-indigo-50'
                                                : 'border-slate-200 hover:border-slate-300'
                                            }`}
                                    >
                                        <div>
                                            <p className="font-medium text-slate-800">{scope.label}</p>
                                            <p className="text-xs text-slate-500">{scope.desc}</p>
                                        </div>
                                        {scopes.includes(scope.key) && (
                                            <Check className="text-indigo-600" size={20} />
                                        )}
                                    </button>
                                ))}
                            </div>
                        </div>

                        <button
                            onClick={handleCreate}
                            disabled={creating || !name.trim() || scopes.length === 0}
                            className="w-full bg-indigo-600 hover:bg-indigo-700 text-white py-3 rounded-xl font-medium transition disabled:opacity-50"
                        >
                            {creating ? 'Creating...' : 'Create API Key'}
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}
