import { useState, useEffect } from 'react';
import {
    Webhook, Plus, Trash2, Copy, Eye, EyeOff, RefreshCw, Send,
    Check, X, AlertTriangle, Clock, CheckCircle, XCircle, Lock
} from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';
import { useNavigate } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * WebhooksPanel - Webhook subscription management for Fintech users
 * Features: Register webhooks, view logs, test delivery
 */
export default function WebhooksPanel() {
    const [webhooks, setWebhooks] = useState([]);
    const [logs, setLogs] = useState([]);
    const [events, setEvents] = useState({});
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('webhooks');
    const [showCreateModal, setShowCreateModal] = useState(false);
    const [newSecret, setNewSecret] = useState(null);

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
            const [webhooksRes, logsRes, eventsRes] = await Promise.all([
                fetch(`${API_URL}/webhooks`, { headers }),
                fetch(`${API_URL}/webhooks/logs?limit=50`, { headers }),
                fetch(`${API_URL}/webhooks/events`, { headers })
            ]);

            if (webhooksRes.ok) setWebhooks(await webhooksRes.json());
            if (logsRes.ok) setLogs(await logsRes.json());
            if (eventsRes.ok) setEvents(await eventsRes.json());
        } catch (e) {
            console.error('Webhooks error:', e);
        } finally {
            setLoading(false);
        }
    };

    const deleteWebhook = async (id) => {
        if (!confirm('Delete this webhook?')) return;
        try {
            const res = await fetch(`${API_URL}/webhooks/${id}`, {
                method: 'DELETE',
                headers
            });
            if (res.ok) {
                toast.success('Webhook deleted');
                fetchData();
            }
        } catch (e) {
            toast.error('Failed to delete webhook');
        }
    };

    const testWebhook = async (id) => {
        try {
            const res = await fetch(`${API_URL}/webhooks/${id}/test`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                const data = await res.json();
                if (data.status === 'sent') {
                    toast.success(`Test sent! Response: ${data.response_code}`);
                } else {
                    toast.error(`Test failed: ${data.status}`);
                }
                fetchData();
            }
        } catch (e) {
            toast.error('Failed to test webhook');
        }
    };

    const regenerateSecret = async (id) => {
        if (!confirm('Regenerate secret? Old secret will stop working.')) return;
        try {
            const res = await fetch(`${API_URL}/webhooks/${id}/regenerate-secret`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                const data = await res.json();
                setNewSecret(data.secret);
                toast.success('Secret regenerated');
            }
        } catch (e) {
            toast.error('Failed to regenerate secret');
        }
    };

    // Locked state for non-Fintech plans
    if (!isFintechPlan) {
        return (
            <div className="bg-gradient-to-br from-slate-50 to-orange-50 rounded-xl border-2 border-dashed border-orange-200 p-8">
                <div className="text-center max-w-md mx-auto">
                    <div className="w-16 h-16 bg-orange-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                        <Lock className="text-orange-600" size={32} />
                    </div>
                    <h3 className="text-xl font-bold text-slate-800 mb-2">
                        Real-Time Webhooks
                    </h3>
                    <p className="text-slate-600 mb-4">
                        Recibe eventos en tiempo real en tus sistemas externos.
                    </p>
                    <p className="text-sm text-slate-500 mb-6">
                        HMAC Signing • Auto Retry • 9 Event Types
                    </p>
                    <button
                        onClick={() => navigate('/upgrade')}
                        className="bg-orange-600 hover:bg-orange-700 text-white px-6 py-3 rounded-xl font-medium transition"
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
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-orange-600"></div>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-gradient-to-br from-orange-500 to-red-600 rounded-xl flex items-center justify-center">
                        <Webhook className="text-white" size={24} />
                    </div>
                    <div>
                        <h2 className="text-xl font-bold text-slate-800">Webhooks</h2>
                        <p className="text-sm text-slate-500">
                            {webhooks.filter(w => w.is_active).length} active subscriptions
                        </p>
                    </div>
                </div>
                <button
                    onClick={() => setShowCreateModal(true)}
                    disabled={webhooks.length >= 5}
                    className="bg-orange-600 hover:bg-orange-700 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 transition disabled:opacity-50"
                >
                    <Plus size={16} /> Add Webhook
                </button>
            </div>

            {/* Tab Navigation */}
            <div className="flex gap-2 border-b">
                {[
                    { key: 'webhooks', label: 'Subscriptions' },
                    { key: 'logs', label: 'Delivery Logs' },
                    { key: 'events', label: 'Events' }
                ].map(tab => (
                    <button
                        key={tab.key}
                        onClick={() => setActiveTab(tab.key)}
                        className={`px-4 py-2 font-medium border-b-2 -mb-[2px] transition ${activeTab === tab.key
                                ? 'border-orange-600 text-orange-600'
                                : 'border-transparent text-slate-500 hover:text-slate-700'
                            }`}
                    >
                        {tab.label}
                    </button>
                ))}
            </div>

            {/* Webhooks Tab */}
            {activeTab === 'webhooks' && (
                <div className="space-y-4">
                    {webhooks.length === 0 ? (
                        <div className="text-center py-12 text-slate-500">
                            <Webhook className="mx-auto mb-2 text-slate-300" size={40} />
                            <p>No webhooks configured</p>
                            <p className="text-sm">Add your first webhook to receive real-time events</p>
                        </div>
                    ) : (
                        webhooks.map(webhook => (
                            <WebhookCard
                                key={webhook.id}
                                webhook={webhook}
                                onDelete={() => deleteWebhook(webhook.id)}
                                onTest={() => testWebhook(webhook.id)}
                                onRegenerate={() => regenerateSecret(webhook.id)}
                            />
                        ))
                    )}
                </div>
            )}

            {/* Logs Tab */}
            {activeTab === 'logs' && (
                <div className="bg-white rounded-xl border overflow-hidden">
                    <div className="p-4 border-b bg-slate-50 flex items-center justify-between">
                        <span className="font-medium text-slate-700">Last 50 Deliveries</span>
                        <button onClick={fetchData} className="text-slate-500 hover:text-slate-700">
                            <RefreshCw size={16} />
                        </button>
                    </div>
                    <div className="divide-y max-h-96 overflow-auto">
                        {logs.length === 0 ? (
                            <div className="p-8 text-center text-slate-500">No logs yet</div>
                        ) : (
                            logs.map(log => (
                                <LogRow key={log.id} log={log} />
                            ))
                        )}
                    </div>
                </div>
            )}

            {/* Events Tab */}
            {activeTab === 'events' && (
                <div className="bg-white rounded-xl border p-6">
                    <h3 className="font-bold text-slate-800 mb-4">Available Events</h3>
                    <div className="grid grid-cols-2 gap-3">
                        {Object.entries(events).map(([key, description]) => (
                            <div key={key} className="p-3 bg-slate-50 rounded-lg">
                                <code className="text-sm font-bold text-orange-600">{key}</code>
                                <p className="text-xs text-slate-500 mt-1">{description}</p>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Create Modal */}
            {showCreateModal && (
                <CreateWebhookModal
                    onClose={() => { setShowCreateModal(false); setNewSecret(null); }}
                    onSuccess={(data) => {
                        setNewSecret(data.secret);
                        fetchData();
                    }}
                    newSecret={newSecret}
                    events={events}
                    headers={headers}
                />
            )}
        </div>
    );
}


// ============================================
// WEBHOOK CARD
// ============================================

function WebhookCard({ webhook, onDelete, onTest, onRegenerate }) {
    return (
        <div className={`bg-white rounded-xl border-2 p-4 ${webhook.is_active ? 'border-slate-200' : 'border-slate-100 opacity-60'
            }`}>
            <div className="flex items-start justify-between">
                <div className="flex items-center gap-4">
                    <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${webhook.is_active ? 'bg-orange-100' : 'bg-slate-100'
                        }`}>
                        <Webhook className={webhook.is_active ? 'text-orange-600' : 'text-slate-400'} size={24} />
                    </div>
                    <div>
                        <p className="font-bold text-slate-800">{webhook.name}</p>
                        <p className="text-sm text-slate-500 font-mono truncate max-w-md">{webhook.url}</p>
                    </div>
                </div>

                <div className="flex items-center gap-2">
                    <button
                        onClick={onTest}
                        className="p-2 text-slate-400 hover:text-orange-600 transition"
                        title="Send test"
                    >
                        <Send size={16} />
                    </button>
                    <button
                        onClick={onRegenerate}
                        className="p-2 text-slate-400 hover:text-blue-600 transition"
                        title="Regenerate secret"
                    >
                        <RefreshCw size={16} />
                    </button>
                    <button
                        onClick={onDelete}
                        className="p-2 text-slate-400 hover:text-red-500 transition"
                        title="Delete"
                    >
                        <Trash2 size={16} />
                    </button>
                </div>
            </div>

            <div className="mt-4 flex items-center gap-4 text-sm">
                <div className="flex items-center gap-1 text-emerald-600">
                    <CheckCircle size={14} />
                    <span>{webhook.total_sent} sent</span>
                </div>
                <div className="flex items-center gap-1 text-red-500">
                    <XCircle size={14} />
                    <span>{webhook.total_failed} failed</span>
                </div>
                <div className="flex gap-2 flex-wrap flex-1 justify-end">
                    {webhook.events?.slice(0, 3).map(event => (
                        <span key={event} className="text-xs bg-orange-100 text-orange-700 px-2 py-0.5 rounded-full">
                            {event}
                        </span>
                    ))}
                    {webhook.events?.length > 3 && (
                        <span className="text-xs text-slate-500">+{webhook.events.length - 3}</span>
                    )}
                </div>
            </div>
        </div>
    );
}


// ============================================
// LOG ROW
// ============================================

function LogRow({ log }) {
    const statusColors = {
        sent: 'bg-emerald-100 text-emerald-700',
        failed: 'bg-red-100 text-red-700',
        retrying: 'bg-amber-100 text-amber-700',
        pending: 'bg-slate-100 text-slate-600'
    };

    return (
        <div className="flex items-center justify-between p-3 hover:bg-slate-50">
            <div className="flex items-center gap-3">
                <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${statusColors[log.status] || statusColors.pending}`}>
                    {log.status}
                </span>
                <code className="text-sm text-slate-600">{log.event_type}</code>
            </div>
            <div className="flex items-center gap-4 text-sm text-slate-500">
                {log.response_code && (
                    <span className={log.response_code < 300 ? 'text-emerald-600' : 'text-red-500'}>
                        {log.response_code}
                    </span>
                )}
                {log.duration_ms && <span>{log.duration_ms}ms</span>}
                <span>{new Date(log.created_at).toLocaleString()}</span>
            </div>
        </div>
    );
}


// ============================================
// CREATE MODAL
// ============================================

function CreateWebhookModal({ onClose, onSuccess, newSecret, events, headers }) {
    const [name, setName] = useState('');
    const [url, setUrl] = useState('');
    const [selectedEvents, setSelectedEvents] = useState(['po_created', 'runway_critical', 'badge_unlocked']);
    const [creating, setCreating] = useState(false);
    const [showSecret, setShowSecret] = useState(false);

    const toggleEvent = (event) => {
        setSelectedEvents(prev =>
            prev.includes(event)
                ? prev.filter(e => e !== event)
                : [...prev, event]
        );
    };

    const handleCreate = async () => {
        if (!name.trim() || !url.trim()) return;
        if (!url.startsWith('https://')) {
            toast.error('URL must use HTTPS');
            return;
        }

        setCreating(true);
        try {
            const res = await fetch(`${API_URL}/webhooks/register`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ name: name.trim(), url: url.trim(), events: selectedEvents })
            });
            if (res.ok) {
                const data = await res.json();
                onSuccess(data);
            } else {
                const err = await res.json();
                toast.error(err.detail || 'Failed to create webhook');
            }
        } catch (e) {
            toast.error('Failed to create webhook');
        } finally {
            setCreating(false);
        }
    };

    const copySecret = () => {
        navigator.clipboard.writeText(newSecret);
        toast.success('Secret copied!');
    };

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl max-w-lg w-full shadow-xl max-h-[90vh] overflow-auto">
                <div className="flex items-center justify-between p-6 border-b">
                    <h3 className="font-bold text-lg text-slate-800">
                        {newSecret ? '🔗 Webhook Created!' : 'Add Webhook'}
                    </h3>
                    <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
                        <X size={20} />
                    </button>
                </div>

                {newSecret ? (
                    <div className="p-6 space-y-4">
                        <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl">
                            <div className="flex items-start gap-3">
                                <AlertTriangle className="text-amber-600 mt-0.5" size={20} />
                                <div>
                                    <p className="font-medium text-amber-800">Save this secret now!</p>
                                    <p className="text-sm text-amber-700">You won't be able to see it again.</p>
                                </div>
                            </div>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Signing Secret</label>
                            <div className="flex gap-2">
                                <div className="flex-1 relative">
                                    <input
                                        type={showSecret ? 'text' : 'password'}
                                        value={newSecret}
                                        readOnly
                                        className="w-full px-4 py-3 border rounded-lg bg-slate-50 font-mono text-sm pr-10"
                                    />
                                    <button
                                        onClick={() => setShowSecret(!showSecret)}
                                        className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400"
                                    >
                                        {showSecret ? <EyeOff size={18} /> : <Eye size={18} />}
                                    </button>
                                </div>
                                <button
                                    onClick={copySecret}
                                    className="px-4 py-3 bg-orange-600 text-white rounded-lg hover:bg-orange-700 transition"
                                >
                                    <Copy size={18} />
                                </button>
                            </div>
                        </div>

                        <div className="p-4 bg-slate-50 rounded-lg">
                            <p className="text-sm text-slate-600">
                                <strong>Verify signatures:</strong> Use HMAC-SHA256 with this secret to verify the <code>X-Prescripto-Signature</code> header.
                            </p>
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
                            <label className="block text-sm font-medium text-slate-700 mb-1">Name</label>
                            <input
                                type="text"
                                value={name}
                                onChange={(e) => setName(e.target.value)}
                                placeholder="ERP Integration, Slack Bot..."
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-orange-500 focus:border-orange-500"
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Endpoint URL</label>
                            <input
                                type="url"
                                value={url}
                                onChange={(e) => setUrl(e.target.value)}
                                placeholder="https://api.yourservice.com/webhooks"
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-orange-500 focus:border-orange-500"
                            />
                            <p className="text-xs text-slate-500 mt-1">Must use HTTPS</p>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-2">Events</label>
                            <div className="grid grid-cols-2 gap-2 max-h-48 overflow-auto">
                                {Object.entries(events).map(([key, desc]) => (
                                    <button
                                        key={key}
                                        onClick={() => toggleEvent(key)}
                                        className={`p-2 rounded-lg text-left text-sm border-2 transition ${selectedEvents.includes(key)
                                                ? 'border-orange-500 bg-orange-50'
                                                : 'border-slate-200 hover:border-slate-300'
                                            }`}
                                    >
                                        <div className="flex items-center gap-2">
                                            {selectedEvents.includes(key) && <Check size={14} className="text-orange-600" />}
                                            <code className="text-xs">{key}</code>
                                        </div>
                                    </button>
                                ))}
                            </div>
                        </div>

                        <button
                            onClick={handleCreate}
                            disabled={creating || !name.trim() || !url.trim() || selectedEvents.length === 0}
                            className="w-full bg-orange-600 hover:bg-orange-700 text-white py-3 rounded-xl font-medium transition disabled:opacity-50"
                        >
                            {creating ? 'Creating...' : 'Create Webhook'}
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}
