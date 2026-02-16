import { useState, useEffect, createContext, useContext } from 'react';
import { Lock, Sparkles, ArrowRight, X } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

// ============================================
// PLAN CONTEXT
// ============================================

const PlanContext = createContext(null);

export function PlanProvider({ children }) {
    const [plan, setPlan] = useState(null);
    const [loading, setLoading] = useState(true);

    const token = localStorage.getItem('prescripto_token');

    useEffect(() => {
        if (!token) {
            setLoading(false);
            return;
        }

        fetch(`${API_URL}/subscription/plan`, {
            headers: { 'Authorization': `Bearer ${token}` }
        })
            .then(res => res.ok ? res.json() : null)
            .then(data => {
                setPlan(data);
                setLoading(false);
            })
            .catch(() => setLoading(false));
    }, [token]);

    const refreshPlan = async () => {
        if (!token) return;
        const res = await fetch(`${API_URL}/subscription/plan`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) setPlan(await res.json());
    };

    return (
        <PlanContext.Provider value={{ plan, loading, refreshPlan }}>
            {children}
        </PlanContext.Provider>
    );
}

export function usePlan() {
    return useContext(PlanContext);
}


// ============================================
// FEATURE GATE COMPONENT
// ============================================

/**
 * FeatureGate - Wraps content that requires a specific plan
 * Shows locked overlay with upgrade CTA if user lacks access
 * 
 * Usage:
 *   <FeatureGate feature="health_history">
 *       <HealthChart />
 *   </FeatureGate>
 */
export default function FeatureGate({ feature, children, fallback = null }) {
    const { plan, loading } = usePlan();
    const [access, setAccess] = useState(null);
    const navigate = useNavigate();

    const token = localStorage.getItem('prescripto_token');

    useEffect(() => {
        if (!token || loading) return;

        fetch(`${API_URL}/subscription/feature-check?feature=${feature}`, {
            headers: { 'Authorization': `Bearer ${token}` }
        })
            .then(res => res.json())
            .then(data => setAccess(data))
            .catch(() => setAccess({ allowed: false }));
    }, [feature, token, loading, plan]);

    if (loading || access === null) {
        return fallback || (
            <div className="bg-slate-50 rounded-xl p-6 animate-pulse">
                <div className="h-24 bg-slate-100 rounded"></div>
            </div>
        );
    }

    if (access.allowed) {
        return children;
    }

    // Locked state
    const info = access.feature_info || {};

    return (
        <div className="relative">
            {/* Blurred content preview */}
            <div className="filter blur-sm opacity-50 pointer-events-none">
                {children}
            </div>

            {/* Lock overlay */}
            <div className="absolute inset-0 bg-white/80 backdrop-blur-sm flex items-center justify-center rounded-xl">
                <div className="text-center p-6 max-w-sm">
                    <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-4">
                        <Lock className="text-blue-600" size={24} />
                    </div>
                    <h3 className="font-bold text-slate-800 mb-2">
                        {info.title || 'Feature Locked'}
                    </h3>
                    <p className="text-slate-500 text-sm mb-4">
                        {info.benefit || `Available in ${access.upgrade_to?.toUpperCase()} Plan`}
                    </p>
                    <button
                        onClick={() => navigate('/upgrade')}
                        className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg font-medium transition"
                    >
                        <Sparkles size={16} />
                        Upgrade to {access.upgrade_to?.charAt(0).toUpperCase() + access.upgrade_to?.slice(1)}
                        <ArrowRight size={16} />
                    </button>
                </div>
            </div>
        </div>
    );
}


// ============================================
// UPGRADE MODAL (for inline prompts)
// ============================================

export function UpgradeModal({ isOpen, onClose, feature }) {
    const navigate = useNavigate();

    const featureInfo = {
        health_history: {
            title: '📊 Health History',
            benefit: 'Track your financial health over 90 days',
            value: 'Detect trends and predict problems before they happen'
        },
        decision_value: {
            title: '💰 Decision Value',
            benefit: 'See exactly how much money you\'re saving',
            value: 'Quantify the ROI of every smart financial decision'
        },
        email_alerts: {
            title: '📧 Email Alerts',
            benefit: 'Get notified before cash problems hit',
            value: 'Never miss a critical runway or liquidity warning'
        },
        banking_sync: {
            title: '🏦 Banking Sync',
            benefit: 'Connect your bank for real-time cash visibility',
            value: 'Live data instead of manual updates'
        }
    };

    const info = featureInfo[feature] || {
        title: 'Premium Feature',
        benefit: 'This feature requires a paid plan',
        value: 'Upgrade to access more powerful tools'
    };

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl max-w-md w-full shadow-xl">
                <div className="p-6">
                    <button
                        onClick={onClose}
                        className="absolute top-4 right-4 text-slate-400 hover:text-slate-600"
                    >
                        <X size={20} />
                    </button>

                    <div className="text-center">
                        <div className="w-16 h-16 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                            <Lock className="text-blue-600" size={32} />
                        </div>

                        <h2 className="text-2xl font-bold text-slate-800 mb-2">
                            {info.title}
                        </h2>

                        <p className="text-slate-600 mb-2">{info.benefit}</p>
                        <p className="text-sm text-slate-500 mb-6">{info.value}</p>

                        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl p-4 mb-6">
                            <p className="text-sm text-slate-600 mb-2">Available in Pro Plan:</p>
                            <ul className="text-left text-sm space-y-1">
                                <li className="flex items-center gap-2">
                                    <span className="text-green-500">✓</span> Financial History
                                </li>
                                <li className="flex items-center gap-2">
                                    <span className="text-green-500">✓</span> Savings Tracking
                                </li>
                                <li className="flex items-center gap-2">
                                    <span className="text-green-500">✓</span> Email Alerts
                                </li>
                            </ul>
                        </div>

                        <button
                            onClick={() => {
                                onClose();
                                navigate('/upgrade');
                            }}
                            className="w-full bg-blue-600 hover:bg-blue-700 text-white py-3 rounded-xl font-medium flex items-center justify-center gap-2 transition"
                        >
                            <Sparkles size={18} />
                            Start 14-Day Free Trial
                        </button>

                        <button
                            onClick={onClose}
                            className="w-full mt-3 text-slate-500 hover:text-slate-700 py-2 text-sm"
                        >
                            Maybe later
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}
