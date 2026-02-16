import { useState, useEffect } from 'react';
import { Bell, AlertTriangle, CheckCircle, X, Wallet } from 'lucide-react';
import { Link } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * CashflowAlerts - Proactive financial warning system
 * Shows alerts when cashflow is at risk
 */
export default function CashflowAlerts({ onDismiss }) {
    const [alerts, setAlerts] = useState([]);
    const [loading, setLoading] = useState(true);
    const [dismissed, setDismissed] = useState(
        JSON.parse(localStorage.getItem('dismissed_cashflow_alerts') || '[]')
    );

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}` };

    useEffect(() => {
        const checkAlerts = async () => {
            try {
                const res = await fetch(`${API_URL}/cashflow/status`, { headers });
                if (!res.ok) return;

                const status = await res.json();
                if (!status.is_configured) return;

                const newAlerts = [];
                const today = new Date().toISOString().split('T')[0];

                // Alert 1: Critical runway
                if (status.runway_days < 14) {
                    newAlerts.push({
                        id: `runway-critical-${today}`,
                        type: 'CRITICAL',
                        icon: AlertTriangle,
                        title: 'Critical Cash Runway',
                        message: `Only ${status.runway_days} days of runway remaining at current burn rate.`,
                        action: { label: 'Review Cashflow', href: '/cashflow' }
                    });
                } else if (status.runway_days < 30) {
                    newAlerts.push({
                        id: `runway-warning-${today}`,
                        type: 'WARNING',
                        icon: AlertTriangle,
                        title: 'Low Cash Runway',
                        message: `${status.runway_days} days of runway remaining. Consider reducing expenses or increasing revenue.`,
                        action: { label: 'View Projection', href: '/cashflow' }
                    });
                }

                // Alert 2: High risk level
                if (status.risk_level === 'CRITICAL' || status.risk_level === 'HIGH') {
                    newAlerts.push({
                        id: `risk-${status.risk_level.toLowerCase()}-${today}`,
                        type: status.risk_level === 'CRITICAL' ? 'CRITICAL' : 'WARNING',
                        icon: AlertTriangle,
                        title: `${status.risk_level} Financial Risk`,
                        message: `Your current financial position indicates ${status.risk_level.toLowerCase()} risk. Review your cashflow.`,
                        action: { label: 'Take Action', href: '/cashflow' }
                    });
                }

                // Alert 3: Low max safe purchase
                if (status.max_safe_purchase < 1000) {
                    newAlerts.push({
                        id: `max-safe-low-${today}`,
                        type: 'WARNING',
                        icon: Wallet,
                        title: 'Limited Purchase Capacity',
                        message: `Max safe purchase is only €${status.max_safe_purchase.toLocaleString()}. Large orders may put you at risk.`,
                        action: { label: 'View Details', href: '/cashflow' }
                    });
                }

                // Filter out dismissed alerts
                const activeAlerts = newAlerts.filter(a => !dismissed.includes(a.id));
                setAlerts(activeAlerts);

            } catch (e) {
                console.error('Cashflow alerts error:', e);
            } finally {
                setLoading(false);
            }
        };

        checkAlerts();
    }, [dismissed]);

    const dismissAlert = (alertId) => {
        const newDismissed = [...dismissed, alertId];
        setDismissed(newDismissed);
        localStorage.setItem('dismissed_cashflow_alerts', JSON.stringify(newDismissed));
    };

    if (loading || alerts.length === 0) return null;

    const getAlertStyles = (type) => ({
        CRITICAL: {
            bg: 'bg-red-50',
            border: 'border-red-200',
            icon: 'text-red-600 bg-red-100',
            text: 'text-red-800'
        },
        WARNING: {
            bg: 'bg-amber-50',
            border: 'border-amber-200',
            icon: 'text-amber-600 bg-amber-100',
            text: 'text-amber-800'
        },
        INFO: {
            bg: 'bg-blue-50',
            border: 'border-blue-200',
            icon: 'text-blue-600 bg-blue-100',
            text: 'text-blue-800'
        }
    })[type] || { bg: 'bg-slate-50', border: 'border-slate-200', icon: 'text-slate-600', text: 'text-slate-800' };

    return (
        <div className="space-y-3 mb-6">
            {alerts.map(alert => {
                const styles = getAlertStyles(alert.type);
                const Icon = alert.icon;

                return (
                    <div
                        key={alert.id}
                        className={`${styles.bg} ${styles.border} border rounded-xl p-4 flex items-start gap-4 animate-in slide-in-from-top-2`}
                    >
                        <div className={`p-2 rounded-full ${styles.icon}`}>
                            <Icon size={20} />
                        </div>
                        <div className="flex-1">
                            <h4 className={`font-bold ${styles.text}`}>{alert.title}</h4>
                            <p className={`text-sm ${styles.text} opacity-80`}>{alert.message}</p>
                            {alert.action && (
                                <Link
                                    to={alert.action.href}
                                    className={`inline-block mt-2 text-sm font-medium ${styles.text} hover:underline`}
                                >
                                    {alert.action.label} →
                                </Link>
                            )}
                        </div>
                        <button
                            onClick={() => dismissAlert(alert.id)}
                            className="p-1 hover:bg-white/50 rounded transition"
                            title="Dismiss"
                        >
                            <X size={18} className="text-slate-400" />
                        </button>
                    </div>
                );
            })}
        </div>
    );
}
