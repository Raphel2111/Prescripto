import { useState, useEffect } from 'react';
import { CreditCard, Calendar, Crown, AlertTriangle, Check, ExternalLink, RefreshCw } from 'lucide-react';
import { toast } from 'sonner';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * BillingSettings - Subscription management UI
 * Shows plan, status, next billing, and manage options
 */
export default function BillingSettings() {
    const [billing, setBilling] = useState(null);
    const [loading, setLoading] = useState(true);
    const [actionLoading, setActionLoading] = useState(false);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    useEffect(() => {
        fetchBilling();
    }, []);

    const fetchBilling = async () => {
        try {
            const res = await fetch(`${API_URL}/billing/status`, { headers });
            if (res.ok) {
                setBilling(await res.json());
            }
        } catch (e) {
            console.error('Billing error:', e);
        } finally {
            setLoading(false);
        }
    };

    const openPortal = async () => {
        setActionLoading(true);
        try {
            const res = await fetch(`${API_URL}/billing/portal`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                const data = await res.json();
                window.open(data.portal_url, '_blank');
            }
        } catch (e) {
            toast.error('Failed to open billing portal');
        } finally {
            setActionLoading(false);
        }
    };

    const upgradePlan = async (plan) => {
        setActionLoading(true);
        try {
            const res = await fetch(`${API_URL}/billing/create-checkout`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ plan })
            });
            if (res.ok) {
                const data = await res.json();
                window.location.href = data.checkout_url;
            }
        } catch (e) {
            toast.error('Failed to create checkout');
        } finally {
            setActionLoading(false);
        }
    };

    const cancelSubscription = async () => {
        if (!confirm('Are you sure? You will keep access until the end of your billing period.')) {
            return;
        }

        setActionLoading(true);
        try {
            const res = await fetch(`${API_URL}/billing/cancel`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                const data = await res.json();
                toast.success(data.message);
                fetchBilling();
            }
        } catch (e) {
            toast.error('Failed to cancel subscription');
        } finally {
            setActionLoading(false);
        }
    };

    const reactivateSubscription = async () => {
        setActionLoading(true);
        try {
            const res = await fetch(`${API_URL}/billing/reactivate`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                toast.success('Subscription reactivated!');
                fetchBilling();
            }
        } catch (e) {
            toast.error('Failed to reactivate');
        } finally {
            setActionLoading(false);
        }
    };

    if (loading) {
        return (
            <div className="bg-white rounded-xl border p-6 animate-pulse">
                <div className="h-32 bg-slate-100 rounded"></div>
            </div>
        );
    }

    const planColors = {
        free: 'from-slate-100 to-slate-50 border-slate-200',
        pro: 'from-blue-100 to-indigo-50 border-blue-200',
        fintech: 'from-purple-100 to-violet-50 border-purple-200'
    };

    const planIcons = {
        free: '🆓',
        pro: '⭐',
        fintech: '👑'
    };

    const statusColors = {
        active: 'bg-green-100 text-green-700',
        trial: 'bg-amber-100 text-amber-700',
        cancelled: 'bg-orange-100 text-orange-700',
        past_due: 'bg-red-100 text-red-700',
        expired: 'bg-slate-100 text-slate-700'
    };

    return (
        <div className="space-y-6">
            {/* Current Plan Card */}
            <div className={`rounded-xl border-2 p-6 bg-gradient-to-br ${planColors[billing?.plan] || planColors.free}`}>
                <div className="flex items-start justify-between">
                    <div>
                        <div className="flex items-center gap-2 mb-2">
                            <span className="text-2xl">{planIcons[billing?.plan] || '🆓'}</span>
                            <h3 className="text-xl font-bold text-slate-800 capitalize">
                                {billing?.plan || 'Free'} Plan
                            </h3>
                        </div>

                        <div className="flex items-center gap-3 mb-4">
                            <span className={`px-3 py-1 rounded-full text-sm font-medium ${statusColors[billing?.status] || statusColors.active}`}>
                                {billing?.status === 'cancelled' ? 'Cancelling' : billing?.status}
                            </span>
                            {billing?.price > 0 && (
                                <span className="text-slate-600 font-medium">
                                    €{billing.price}/month
                                </span>
                            )}
                        </div>

                        {billing?.next_billing && (
                            <div className="flex items-center gap-2 text-sm text-slate-600">
                                <Calendar size={16} />
                                <span>
                                    Next billing: {new Date(billing.next_billing).toLocaleDateString()}
                                </span>
                            </div>
                        )}

                        {billing?.is_trial && billing?.trial_ends_at && (
                            <div className="flex items-center gap-2 text-sm text-amber-700 mt-1">
                                <AlertTriangle size={16} />
                                <span>
                                    Trial ends: {new Date(billing.trial_ends_at).toLocaleDateString()}
                                </span>
                            </div>
                        )}

                        {billing?.status === 'cancelled' && billing?.expires_at && (
                            <div className="flex items-center gap-2 text-sm text-orange-700 mt-1">
                                <AlertTriangle size={16} />
                                <span>
                                    Access until: {new Date(billing.expires_at).toLocaleDateString()}
                                </span>
                            </div>
                        )}
                    </div>

                    <div className="flex flex-col gap-2">
                        {billing?.has_subscription && (
                            <button
                                onClick={openPortal}
                                disabled={actionLoading}
                                className="flex items-center gap-2 bg-white hover:bg-slate-50 text-slate-700 px-4 py-2 rounded-lg border shadow-sm font-medium transition disabled:opacity-50"
                            >
                                <CreditCard size={16} />
                                Manage Subscription
                                <ExternalLink size={14} />
                            </button>
                        )}

                        <button
                            onClick={fetchBilling}
                            className="flex items-center gap-2 text-slate-500 hover:text-slate-700 text-sm"
                        >
                            <RefreshCw size={14} />
                            Refresh
                        </button>
                    </div>
                </div>
            </div>

            {/* Actions based on status */}
            <div className="bg-white rounded-xl border p-6">
                <h4 className="font-bold text-slate-800 mb-4">Subscription Actions</h4>

                <div className="space-y-3">
                    {/* Upgrade options */}
                    {billing?.plan === 'free' && (
                        <>
                            <button
                                onClick={() => upgradePlan('pro')}
                                disabled={actionLoading}
                                className="w-full flex items-center justify-between p-4 rounded-lg border-2 border-blue-200 bg-blue-50 hover:bg-blue-100 transition disabled:opacity-50"
                            >
                                <div className="flex items-center gap-3">
                                    <span className="text-2xl">⭐</span>
                                    <div className="text-left">
                                        <p className="font-bold text-blue-800">Upgrade to Pro</p>
                                        <p className="text-sm text-blue-600">€49/month - Full financial intelligence</p>
                                    </div>
                                </div>
                                <span className="text-blue-600 font-medium">→</span>
                            </button>

                            <button
                                onClick={() => upgradePlan('fintech')}
                                disabled={actionLoading}
                                className="w-full flex items-center justify-between p-4 rounded-lg border-2 border-purple-200 bg-purple-50 hover:bg-purple-100 transition disabled:opacity-50"
                            >
                                <div className="flex items-center gap-3">
                                    <span className="text-2xl">👑</span>
                                    <div className="text-left">
                                        <p className="font-bold text-purple-800">Upgrade to Fintech</p>
                                        <p className="text-sm text-purple-600">€149/month - Banking sync + API</p>
                                    </div>
                                </div>
                                <span className="text-purple-600 font-medium">→</span>
                            </button>
                        </>
                    )}

                    {billing?.plan === 'pro' && (
                        <button
                            onClick={() => upgradePlan('fintech')}
                            disabled={actionLoading}
                            className="w-full flex items-center justify-between p-4 rounded-lg border-2 border-purple-200 bg-purple-50 hover:bg-purple-100 transition disabled:opacity-50"
                        >
                            <div className="flex items-center gap-3">
                                <span className="text-2xl">👑</span>
                                <div className="text-left">
                                    <p className="font-bold text-purple-800">Upgrade to Fintech</p>
                                    <p className="text-sm text-purple-600">€149/month - Banking sync + API</p>
                                </div>
                            </div>
                            <span className="text-purple-600 font-medium">→</span>
                        </button>
                    )}

                    {/* Cancel/Reactivate */}
                    {billing?.has_subscription && billing?.status === 'active' && (
                        <button
                            onClick={cancelSubscription}
                            disabled={actionLoading}
                            className="w-full text-left p-4 rounded-lg border border-slate-200 hover:border-red-200 hover:bg-red-50 transition text-slate-600 hover:text-red-600"
                        >
                            Cancel subscription (keep access until period end)
                        </button>
                    )}

                    {billing?.status === 'cancelled' && billing?.has_subscription && (
                        <button
                            onClick={reactivateSubscription}
                            disabled={actionLoading}
                            className="w-full flex items-center justify-center gap-2 p-4 rounded-lg bg-green-600 hover:bg-green-700 text-white font-medium transition disabled:opacity-50"
                        >
                            <Check size={18} />
                            Reactivate Subscription
                        </button>
                    )}
                </div>
            </div>

            {/* Payment Failed Warning */}
            {billing?.status === 'past_due' && (
                <div className="bg-red-50 border border-red-200 rounded-xl p-4">
                    <div className="flex items-start gap-3">
                        <AlertTriangle className="text-red-500 flex-shrink-0 mt-0.5" size={20} />
                        <div>
                            <p className="font-bold text-red-800">Payment Failed</p>
                            <p className="text-sm text-red-600 mb-3">
                                Your last payment didn't go through. Please update your payment method to continue using Pro features.
                            </p>
                            <button
                                onClick={openPortal}
                                disabled={actionLoading}
                                className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg font-medium transition"
                            >
                                Update Payment Method
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
