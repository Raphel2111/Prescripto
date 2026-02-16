import { useState, useEffect } from 'react';
import {
    AlertOctagon, AlertTriangle, Info, CheckCircle,
    X, ChevronRight, Activity, TrendingUp
} from 'lucide-react';
import { toast } from 'sonner';

/**
 * AnomalyAlerts - Detect & Resolve Financial/Inventory Issues
 * Dashboard widget for Sprint 18 (Anomaly Detection)
 */
export default function AnomalyAlerts({ compact = false }) {
    const [anomalies, setAnomalies] = useState([]);
    const [loading, setLoading] = useState(true);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    useEffect(() => {
        fetchAnomalies();
    }, []);

    const fetchAnomalies = async () => {
        try {
            // First trigger detection
            await fetch(`${import.meta.env.VITE_API_URL}/anomalies/detect`, {
                method: 'POST', headers
            });

            // Then fetch list
            const res = await fetch(`${import.meta.env.VITE_API_URL}/anomalies`, { headers });
            if (res.ok) {
                setAnomalies(await res.json());
            }
        } catch (e) {
            console.error('Anomaly fetch error:', e);
        } finally {
            setLoading(false);
        }
    };

    const resolveAnomaly = async (id, type) => {
        try {
            const res = await fetch(`${import.meta.env.VITE_API_URL}/anomalies/${id}/resolve`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ resolution_type: type })
            });

            if (res.ok) {
                setAnomalies(prev => prev.filter(a => a.id !== id));
                toast.success('Alert resolved');
            }
        } catch (e) {
            toast.error('Failed to resolve alert');
        }
    };

    if (loading) return null; // Don't show if loading or empty initially
    if (anomalies.length === 0) return null; // Clean dashboard if healthy

    return (
        <div className="bg-red-50 border border-red-100 rounded-xl overflow-hidden mb-6">
            <div className="px-4 py-3 bg-red-100/50 border-b border-red-200 flex justify-between items-center">
                <div className="flex items-center gap-2">
                    <Activity className="text-red-600" size={20} />
                    <h3 className="font-bold text-red-900">
                        Anomaly Detected ({anomalies.length})
                    </h3>
                </div>
                {!compact && (
                    <span className="text-xs font-medium text-red-700 bg-red-200 px-2 py-1 rounded">
                        Action Required
                    </span>
                )}
            </div>

            <div className="divide-y divide-red-200/50">
                {anomalies.map(anomaly => (
                    <div key={anomaly.id} className="p-4 hover:bg-red-50/50 transition flex items-start gap-3">
                        <div className={`mt-0.5 p-1.5 rounded-lg ${anomaly.severity === 'critical' ? 'bg-red-200 text-red-700' :
                                anomaly.severity === 'high' ? 'bg-orange-200 text-orange-700' :
                                    'bg-yellow-200 text-yellow-700'
                            }`}>
                            {anomaly.severity === 'critical' ? <AlertOctagon size={18} /> :
                                anomaly.severity === 'high' ? <AlertTriangle size={18} /> :
                                    <Info size={18} />
                            }
                        </div>

                        <div className="flex-1">
                            <h4 className="font-bold text-slate-800 text-sm">{anomaly.description}</h4>
                            <p className="text-xs text-slate-500 mt-0.5 flex items-center gap-2">
                                <span className="capitalize bg-white border px-1.5 rounded">{anomaly.domain}</span>
                                <span>Detected: {new Date(anomaly.created_at).toLocaleTimeString()}</span>
                                {anomaly.score > 0 && (
                                    <span title="Z-Score / Confidence">Score: {anomaly.score.toFixed(1)}</span>
                                )}
                            </p>
                        </div>

                        <div className="flex items-center gap-2">
                            <button
                                onClick={() => resolveAnomaly(anomaly.id, 'false_positive')}
                                className="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition"
                                title="Mark as False Positive"
                            >
                                <X size={16} />
                            </button>
                            <button
                                onClick={() => resolveAnomaly(anomaly.id, 'fixed')}
                                className="px-3 py-1.5 bg-white border border-red-200 text-red-700 text-xs font-bold rounded-lg hover:bg-red-50 transition shadow-sm flex items-center gap-1"
                            >
                                <CheckCircle size={14} /> Resolve
                            </button>
                        </div>
                    </div>
                ))}
            </div>

            {!compact && anomalies.length > 3 && (
                <div className="p-2 text-center bg-red-100/30 border-t border-red-200">
                    <button className="text-xs font-bold text-red-700 hover:text-red-900">
                        View All Anomalies
                    </button>
                </div>
            )}
        </div>
    );
}
