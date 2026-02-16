import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { Truck, Plus, Save, MapPin, Sparkles, Send, Edit3, X } from 'lucide-react';
import Skeleton from './Skeleton';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function Suppliers() {
    const { t } = useTranslation();
    const [suppliers, setSuppliers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [showAdd, setShowAdd] = useState(false);
    const [newSupplier, setNewSupplier] = useState({ name: '', lead_time_days: 7, country: '', contact_email: '' });

    // Negotiation State
    const [negotiatingId, setNegotiatingId] = useState(null);
    const [draft, setDraft] = useState(null);
    const [draftLoading, setDraftLoading] = useState(false);

    useEffect(() => {
        fetchSuppliers();
    }, []);

    const fetchSuppliers = async () => {
        try {
            const token = localStorage.getItem("prescripto_token");
            const res = await fetch(`${API_URL}/suppliers/`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setSuppliers(data);
            }
        } catch (e) {
            toast.error("Failed to load suppliers");
        } finally {
            setLoading(false);
        }
    };

    const handleCreate = async () => {
        try {
            const token = localStorage.getItem("prescripto_token");
            const res = await fetch(`${API_URL}/suppliers/`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(newSupplier)
            });

            if (!res.ok) throw new Error("Creation failed");

            toast.success("Supplier added");
            setShowAdd(false);
            setNewSupplier({ name: '', lead_time_days: 7, country: '', contact_email: '' });
            fetchSuppliers();
        } catch (e) {
            toast.error(e.message);
        }
    };

    const startNegotiation = async (supplierId) => {
        setNegotiatingId(supplierId);
        setDraftLoading(true);
        setDraft(null);

        try {
            const token = localStorage.getItem("prescripto_token");
            const res = await fetch(`${API_URL}/procurement/negotiate`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ supplier_id: supplierId })
            });

            if (!res.ok) throw new Error("Failed to generate draft");

            const data = await res.json();
            setDraft(data);
        } catch (e) {
            toast.error("AI could not generate a draft.");
            setNegotiatingId(null);
        } finally {
            setDraftLoading(false);
        }
    };

    const sendNegotiation = () => {
        toast.promise(new Promise(resolve => setTimeout(resolve, 1500)), {
            loading: 'Sending Email...',
            success: `Negotiation Sent! Estimated Savings: $${draft.estimated_savings.toLocaleString()}`,
            error: 'Failed to send'
        });
        setNegotiatingId(null);
        setDraft(null);
    };

    if (loading) return <div className="p-8"><Skeleton className="h-64 w-full" /></div>;

    return (
        <div className="min-h-screen bg-slate-50 p-8 relative">
            <a href="/" className="text-sm text-slate-500 hover:text-blue-600 mb-4 inline-block">&larr; Back to Dashboard</a>
            <header className="mb-8 flex justify-between items-center">
                <div>
                    <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-2">
                        <Truck className="text-blue-600" /> Supplier Management
                    </h1>
                    <p className="text-slate-500 mt-1">Configure Lead Times & Automate Negotiations.</p>
                </div>
                <button
                    onClick={() => setShowAdd(!showAdd)}
                    className="bg-blue-600 text-white px-4 py-2 rounded-lg font-bold flex items-center gap-2 hover:bg-blue-700"
                >
                    <Plus size={18} /> Add Supplier
                </button>
            </header>

            {/* Negotiation Modal */}
            {negotiatingId && (
                <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
                    <div className="bg-white rounded-xl shadow-2xl max-w-2xl w-full flex flex-col max-h-[90vh]">
                        <div className="p-6 border-b border-slate-100 flex justify-between items-center bg-slate-50 rounded-t-xl">
                            <h3 className="font-bold text-slate-800 flex items-center gap-2">
                                <Sparkles className="text-purple-600" size={20} /> AI Negotiator
                            </h3>
                            <button onClick={() => setNegotiatingId(null)} className="text-slate-400 hover:text-slate-600">
                                <X size={24} />
                            </button>
                        </div>

                        <div className="p-6 overflow-y-auto">
                            {draftLoading ? (
                                <div className="space-y-4 animate-pulse">
                                    <div className="h-4 bg-slate-100 rounded w-1/4"></div>
                                    <div className="h-32 bg-slate-100 rounded w-full"></div>
                                    <div className="h-8 bg-slate-100 rounded w-full"></div>
                                    <div className="text-center text-sm text-slate-400">Analyzing spend history & generating strategy...</div>
                                </div>
                            ) : draft ? (
                                <div className="space-y-6">
                                    {/* Insight Badge */}
                                    <div className={`p-4 rounded-lg flex items-center justify-between ${draft.is_high_leverage ? 'bg-emerald-50 border border-emerald-100' : 'bg-blue-50 border-blue-100'}`}>
                                        <div>
                                            <div className={`font-bold text-sm uppercase ${draft.is_high_leverage ? 'text-emerald-700' : 'text-blue-700'}`}>
                                                {draft.is_high_leverage ? "High Leverage Opportunity" : "Relationship Builder"}
                                            </div>
                                            <div className="text-slate-600 text-sm mt-1">
                                                Based on your <strong>${draft.metrics.annual_spend.toLocaleString()}</strong> annual spend (+{draft.metrics.growth_yoy}% YoY).
                                            </div>
                                        </div>
                                        <div className="text-2xl font-black text-slate-800">
                                            -${draft.estimated_savings.toLocaleString()}
                                        </div>
                                    </div>

                                    {/* Email Draft */}
                                    <div className="space-y-2">
                                        <label className="text-xs font-bold text-slate-500 uppercase">Subject Line</label>
                                        <input
                                            value={draft.draft.subject}
                                            readOnly
                                            className="w-full p-2 border border-slate-200 rounded font-medium text-slate-800 bg-slate-50"
                                        />
                                    </div>
                                    <div className="space-y-2">
                                        <div className="flex justify-between items-end">
                                            <label className="text-xs font-bold text-slate-500 uppercase">Email Body</label>
                                            <span className="text-xs text-purple-600 flex items-center gap-1 cursor-pointer hover:underline">
                                                <Edit3 size={12} /> Refine with AI
                                            </span>
                                        </div>
                                        <textarea
                                            value={draft.draft.body}
                                            readOnly
                                            className="w-full p-4 border border-slate-200 rounded-lg text-slate-700 h-64 font-sans leading-relaxed focus:ring-2 focus:ring-purple-500 outline-none"
                                        />
                                    </div>
                                </div>
                            ) : null}
                        </div>

                        <div className="p-6 border-t border-slate-100 bg-slate-50 rounded-b-xl flex justify-end gap-3">
                            <button onClick={() => setNegotiatingId(null)} className="px-6 py-2 text-slate-600 font-bold hover:bg-slate-100 rounded-lg transition">
                                Discard
                            </button>
                            <button
                                disabled={!draft}
                                onClick={sendNegotiation}
                                className="px-6 py-2 bg-purple-600 text-white font-bold rounded-lg hover:bg-purple-700 shadow-lg shadow-purple-200 flex items-center gap-2 transition transform hover:scale-105"
                            >
                                <Send size={18} /> Send & Save
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* Existing Add Form */}
            {showAdd && (
                <div className="bg-white p-6 rounded-xl shadow-md border border-blue-100 mb-8 animate-in fade-in slide-in-from-top-4">
                    <h3 className="font-bold text-lg mb-4">New Supplier</h3>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-4">
                        <input className="p-2 border rounded" placeholder="Supplier Name" value={newSupplier.name} onChange={e => setNewSupplier({ ...newSupplier, name: e.target.value })} />
                        <input className="p-2 border rounded" placeholder="Email (Optional)" value={newSupplier.contact_email} onChange={e => setNewSupplier({ ...newSupplier, contact_email: e.target.value })} />
                        <input type="number" className="p-2 border rounded" placeholder="Lead Time (Days)" value={newSupplier.lead_time_days} onChange={e => setNewSupplier({ ...newSupplier, lead_time_days: e.target.value })} />
                        <input className="p-2 border rounded" placeholder="Country" value={newSupplier.country} onChange={e => setNewSupplier({ ...newSupplier, country: e.target.value })} />
                    </div>
                    <button onClick={handleCreate} className="bg-blue-600 text-white px-6 py-2 rounded-lg font-bold flex items-center gap-2">
                        <Save size={18} /> Save Supplier
                    </button>
                </div>
            )}

            {/* Supplier List */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {suppliers.map(s => (
                    <div key={s.id} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm hover:shadow-md transition group">
                        <div className="flex justify-between items-start mb-4">
                            <div>
                                <h3 className="font-bold text-lg text-slate-800">{s.name}</h3>
                                {s.country && <div className="text-xs text-slate-500 flex items-center gap-1 mt-1"><MapPin size={12} /> {s.country}</div>}
                            </div>
                            <div className="flex flex-col items-end">
                                <span className={`px-2 py-1 rounded text-xs font-bold ${s.lead_time_days > 14 ? 'bg-orange-100 text-orange-700' : 'bg-green-100 text-green-700'}`}>
                                    {s.lead_time_days} Days Lead Time
                                </span>
                            </div>
                        </div>

                        <div className="flex items-center justify-between mt-6 pt-4 border-t border-slate-100">
                            <div className="text-xs text-slate-400">
                                Last Order: <span className="text-slate-600 font-medium">3 days ago</span>
                            </div>
                            <button
                                onClick={() => startNegotiation(s.id)}
                                className="text-purple-600 text-sm font-bold flex items-center gap-1 hover:bg-purple-50 px-3 py-1.5 rounded-lg transition"
                            >
                                <Sparkles size={14} /> AI Negotiate
                            </button>
                        </div>
                    </div>
                ))}
            </div>

            {suppliers.length === 0 && !loading && (
                <div className="text-center py-20 bg-white rounded-xl border border-dashed border-slate-300">
                    <Truck className="mx-auto text-slate-300 mb-4" size={48} />
                    <p className="text-slate-500">No suppliers found. Add one to start optimizing.</p>
                </div>
            )}
        </div>
    );
}
