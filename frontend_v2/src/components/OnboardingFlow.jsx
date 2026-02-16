import { useState, useEffect } from 'react';
import { Upload, Settings, Bell, CheckCircle, ArrowRight, X, Sparkles } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * OnboardingFlow - 3-step guided setup
 * Step 1: Upload Data
 * Step 2: Configure Cashflow
 * Step 3: Set Up Alerts
 */
export default function OnboardingFlow({ onComplete }) {
    const [status, setStatus] = useState(null);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    useEffect(() => {
        fetchStatus();
    }, []);

    const fetchStatus = async () => {
        try {
            const res = await fetch(`${API_URL}/onboarding/status`, { headers });
            if (res.ok) {
                const data = await res.json();
                setStatus(data);
                if (data.is_complete && onComplete) {
                    onComplete();
                }
            }
        } catch (e) {
            console.error('Onboarding error:', e);
        } finally {
            setLoading(false);
        }
    };

    const completeStep = async (step) => {
        try {
            const res = await fetch(`${API_URL}/onboarding/step`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ step })
            });
            if (res.ok) {
                const data = await res.json();
                setStatus(data);
                if (data.is_complete && onComplete) {
                    toast.success('🎉 Onboarding complete! Welcome to PrescriptoAI.');
                    onComplete();
                }
            }
        } catch (e) {
            console.error('Step error:', e);
        }
    };

    const skipOnboarding = async () => {
        try {
            await fetch(`${API_URL}/onboarding/skip`, { method: 'POST', headers });
            toast.info('You can complete setup later in Settings');
            if (onComplete) onComplete();
        } catch (e) {
            console.error('Skip error:', e);
        }
    };

    if (loading) {
        return (
            <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-50 flex items-center justify-center">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
            </div>
        );
    }

    if (status?.is_complete) {
        return null; // Already complete
    }

    const steps = [
        {
            key: 'data_upload',
            title: 'Upload Your Data',
            description: 'Import your products and sales data to get started',
            icon: Upload,
            action: () => {
                navigate('/settings?tab=import');
                completeStep('data_upload');
            },
            actionLabel: 'Go to Import'
        },
        {
            key: 'cashflow_config',
            title: 'Configure Cashflow',
            description: 'Set your bank balance and monthly costs',
            icon: Settings,
            action: () => {
                navigate('/cashflow');
                completeStep('cashflow_config');
            },
            actionLabel: 'Configure Now'
        },
        {
            key: 'alerts_config',
            title: 'Set Up Alerts',
            description: 'Get notified about critical financial changes',
            icon: Bell,
            action: () => {
                navigate('/cashflow?tab=alerts');
                completeStep('alerts_config');
            },
            actionLabel: 'Set Up Alerts'
        }
    ];

    const currentStepIndex = status?.steps?.findIndex(s => !s.done) ?? 0;

    return (
        <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full overflow-hidden">
                {/* Header */}
                <div className="bg-gradient-to-r from-blue-600 to-indigo-600 p-8 text-white">
                    <div className="flex items-center gap-3 mb-2">
                        <Sparkles size={28} />
                        <h1 className="text-2xl font-bold">Welcome to PrescriptoAI</h1>
                    </div>
                    <p className="opacity-90">
                        Let's set up your financial intelligence in 3 quick steps
                    </p>
                    <div className="flex gap-2 mt-4">
                        {[0, 1, 2].map(i => (
                            <div
                                key={i}
                                className={`h-1 flex-1 rounded ${i < status?.completed ? 'bg-white' :
                                        i === status?.completed ? 'bg-white/60' : 'bg-white/30'
                                    }`}
                            />
                        ))}
                    </div>
                    <p className="text-sm mt-2 opacity-80">
                        {status?.completed || 0} of 3 steps complete
                    </p>
                </div>

                {/* Steps */}
                <div className="p-6 space-y-4">
                    {steps.map((step, index) => {
                        const stepStatus = status?.steps?.find(s => s.key === step.key);
                        const isDone = stepStatus?.done;
                        const isCurrent = index === currentStepIndex;

                        return (
                            <div
                                key={step.key}
                                className={`rounded-xl border-2 p-4 transition ${isDone ? 'border-green-200 bg-green-50' :
                                        isCurrent ? 'border-blue-300 bg-blue-50' :
                                            'border-slate-200 bg-slate-50 opacity-60'
                                    }`}
                            >
                                <div className="flex items-center gap-4">
                                    <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${isDone ? 'bg-green-500' :
                                            isCurrent ? 'bg-blue-500' : 'bg-slate-300'
                                        }`}>
                                        {isDone ? (
                                            <CheckCircle className="text-white" size={24} />
                                        ) : (
                                            <step.icon className="text-white" size={24} />
                                        )}
                                    </div>

                                    <div className="flex-1">
                                        <h3 className={`font-bold ${isDone ? 'text-green-700' : 'text-slate-800'}`}>
                                            {step.title}
                                        </h3>
                                        <p className="text-sm text-slate-500">
                                            {step.description}
                                        </p>
                                    </div>

                                    {isDone ? (
                                        <span className="text-green-600 font-medium text-sm">
                                            Complete ✓
                                        </span>
                                    ) : isCurrent ? (
                                        <button
                                            onClick={step.action}
                                            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium flex items-center gap-2 transition"
                                        >
                                            {step.actionLabel}
                                            <ArrowRight size={16} />
                                        </button>
                                    ) : null}
                                </div>
                            </div>
                        );
                    })}
                </div>

                {/* Footer */}
                <div className="px-6 pb-6">
                    <button
                        onClick={skipOnboarding}
                        className="w-full text-slate-400 hover:text-slate-600 py-2 text-sm transition"
                    >
                        Skip for now — I'll set this up later
                    </button>
                </div>
            </div>
        </div>
    );
}


/**
 * OnboardingBanner - Shows at top of dashboard if not complete
 */
export function OnboardingBanner() {
    const [status, setStatus] = useState(null);
    const navigate = useNavigate();

    const token = localStorage.getItem('prescripto_token');

    useEffect(() => {
        fetch(`${API_URL}/onboarding/status`, {
            headers: { 'Authorization': `Bearer ${token}` }
        })
            .then(res => res.ok ? res.json() : null)
            .then(data => setStatus(data))
            .catch(() => { });
    }, []);

    if (!status || status.is_complete) return null;

    return (
        <div className="bg-gradient-to-r from-amber-50 to-orange-50 border border-amber-200 rounded-xl p-4 mb-6">
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-amber-100 rounded-xl flex items-center justify-center">
                        <Sparkles className="text-amber-600" size={20} />
                    </div>
                    <div>
                        <p className="font-medium text-amber-800">
                            Complete your setup ({status.completed}/3 steps done)
                        </p>
                        <p className="text-sm text-amber-600">
                            Finish onboarding to unlock all features
                        </p>
                    </div>
                </div>
                <button
                    onClick={() => navigate('/onboarding')}
                    className="bg-amber-500 hover:bg-amber-600 text-white px-4 py-2 rounded-lg font-medium flex items-center gap-2 transition"
                >
                    Continue Setup
                    <ArrowRight size={16} />
                </button>
            </div>
        </div>
    );
}
