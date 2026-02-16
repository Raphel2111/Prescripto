import { useState, useEffect } from 'react';
import {
    FlaskConical, Plus, Play, Pause, TrendingUp, Users,
    BarChart3, Settings, Check, X, Split, Target
} from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * ABTestPanel - Experimentation Engine
 * Create and manage A/B tests to optimize metrics.
 */
export default function ABTestPanel() {
    const [tests, setTests] = useState([]);
    const [results, setResults] = useState(null);
    const [activeTest, setActiveTest] = useState(null);
    const [loading, setLoading] = useState(true);
    const [showCreate, setShowCreate] = useState(false);

    const { plan } = usePlan();
    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    const isAllowed = ['fintech', 'enterprise'].includes(plan?.plan) || plan?.is_trial;

    useEffect(() => {
        if (isAllowed) fetchTests();
        else setLoading(false);
    }, [isAllowed]);

    const fetchTests = async () => {
        try {
            const res = await fetch(`${API_URL}/abtest`, { headers });
            if (res.ok) setTests(await res.json());
        } catch (e) {
            console.error('Fetch error:', e);
        } finally {
            setLoading(false);
        }
    };

    const fetchResults = async (testId) => {
        try {
            const res = await fetch(`${API_URL}/abtest/${testId}/results`, { headers });
            if (res.ok) {
                const data = await res.json();
                setResults(data);
                setActiveTest(testId);
            }
        } catch (e) {
            toast.error('Failed to load results');
        }
    };

    if (!isAllowed) return <LockedView />;
    if (loading) return <div className="p-12 text-center text-slate-500">Loading experiments...</div>;

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h2 className="text-xl font-bold text-slate-800 flex items-center gap-2">
                        <FlaskConical className="text-purple-600" /> A/B Testing Engine
                    </h2>
                    <p className="text-sm text-slate-500">Optimize engagement with data-driven experiments</p>
                </div>
                <button
                    onClick={() => setShowCreate(true)}
                    className="bg-purple-600 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 hover:bg-purple-700 transition"
                >
                    <Plus size={16} /> New Experiment
                </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Test List */}
                <div className="lg:col-span-1 space-y-3">
                    {tests.map(test => (
                        <div
                            key={test.id}
                            onClick={() => fetchResults(test.id)}
                            className={`p-4 rounded-xl border cursor-pointer transition ${activeTest === test.id
                                    ? 'bg-purple-50 border-purple-200 shadow-sm'
                                    : 'bg-white hover:bg-slate-50'
                                }`}
                        >
                            <div className="flex justify-between items-start mb-2">
                                <h3 className="font-bold text-slate-700">{test.name}</h3>
                                <StatusBadge active={true} />
                            </div>
                            <div className="flex items-center gap-4 text-xs text-slate-500">
                                <span className="flex items-center gap-1">
                                    <Split size={12} /> {test.traffic_allocation}% Traffic
                                </span>
                                <span className="flex items-center gap-1">
                                    <Target size={12} /> {test.slug}
                                </span>
                            </div>
                        </div>
                    ))}
                    {tests.length === 0 && (
                        <div className="text-center p-8 text-slate-400 bg-slate-50 rounded-xl border border-dashed">
                            No active experiments
                        </div>
                    )}
                </div>

                {/* Results View */}
                <div className="lg:col-span-2">
                    {results ? (
                        <div className="bg-white rounded-xl border p-6 space-y-6">
                            <div className="flex items-center justify-between">
                                <h3 className="font-bold text-lg text-slate-800">
                                    Results: {results.name}
                                </h3>
                                {results.winner && (
                                    <span className={`px-3 py-1 rounded-full text-sm font-bold ${results.winner === 'Inconclusive'
                                            ? 'bg-slate-100 text-slate-600'
                                            : 'bg-green-100 text-green-700'
                                        }`}>
                                        Winner: {results.winner === 'Inconclusive' ? 'None yet' : `Variant ${results.winner}`}
                                    </span>
                                )}
                            </div>

                            <div className="grid grid-cols-2 gap-4">
                                <VariantCard
                                    label="Variant A (Control)"
                                    data={results.metrics.A}
                                    participants={results.participants.A}
                                    total={results.participants.total}
                                    isWinner={results.winner === 'A'}
                                />
                                <VariantCard
                                    label="Variant B (Test)"
                                    data={results.metrics.B}
                                    participants={results.participants.B}
                                    total={results.participants.total}
                                    isWinner={results.winner === 'B'}
                                />
                            </div>

                            <div className="p-4 bg-slate-50 rounded-lg border">
                                <h4 className="font-medium text-slate-700 mb-2">Statistical Significance</h4>
                                <p className="text-sm text-slate-600">
                                    Sample size: {results.participants.total} users.
                                    {results.participants.total < 100
                                        ? ' More data needed for reliable conclusion.'
                                        : ' Sufficient data collected.'}
                                </p>
                            </div>
                        </div>
                    ) : (
                        <div className="h-full flex items-center justify-center p-12 bg-slate-50 rounded-xl border border-dashed text-slate-400">
                            Select an experiment to view results
                        </div>
                    )}
                </div>
            </div>

            {showCreate && (
                <CreateTestModal
                    onClose={() => setShowCreate(false)}
                    onSuccess={() => { setShowCreate(false); fetchTests(); }}
                    headers={headers}
                />
            )}
        </div>
    );
}

// ============================================
// SUBCOMPONENTS
// ============================================

function CreateTestModal({ onClose, onSuccess, headers }) {
    const [form, setForm] = useState({
        name: '', slug: '', traffic_allocation: 50, target_metric: 'conversion_rate',
        variant_a_config: '{}', variant_b_config: '{}'
    });

    const handleSubmit = async () => {
        try {
            const body = {
                ...form,
                variant_a_config: JSON.parse(form.variant_a_config),
                variant_b_config: JSON.parse(form.variant_b_config)
            };

            const res = await fetch(`${API_URL}/abtest`, {
                method: 'POST',
                headers,
                body: JSON.stringify(body)
            });

            if (res.ok) {
                toast.success('Experiment created');
                onSuccess();
            } else {
                toast.error('Failed to create experiment');
            }
        } catch (e) {
            toast.error('Invalid JSON configuration');
        }
    };

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-xl w-full max-w-lg p-6 space-y-4">
                <div className="flex justify-between items-center">
                    <h3 className="font-bold text-lg">New Experiment</h3>
                    <button onClick={onClose}><X size={20} className="text-slate-400" /></button>
                </div>

                <div className="grid grid-cols-2 gap-4">
                    <input
                        className="border rounded-lg px-3 py-2 w-full text-sm"
                        placeholder="Name (e.g. New CTA Color)"
                        value={form.name} onChange={e => setForm({ ...form, name: e.target.value })}
                    />
                    <input
                        className="border rounded-lg px-3 py-2 w-full text-sm"
                        placeholder="Slug (e.g. cta-color-test)"
                        value={form.slug} onChange={e => setForm({ ...form, slug: e.target.value })}
                    />
                </div>

                <div className="space-y-2">
                    <label className="text-sm font-medium">Variant A Config (JSON)</label>
                    <textarea
                        className="border rounded-lg px-3 py-2 w-full font-mono text-xs h-20"
                        value={form.variant_a_config} onChange={e => setForm({ ...form, variant_a_config: e.target.value })}
                    />
                </div>

                <div className="space-y-2">
                    <label className="text-sm font-medium">Variant B Config (JSON)</label>
                    <textarea
                        className="border rounded-lg px-3 py-2 w-full font-mono text-xs h-20"
                        value={form.variant_b_config} onChange={e => setForm({ ...form, variant_b_config: e.target.value })}
                    />
                </div>

                <button
                    onClick={handleSubmit}
                    className="w-full bg-purple-600 text-white py-2 rounded-lg font-medium hover:bg-purple-700"
                >
                    Launch Experiment
                </button>
            </div>
        </div>
    );
}

function VariantCard({ label, data, participants, total, isWinner }) {
    const rate = participants > 0
        ? Math.round((data.converted?.count || 0) / participants * 100)
        : 0;

    return (
        <div className={`p-4 rounded-xl border-2 ${isWinner ? 'border-green-500 bg-green-50' : 'border-slate-100 bg-white'}`}>
            <h4 className="font-bold text-slate-700 mb-2">{label}</h4>
            <div className="flex items-end gap-2 mb-2">
                <span className="text-3xl font-bold text-slate-900">{rate}%</span>
                <span className="text-sm text-slate-500 mb-1">conversion</span>
            </div>

            <div className="text-xs text-slate-500 space-y-1">
                <div className="flex justify-between">
                    <span>Participants</span>
                    <span className="font-mono">{participants}</span>
                </div>
                <div className="flex justify-between">
                    <span>Conversions</span>
                    <span className="font-mono">{data.converted?.count || 0}</span>
                </div>
            </div>

            <div className="mt-3 h-1.5 bg-slate-200 rounded-full overflow-hidden">
                <div
                    className={`h-full ${isWinner ? 'bg-green-500' : 'bg-slate-400'}`}
                    style={{ width: `${(participants / total) * 100}%` }}
                />
            </div>
        </div>
    );
}

function StatusBadge({ active }) {
    return (
        <span className={`px-2 py-0.5 rounded text-xs font-medium ${active ? 'bg-green-100 text-green-700' : 'bg-slate-100 text-slate-600'
            }`}>
            {active ? 'Running' : 'Paused'}
        </span>
    );
}

function LockedView() {
    return (
        <div className="bg-gradient-to-br from-slate-50 to-purple-50 rounded-xl border-2 border-dashed border-purple-200 p-8 text-center">
            <FlaskConical className="mx-auto text-purple-400 mb-4" size={48} />
            <h3 className="text-xl font-bold text-slate-800">A/B Testing Engine</h3>
            <p className="text-slate-600 mb-4">Unlock experimentation features with the Enterprise plan.</p>
        </div>
    );
}
