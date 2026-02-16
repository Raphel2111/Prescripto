import { useState, useEffect } from 'react';
import {
    Mail, Plus, Play, Pause, Trash2, Edit, Eye, Users,
    TrendingUp, BarChart3, Clock, Check, X, Lock, Send
} from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';
import { useNavigate } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * DripCampaignsPanel - Email drip campaign management
 * Features: Sequences, recipients, metrics, triggers
 */
export default function DripCampaignsPanel() {
    const [sequences, setSequences] = useState([]);
    const [metrics, setMetrics] = useState(null);
    const [triggers, setTriggers] = useState({});
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('sequences');
    const [showCreateModal, setShowCreateModal] = useState(false);

    const { plan } = usePlan();
    const navigate = useNavigate();
    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    const isPro = ['pro', 'fintech', 'enterprise'].includes(plan?.plan) || plan?.is_trial;

    useEffect(() => {
        if (isPro) {
            fetchData();
        } else {
            setLoading(false);
        }
    }, [isPro]);

    const fetchData = async () => {
        try {
            const [seqRes, metricsRes, triggersRes] = await Promise.all([
                fetch(`${API_URL}/drip/sequences`, { headers }),
                fetch(`${API_URL}/drip/metrics`, { headers }),
                fetch(`${API_URL}/drip/triggers`, { headers })
            ]);

            if (seqRes.ok) setSequences(await seqRes.json());
            if (metricsRes.ok) setMetrics(await metricsRes.json());
            if (triggersRes.ok) setTriggers(await triggersRes.json());
        } catch (e) {
            console.error('Drip error:', e);
        } finally {
            setLoading(false);
        }
    };

    const toggleSequence = async (id, isActive) => {
        try {
            const res = await fetch(`${API_URL}/drip/sequences/${id}`, {
                method: 'PUT',
                headers,
                body: JSON.stringify({ is_active: !isActive })
            });
            if (res.ok) {
                toast.success(isActive ? 'Sequence paused' : 'Sequence activated');
                fetchData();
            }
        } catch (e) {
            toast.error('Failed to update');
        }
    };

    const deleteSequence = async (id) => {
        if (!confirm('Delete this sequence?')) return;
        try {
            const res = await fetch(`${API_URL}/drip/sequences/${id}`, {
                method: 'DELETE',
                headers
            });
            if (res.ok) {
                toast.success('Sequence deleted');
                fetchData();
            }
        } catch (e) {
            toast.error('Failed to delete');
        }
    };

    // Locked state
    if (!isPro) {
        return (
            <div className="bg-gradient-to-br from-slate-50 to-emerald-50 rounded-xl border-2 border-dashed border-emerald-200 p-8">
                <div className="text-center max-w-md mx-auto">
                    <div className="w-16 h-16 bg-emerald-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                        <Lock className="text-emerald-600" size={32} />
                    </div>
                    <h3 className="text-xl font-bold text-slate-800 mb-2">
                        Email Drip Campaigns
                    </h3>
                    <p className="text-slate-600 mb-4">
                        Automatiza emails de onboarding, engagement y retención.
                    </p>
                    <p className="text-sm text-slate-500 mb-6">
                        Triggers Automáticos • Tracking • Métricas
                    </p>
                    <button
                        onClick={() => navigate('/upgrade')}
                        className="bg-emerald-600 hover:bg-emerald-700 text-white px-6 py-3 rounded-xl font-medium transition"
                    >
                        Upgrade to Pro
                    </button>
                </div>
            </div>
        );
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center py-12">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-600"></div>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-gradient-to-br from-emerald-500 to-teal-600 rounded-xl flex items-center justify-center">
                        <Mail className="text-white" size={24} />
                    </div>
                    <div>
                        <h2 className="text-xl font-bold text-slate-800">Drip Campaigns</h2>
                        <p className="text-sm text-slate-500">
                            {sequences.filter(s => s.is_active).length} active sequences
                        </p>
                    </div>
                </div>
                <button
                    onClick={() => setShowCreateModal(true)}
                    className="bg-emerald-600 hover:bg-emerald-700 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 transition"
                >
                    <Plus size={16} /> New Sequence
                </button>
            </div>

            {/* Metrics Cards */}
            {metrics && (
                <div className="grid grid-cols-4 gap-4">
                    <MetricCard
                        label="Emails Sent"
                        value={metrics.total.sent}
                        icon={Send}
                        color="slate"
                    />
                    <MetricCard
                        label="Open Rate"
                        value={`${metrics.total.open_rate}%`}
                        icon={Eye}
                        color="emerald"
                    />
                    <MetricCard
                        label="Click Rate"
                        value={`${metrics.total.click_rate}%`}
                        icon={TrendingUp}
                        color="blue"
                    />
                    <MetricCard
                        label="Active Sequences"
                        value={metrics.active_sequences}
                        icon={Play}
                        color="purple"
                    />
                </div>
            )}

            {/* Tab Navigation */}
            <div className="flex gap-2 border-b">
                {[
                    { key: 'sequences', label: 'Sequences', icon: Mail },
                    { key: 'recipients', label: 'Recipients', icon: Users },
                    { key: 'triggers', label: 'Triggers', icon: Clock }
                ].map(tab => (
                    <button
                        key={tab.key}
                        onClick={() => setActiveTab(tab.key)}
                        className={`flex items-center gap-2 px-4 py-2 font-medium border-b-2 -mb-[2px] transition ${activeTab === tab.key
                                ? 'border-emerald-600 text-emerald-600'
                                : 'border-transparent text-slate-500 hover:text-slate-700'
                            }`}
                    >
                        <tab.icon size={16} /> {tab.label}
                    </button>
                ))}
            </div>

            {/* Sequences Tab */}
            {activeTab === 'sequences' && (
                <div className="space-y-4">
                    {sequences.length === 0 ? (
                        <div className="text-center py-12 text-slate-500">
                            <Mail className="mx-auto mb-2 text-slate-300" size={40} />
                            <p>No sequences yet</p>
                            <p className="text-sm">Create your first drip sequence</p>
                        </div>
                    ) : (
                        sequences.map(seq => (
                            <SequenceCard
                                key={seq.id}
                                sequence={seq}
                                onToggle={() => toggleSequence(seq.id, seq.is_active)}
                                onDelete={() => deleteSequence(seq.id)}
                            />
                        ))
                    )}
                </div>
            )}

            {/* Recipients Tab */}
            {activeTab === 'recipients' && (
                <RecipientsTab headers={headers} />
            )}

            {/* Triggers Tab */}
            {activeTab === 'triggers' && (
                <div className="bg-white rounded-xl border p-6">
                    <h3 className="font-bold text-slate-800 mb-4">Available Triggers</h3>
                    <div className="grid grid-cols-2 gap-3">
                        {Object.entries(triggers).map(([key, desc]) => (
                            <div key={key} className="p-3 bg-slate-50 rounded-lg">
                                <code className="text-sm font-bold text-emerald-600">{key}</code>
                                <p className="text-xs text-slate-500 mt-1">{desc}</p>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Create Modal */}
            {showCreateModal && (
                <CreateSequenceModal
                    triggers={triggers}
                    onClose={() => setShowCreateModal(false)}
                    onSuccess={() => { setShowCreateModal(false); fetchData(); }}
                    headers={headers}
                />
            )}
        </div>
    );
}


// ============================================
// METRIC CARD
// ============================================

function MetricCard({ label, value, icon: Icon, color }) {
    const colors = {
        slate: 'bg-slate-100 text-slate-600',
        emerald: 'bg-emerald-100 text-emerald-600',
        blue: 'bg-blue-100 text-blue-600',
        purple: 'bg-purple-100 text-purple-600'
    };

    return (
        <div className="bg-white rounded-xl border p-4">
            <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${colors[color]}`}>
                    <Icon size={20} />
                </div>
                <div>
                    <p className="text-2xl font-bold text-slate-800">{value}</p>
                    <p className="text-xs text-slate-500">{label}</p>
                </div>
            </div>
        </div>
    );
}


// ============================================
// SEQUENCE CARD
// ============================================

function SequenceCard({ sequence, onToggle, onDelete }) {
    return (
        <div className={`bg-white rounded-xl border-2 p-4 ${sequence.is_active ? 'border-slate-200' : 'border-slate-100 opacity-60'
            }`}>
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                    <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${sequence.is_active ? 'bg-emerald-100' : 'bg-slate-100'
                        }`}>
                        <Mail className={sequence.is_active ? 'text-emerald-600' : 'text-slate-400'} size={24} />
                    </div>
                    <div>
                        <p className="font-bold text-slate-800">{sequence.name}</p>
                        <div className="flex items-center gap-2 text-sm text-slate-500">
                            <span className="bg-slate-100 px-2 py-0.5 rounded text-xs">
                                {sequence.trigger_event}
                            </span>
                            <span>{sequence.steps_count} steps</span>
                        </div>
                    </div>
                </div>

                <div className="flex items-center gap-2">
                    <button
                        onClick={onToggle}
                        className={`p-2 rounded-lg transition ${sequence.is_active
                                ? 'bg-emerald-100 text-emerald-600 hover:bg-emerald-200'
                                : 'bg-slate-100 text-slate-500 hover:bg-slate-200'
                            }`}
                        title={sequence.is_active ? 'Pause' : 'Activate'}
                    >
                        {sequence.is_active ? <Pause size={16} /> : <Play size={16} />}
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

            <div className="mt-4 flex items-center gap-6 text-sm">
                <div className="flex items-center gap-1">
                    <Send size={14} className="text-slate-400" />
                    <span>{sequence.stats.sent} sent</span>
                </div>
                <div className="flex items-center gap-1">
                    <Eye size={14} className="text-emerald-500" />
                    <span>{sequence.stats.open_rate}% opens</span>
                </div>
                <div className="flex items-center gap-1">
                    <TrendingUp size={14} className="text-blue-500" />
                    <span>{sequence.stats.click_rate}% clicks</span>
                </div>
                {sequence.plan_scope && (
                    <span className="ml-auto text-xs bg-purple-100 text-purple-700 px-2 py-0.5 rounded-full">
                        {sequence.plan_scope}
                    </span>
                )}
            </div>
        </div>
    );
}


// ============================================
// RECIPIENTS TAB
// ============================================

function RecipientsTab({ headers }) {
    const [recipients, setRecipients] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetch(`${API_URL}/drip/recipients?limit=50`, { headers })
            .then(res => res.json())
            .then(data => setRecipients(data))
            .catch(console.error)
            .finally(() => setLoading(false));
    }, []);

    if (loading) return <div className="text-center py-8">Loading...</div>;

    return (
        <div className="bg-white rounded-xl border overflow-hidden">
            <div className="divide-y">
                {recipients.length === 0 ? (
                    <div className="p-8 text-center text-slate-500">No recipients yet</div>
                ) : (
                    recipients.map(r => (
                        <div key={r.id} className="flex items-center justify-between p-4 hover:bg-slate-50">
                            <div className="flex items-center gap-3">
                                <div className="w-8 h-8 bg-slate-100 rounded-full flex items-center justify-center">
                                    <span className="text-slate-600 text-sm">
                                        {r.user_email?.[0]?.toUpperCase() || '?'}
                                    </span>
                                </div>
                                <div>
                                    <p className="font-medium text-slate-800">{r.user_email}</p>
                                    <p className="text-xs text-slate-500">{r.sequence_name}</p>
                                </div>
                            </div>
                            <div className="flex items-center gap-4">
                                <div className="w-32">
                                    <div className="flex justify-between text-xs text-slate-500 mb-1">
                                        <span>Step {r.current_step}/{r.total_steps}</span>
                                        <span>{r.progress}%</span>
                                    </div>
                                    <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
                                        <div
                                            className="h-full bg-emerald-500 rounded-full"
                                            style={{ width: `${r.progress}%` }}
                                        />
                                    </div>
                                </div>
                                <span className={`text-xs px-2 py-0.5 rounded-full ${r.status === 'completed' ? 'bg-emerald-100 text-emerald-700' :
                                        r.status === 'active' ? 'bg-blue-100 text-blue-700' :
                                            r.status === 'unsubscribed' ? 'bg-red-100 text-red-700' :
                                                'bg-slate-100 text-slate-600'
                                    }`}>
                                    {r.status}
                                </span>
                            </div>
                        </div>
                    ))
                )}
            </div>
        </div>
    );
}


// ============================================
// CREATE SEQUENCE MODAL
// ============================================

function CreateSequenceModal({ triggers, onClose, onSuccess, headers }) {
    const [name, setName] = useState('');
    const [triggerEvent, setTriggerEvent] = useState('signup');
    const [steps, setSteps] = useState([
        { day: 0, subject: '', template: '' }
    ]);
    const [creating, setCreating] = useState(false);

    const addStep = () => {
        const lastDay = steps[steps.length - 1]?.day || 0;
        setSteps([...steps, { day: lastDay + 3, subject: '', template: '' }]);
    };

    const updateStep = (index, field, value) => {
        const newSteps = [...steps];
        newSteps[index][field] = value;
        setSteps(newSteps);
    };

    const removeStep = (index) => {
        if (steps.length > 1) {
            setSteps(steps.filter((_, i) => i !== index));
        }
    };

    const handleCreate = async () => {
        if (!name.trim() || steps.some(s => !s.subject || !s.template)) {
            toast.error('Fill all required fields');
            return;
        }

        setCreating(true);
        try {
            const res = await fetch(`${API_URL}/drip/sequences`, {
                method: 'POST',
                headers,
                body: JSON.stringify({
                    name: name.trim(),
                    trigger_event: triggerEvent,
                    steps
                })
            });
            if (res.ok) {
                toast.success('Sequence created');
                onSuccess();
            } else {
                const err = await res.json();
                toast.error(err.detail || 'Failed to create');
            }
        } catch (e) {
            toast.error('Failed to create');
        } finally {
            setCreating(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl max-w-2xl w-full shadow-xl max-h-[90vh] overflow-auto">
                <div className="flex items-center justify-between p-6 border-b sticky top-0 bg-white">
                    <h3 className="font-bold text-lg text-slate-800">Create Drip Sequence</h3>
                    <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
                        <X size={20} />
                    </button>
                </div>

                <div className="p-6 space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Name</label>
                            <input
                                type="text"
                                value={name}
                                onChange={(e) => setName(e.target.value)}
                                placeholder="Welcome Onboarding"
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-emerald-500"
                            />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Trigger</label>
                            <select
                                value={triggerEvent}
                                onChange={(e) => setTriggerEvent(e.target.value)}
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-emerald-500"
                            >
                                {Object.entries(triggers).map(([key, desc]) => (
                                    <option key={key} value={key}>{key} - {desc}</option>
                                ))}
                            </select>
                        </div>
                    </div>

                    <div>
                        <div className="flex items-center justify-between mb-2">
                            <label className="text-sm font-medium text-slate-700">Steps</label>
                            <button
                                onClick={addStep}
                                className="text-sm text-emerald-600 hover:text-emerald-700"
                            >
                                + Add Step
                            </button>
                        </div>

                        <div className="space-y-3">
                            {steps.map((step, i) => (
                                <div key={i} className="p-4 border rounded-lg bg-slate-50">
                                    <div className="flex items-center justify-between mb-3">
                                        <span className="text-sm font-medium text-slate-600">
                                            Step {i + 1} - Day {step.day}
                                        </span>
                                        {steps.length > 1 && (
                                            <button
                                                onClick={() => removeStep(i)}
                                                className="text-red-500 text-sm"
                                            >
                                                Remove
                                            </button>
                                        )}
                                    </div>
                                    <div className="grid gap-3">
                                        <div className="flex gap-3">
                                            <input
                                                type="number"
                                                value={step.day}
                                                onChange={(e) => updateStep(i, 'day', parseInt(e.target.value))}
                                                className="w-20 px-3 py-2 border rounded-lg text-sm"
                                                placeholder="Day"
                                                min="0"
                                            />
                                            <input
                                                type="text"
                                                value={step.subject}
                                                onChange={(e) => updateStep(i, 'subject', e.target.value)}
                                                className="flex-1 px-3 py-2 border rounded-lg text-sm"
                                                placeholder="Email Subject"
                                            />
                                        </div>
                                        <textarea
                                            value={step.template}
                                            onChange={(e) => updateStep(i, 'template', e.target.value)}
                                            className="w-full px-3 py-2 border rounded-lg text-sm"
                                            placeholder="<h1>Hello {{name}},</h1><p>Your email content...</p>"
                                            rows={3}
                                        />
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    <button
                        onClick={handleCreate}
                        disabled={creating}
                        className="w-full bg-emerald-600 hover:bg-emerald-700 text-white py-3 rounded-xl font-medium disabled:opacity-50"
                    >
                        {creating ? 'Creating...' : 'Create Sequence'}
                    </button>
                </div>
            </div>
        </div>
    );
}
