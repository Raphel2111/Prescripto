import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { Check, Loader2, Link as LinkIcon, ShoppingBag, Server } from 'lucide-react';
import Skeleton from './Skeleton';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function Integrations() {
    const { t } = useTranslation();
    const [connecting, setConnecting] = useState(false);
    const [syncing, setSyncing] = useState(false);
    const [shopifyConnected, setShopifyConnected] = useState(false);
    const [modalOpen, setModalOpen] = useState(false);

    // Form State
    const [storeUrl, setStoreUrl] = useState("");
    const [apiKey, setApiKey] = useState("");

    const handleConnect = async () => {
        setConnecting(true);
        try {
            const token = localStorage.getItem("prescripto_token");
            const res = await fetch(`${API_URL}/integrations/connect`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    platform: 'shopify',
                    store_url: storeUrl,
                    api_key: apiKey
                })
            });

            if (!res.ok) throw new Error("Connection failed. Check credentials.");

            toast.success("Shopify Connected Successfully!");
            setShopifyConnected(true);
            setModalOpen(false);
        } catch (e) {
            toast.error(e.message);
        } finally {
            setConnecting(false);
        }
    };

    const handleSync = async () => {
        setSyncing(true);
        try {
            const token = localStorage.getItem("prescripto_token");
            const res = await fetch(`${API_URL}/integrations/sync/shopify`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` }
            });

            if (!res.ok) throw new Error("Sync failed");

            const data = await res.json();
            toast.success(`Sync Complete: ${data.details.products_imported} Products, ${data.details.orders_imported} Orders imported.`);
        } catch (e) {
            toast.error(e.message);
        } finally {
            setSyncing(false);
        }
    };

    return (
        <div className="min-h-screen bg-slate-50 p-8">
            <a href="/" className="text-sm text-slate-500 hover:text-blue-600 mb-4 inline-block">&larr; Back to Dashboard</a>

            <header className="mb-10">
                <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-2">
                    <LinkIcon className="text-blue-600" /> Integrations Hub
                </h1>
                <p className="text-slate-500 mt-1">Connect your e-commerce stores to centralize inventory intelligence.</p>
            </header>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {/* Shopify Card */}
                <div className={`bg-white p-6 rounded-xl border ${shopifyConnected ? 'border-green-200 ring-1 ring-green-100' : 'border-slate-100'} shadow-sm relative overflow-hidden transition-all hover:shadow-md`}>
                    <div className="flex justify-between items-start mb-4">
                        <div className="bg-green-50 p-3 rounded-lg">
                            <ShoppingBag className="text-green-600" size={24} />
                        </div>
                        {shopifyConnected && <span className="bg-green-100 text-green-700 text-xs font-bold px-2 py-1 rounded flex items-center gap-1"><Check size={12} /> Connected</span>}
                    </div>

                    <h3 className="font-bold text-xl text-slate-800 mb-2">Shopify</h3>
                    <p className="text-sm text-slate-500 mb-6">
                        Sync Products, Orders, and Customers in real-time. Supports multi-location inventory.
                    </p>

                    {shopifyConnected ? (
                        <button
                            onClick={handleSync}
                            disabled={syncing}
                            className="w-full bg-slate-900 text-white py-2 rounded-lg font-medium hover:bg-slate-800 flex justify-center items-center gap-2"
                        >
                            {syncing ? <Loader2 className="animate-spin" size={18} /> : "Sync Now"}
                        </button>
                    ) : (
                        <button
                            onClick={() => setModalOpen(true)}
                            className="w-full border border-slate-200 text-slate-700 py-2 rounded-lg font-medium hover:bg-slate-50"
                        >
                            Connect Store
                        </button>
                    )}
                </div>

                {/* WooCommerce Card */}
                <div className="bg-white p-6 rounded-xl border border-slate-100 shadow-sm opacity-75 grayscale hover:grayscale-0 transition-all">
                    <div className="flex justify-between items-start mb-4">
                        <div className="bg-purple-50 p-3 rounded-lg">
                            <Server className="text-purple-600" size={24} />
                        </div>
                        <span className="bg-slate-100 text-slate-500 text-xs font-bold px-2 py-1 rounded">Coming Soon</span>
                    </div>

                    <h3 className="font-bold text-xl text-slate-800 mb-2">WooCommerce</h3>
                    <p className="text-sm text-slate-500 mb-6">
                        Deep integration for WordPress stores. Sync stock levels and forecast demand.
                    </p>

                    <button disabled className="w-full border border-slate-100 text-slate-300 py-2 rounded-lg font-medium cursor-not-allowed">
                        Join Waitlist
                    </button>
                </div>
            </div>

            {/* Connection Modal */}
            {modalOpen && (
                <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
                    <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-2xl animate-in zoom-in-95">
                        <h3 className="text-xl font-bold mb-4">Connect Shopify</h3>
                        <div className="space-y-4">
                            <div>
                                <label className="block text-sm font-medium text-slate-700 mb-1">Store URL</label>
                                <input
                                    className="w-full p-2 border rounded-lg"
                                    placeholder="my-store.myshopify.com"
                                    value={storeUrl}
                                    onChange={e => setStoreUrl(e.target.value)}
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-slate-700 mb-1">Admin API Key</label>
                                <input
                                    type="password"
                                    className="w-full p-2 border rounded-lg"
                                    placeholder="shpat_xxxxxxxxxxxxx"
                                    value={apiKey}
                                    onChange={e => setApiKey(e.target.value)}
                                />
                                <p className="text-xs text-slate-400 mt-1">We encrypt this key before storage.</p>
                            </div>
                        </div>
                        <div className="flex justify-end gap-3 mt-6">
                            <button onClick={() => setModalOpen(false)} className="px-4 py-2 text-slate-600 hover:bg-slate-50 rounded-lg">Cancel</button>
                            <button
                                onClick={handleConnect}
                                disabled={connecting}
                                className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 flex items-center gap-2"
                            >
                                {connecting && <Loader2 className="animate-spin" size={16} />}
                                {connecting ? "Connecting..." : "Connect Shop"}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
