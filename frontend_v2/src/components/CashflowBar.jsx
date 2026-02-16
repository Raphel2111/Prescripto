import { useState, useEffect } from 'react';
import { DollarSign, Calendar, Shield, AlertTriangle, ChevronRight } from 'lucide-react';
import { Link } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * CashflowBar - Sticky financial status bar for dashboard
 * Shows: Bank Balance | Runway | Max Safe Purchase | Risk Level
 */
export default function CashflowBar() {
    const [status, setStatus] = useState(null);
    const [loading, setLoading] = useState(true);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}` };

    useEffect(() => {
        const fetchStatus = async () => {
            try {
                const res = await fetch(`${API_URL}/cashflow/status`, { headers });
                if (res.ok) {
                    setStatus(await res.json());
                }
            } catch (e) {
                console.error('CashflowBar error:', e);
            } finally {
                setLoading(false);
            }
        };
        fetchStatus();
    }, []);

    if (loading) {
        return (
            <div className="bg-gradient-to-r from-slate-800 to-slate-900 text-white px-6 py-3 rounded-xl mb-6 animate-pulse">
                <div className="flex items-center justify-between">
                    <div className="h-4 bg-slate-700 rounded w-32"></div>
                    <div className="h-4 bg-slate-700 rounded w-24"></div>
                    <div className="h-4 bg-slate-700 rounded w-28"></div>
                    <div className="h-4 bg-slate-700 rounded w-20"></div>
                </div>
            </div>
        );
    }

    if (!status?.is_configured) {
        return (
            <Link to="/cashflow" className="block bg-gradient-to-r from-amber-500 to-orange-500 text-white px-6 py-3 rounded-xl mb-6 hover:from-amber-600 hover:to-orange-600 transition-all">
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <AlertTriangle size={20} />
                        <span className="font-medium">Configure your financial settings to see cashflow intelligence</span>
                    </div>
                    <ChevronRight size={20} />
                </div>
            </Link>
        );
    }

    const riskColors = {
        LOW: 'bg-green-500',
        MEDIUM: 'bg-yellow-500',
        HIGH: 'bg-orange-500',
        CRITICAL: 'bg-red-500'
    };

    return (
        <div className="bg-gradient-to-r from-slate-800 to-slate-900 text-white px-6 py-3 rounded-xl mb-6 shadow-lg">
            <div className="flex items-center justify-between flex-wrap gap-4">
                {/* Bank Balance */}
                <div className="flex items-center gap-3">
                    <div className="p-1.5 bg-blue-500/20 rounded-lg">
                        <DollarSign size={18} className="text-blue-400" />
                    </div>
                    <div>
                        <p className="text-xs text-slate-400 uppercase tracking-wider">Bank Balance</p>
                        <p className="font-bold text-lg">€{status.bank_balance?.toLocaleString()}</p>
                    </div>
                </div>

                {/* Divider */}
                <div className="w-px h-10 bg-slate-700 hidden md:block"></div>

                {/* Runway */}
                <div className="flex items-center gap-3">
                    <div className="p-1.5 bg-purple-500/20 rounded-lg">
                        <Calendar size={18} className="text-purple-400" />
                    </div>
                    <div>
                        <p className="text-xs text-slate-400 uppercase tracking-wider">Runway</p>
                        <p className="font-bold text-lg">{status.runway_days > 365 ? '∞' : status.runway_days} days</p>
                    </div>
                </div>

                {/* Divider */}
                <div className="w-px h-10 bg-slate-700 hidden md:block"></div>

                {/* Max Safe Purchase */}
                <div className="flex items-center gap-3">
                    <div className="p-1.5 bg-green-500/20 rounded-lg">
                        <Shield size={18} className="text-green-400" />
                    </div>
                    <div>
                        <p className="text-xs text-slate-400 uppercase tracking-wider">Max Safe</p>
                        <p className="font-bold text-lg">€{status.max_safe_purchase?.toLocaleString()}</p>
                    </div>
                </div>

                {/* Divider */}
                <div className="w-px h-10 bg-slate-700 hidden md:block"></div>

                {/* Risk Level */}
                <div className="flex items-center gap-3">
                    <div className={`px-3 py-1.5 rounded-full font-bold text-sm ${riskColors[status.risk_level]}`}>
                        {status.risk_level}
                    </div>
                </div>

                {/* Link to full page */}
                <Link to="/cashflow" className="flex items-center gap-1 text-sm text-blue-400 hover:text-blue-300 transition">
                    Details <ChevronRight size={16} />
                </Link>
            </div>
        </div>
    );
}
