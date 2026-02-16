import { useState, useEffect } from 'react';
import { Check, X, Sparkles, Shield, Zap, Crown, ArrowRight } from 'lucide-react';
import { toast } from 'sonner';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * UpgradePage - Pricing table with plan comparison
 * "You're not buying features. You're buying survival."
 */
export default function UpgradePage() {
    const [pricing, setPricing] = useState(null);
    const [loading, setLoading] = useState(true);
    const [startingTrial, setStartingTrial] = useState(false);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    useEffect(() => {
        fetchPricing();
    }, []);

    const fetchPricing = async () => {
        try {
            const res = await fetch(`${API_URL}/subscription/pricing`, { headers });
            if (res.ok) {
                setPricing(await res.json());
            }
        } catch (e) {
            console.error('Pricing error:', e);
        } finally {
            setLoading(false);
        }
    };

    const startTrial = async () => {
        setStartingTrial(true);
        try {
            const res = await fetch(`${API_URL}/subscription/trial`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                const data = await res.json();
                toast.success(`🎉 Trial started! You have ${data.days} days of Pro features.`);
                fetchPricing();
            }
        } catch (e) {
            toast.error('Failed to start trial');
        } finally {
            setStartingTrial(false);
        }
    };

    if (loading) {
        return (
            <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex items-center justify-center">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
            </div>
        );
    }

    const planIcons = {
        free: Shield,
        pro: Sparkles,
        fintech: Crown
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50 py-12 px-4">
            <div className="max-w-6xl mx-auto">
                {/* Header */}
                <div className="text-center mb-12">
                    <h1 className="text-4xl font-bold text-slate-800 mb-4">
                        Protect Your Cash Flow
                    </h1>
                    <p className="text-xl text-slate-600 max-w-2xl mx-auto">
                        PrescriptoAI isn't expensive. It's cheap compared to one bad purchase order.
                    </p>
                    {pricing?.current?.is_trial && (
                        <div className="mt-4 inline-block bg-amber-100 text-amber-800 px-4 py-2 rounded-full text-sm font-medium">
                            🎉 You're on a Pro trial ending {new Date(pricing.current.trial_ends_at).toLocaleDateString()}
                        </div>
                    )}
                </div>

                {/* Pricing Cards */}
                <div className="grid md:grid-cols-3 gap-8 mb-12">
                    {pricing?.plans?.map((plan) => {
                        const Icon = planIcons[plan.plan] || Shield;
                        const isCurrent = pricing.current?.plan === plan.plan;
                        const isHighlighted = plan.highlighted;

                        return (
                            <div
                                key={plan.plan}
                                className={`relative bg-white rounded-2xl shadow-lg overflow-hidden transition-transform hover:scale-105 ${isHighlighted ? 'ring-2 ring-blue-500 shadow-xl' : ''
                                    }`}
                            >
                                {plan.badge && (
                                    <div className="absolute top-0 right-0 bg-blue-600 text-white text-xs font-bold px-3 py-1 rounded-bl-lg">
                                        {plan.badge}
                                    </div>
                                )}

                                <div className={`p-6 ${isHighlighted ? 'bg-gradient-to-br from-blue-50 to-indigo-50' : ''}`}>
                                    <div className="flex items-center gap-3 mb-4">
                                        <div className={`p-2 rounded-xl ${isHighlighted ? 'bg-blue-100' : 'bg-slate-100'}`}>
                                            <Icon className={isHighlighted ? 'text-blue-600' : 'text-slate-600'} size={24} />
                                        </div>
                                        <h3 className="text-xl font-bold text-slate-800">{plan.name}</h3>
                                    </div>

                                    <div className="mb-4">
                                        <span className="text-4xl font-bold text-slate-900">{plan.price}</span>
                                        <span className="text-slate-500">{plan.period}</span>
                                    </div>

                                    <ul className="space-y-3 mb-6">
                                        {plan.features.map((feature, i) => (
                                            <li key={i} className="flex items-center gap-2 text-sm text-slate-600">
                                                <Check size={16} className="text-green-500 flex-shrink-0" />
                                                {feature}
                                            </li>
                                        ))}
                                    </ul>

                                    {isCurrent ? (
                                        <button
                                            disabled
                                            className="w-full py-3 px-4 rounded-xl bg-slate-100 text-slate-500 font-medium"
                                        >
                                            Current Plan
                                        </button>
                                    ) : plan.plan === 'pro' ? (
                                        <button
                                            onClick={startTrial}
                                            disabled={startingTrial || pricing.current?.is_trial}
                                            className="w-full py-3 px-4 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-medium flex items-center justify-center gap-2 transition disabled:opacity-50"
                                        >
                                            {startingTrial ? 'Starting...' : (
                                                <>
                                                    Start 14-Day Free Trial
                                                    <ArrowRight size={16} />
                                                </>
                                            )}
                                        </button>
                                    ) : plan.plan === 'fintech' ? (
                                        <button
                                            onClick={() => toast.info('Contact us at hello@prescriptoai.com')}
                                            className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-700 hover:to-indigo-700 text-white font-medium transition"
                                        >
                                            Contact Sales
                                        </button>
                                    ) : (
                                        <button
                                            disabled
                                            className="w-full py-3 px-4 rounded-xl bg-slate-100 text-slate-400 font-medium"
                                        >
                                            Free Forever
                                        </button>
                                    )}
                                </div>
                            </div>
                        );
                    })}
                </div>

                {/* Feature Comparison */}
                <div className="bg-white rounded-2xl shadow-lg overflow-hidden">
                    <div className="p-6 border-b bg-slate-50">
                        <h2 className="text-xl font-bold text-slate-800">Feature Comparison</h2>
                    </div>
                    <div className="p-6 overflow-x-auto">
                        <table className="w-full">
                            <thead>
                                <tr className="border-b">
                                    <th className="text-left py-3 px-4 text-slate-500 font-medium">Feature</th>
                                    <th className="text-center py-3 px-4 text-slate-700 font-bold">Free</th>
                                    <th className="text-center py-3 px-4 text-blue-600 font-bold">Pro</th>
                                    <th className="text-center py-3 px-4 text-purple-600 font-bold">Fintech</th>
                                </tr>
                            </thead>
                            <tbody>
                                {[
                                    { name: 'SKU Limit', free: '50', pro: '500', fintech: 'Unlimited' },
                                    { name: 'Forecast Days', free: '7', pro: '30', fintech: 'Unlimited' },
                                    { name: 'Risk Score', free: true, pro: true, fintech: true },
                                    { name: 'Health History', free: false, pro: true, fintech: true },
                                    { name: 'Decision Value', free: false, pro: true, fintech: true },
                                    { name: 'Email Alerts', free: false, pro: true, fintech: true },
                                    { name: 'Banking Sync', free: false, pro: false, fintech: true },
                                    { name: 'API Access', free: false, pro: false, fintech: true }
                                ].map((row, i) => (
                                    <tr key={i} className="border-b last:border-0">
                                        <td className="py-3 px-4 text-slate-700">{row.name}</td>
                                        <td className="py-3 px-4 text-center">
                                            {typeof row.free === 'boolean' ? (
                                                row.free ? <Check className="mx-auto text-green-500" size={18} /> : <X className="mx-auto text-slate-300" size={18} />
                                            ) : <span className="text-slate-600">{row.free}</span>}
                                        </td>
                                        <td className="py-3 px-4 text-center bg-blue-50/30">
                                            {typeof row.pro === 'boolean' ? (
                                                row.pro ? <Check className="mx-auto text-green-500" size={18} /> : <X className="mx-auto text-slate-300" size={18} />
                                            ) : <span className="font-medium text-blue-700">{row.pro}</span>}
                                        </td>
                                        <td className="py-3 px-4 text-center">
                                            {typeof row.fintech === 'boolean' ? (
                                                row.fintech ? <Check className="mx-auto text-green-500" size={18} /> : <X className="mx-auto text-slate-300" size={18} />
                                            ) : <span className="font-medium text-purple-700">{row.fintech}</span>}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>

                {/* Bottom CTA */}
                <div className="mt-12 text-center">
                    <p className="text-slate-500 mb-2">
                        Questions? Email us at{' '}
                        <a href="mailto:hello@prescriptoai.com" className="text-blue-600 hover:underline">
                            hello@prescriptoai.com
                        </a>
                    </p>
                    <p className="text-sm text-slate-400">
                        All plans include a 14-day money-back guarantee
                    </p>
                </div>
            </div>
        </div>
    );
}
