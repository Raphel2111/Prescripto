import { useState, useEffect } from 'react';
import {
    Smartphone, Bell, BellOff, AlertTriangle, Trophy, TrendingDown,
    Check, X, Trash2, Settings, Moon, RefreshCw, ChevronRight, Lock
} from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';
import { useNavigate } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * MobileAlertsPanel - Mobile SDK management for Fintech users
 * Features: Device registration, alert list, preferences
 */
export default function MobileAlertsPanel() {
    const [devices, setDevices] = useState([]);
    const [alerts, setAlerts] = useState([]);
    const [unreadCount, setUnreadCount] = useState(0);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('alerts');

    const { plan } = usePlan();
    const navigate = useNavigate();
    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    const isFintechPlan = plan?.plan === 'fintech' || plan?.is_trial;

    useEffect(() => {
        if (isFintechPlan) {
            fetchData();
        } else {
            setLoading(false);
        }
    }, [isFintechPlan]);

    const fetchData = async () => {
        try {
            const [devicesRes, alertsRes, countRes] = await Promise.all([
                fetch(`${API_URL}/mobile/devices`, { headers }),
                fetch(`${API_URL}/mobile/alerts?include_read=true`, { headers }),
                fetch(`${API_URL}/mobile/alerts/count`, { headers })
            ]);

            if (devicesRes.ok) setDevices(await devicesRes.json());
            if (alertsRes.ok) setAlerts(await alertsRes.json());
            if (countRes.ok) {
                const data = await countRes.json();
                setUnreadCount(data.count);
            }
        } catch (e) {
            console.error('Mobile SDK error:', e);
        } finally {
            setLoading(false);
        }
    };

    const acknowledgeAlert = async (alertId) => {
        try {
            const res = await fetch(`${API_URL}/mobile/alerts/${alertId}/acknowledge`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                setAlerts(prev => prev.map(a =>
                    a.id === alertId ? { ...a, is_read: true } : a
                ));
                setUnreadCount(prev => Math.max(0, prev - 1));
            }
        } catch (e) {
            toast.error('Failed to acknowledge alert');
        }
    };

    const acknowledgeAll = async () => {
        try {
            const res = await fetch(`${API_URL}/mobile/alerts/acknowledge-all`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                setAlerts(prev => prev.map(a => ({ ...a, is_read: true })));
                setUnreadCount(0);
                toast.success('All alerts marked as read');
            }
        } catch (e) {
            toast.error('Failed to acknowledge alerts');
        }
    };

    const removeDevice = async (deviceId) => {
        if (!confirm('Remove this device?')) return;
        try {
            const res = await fetch(`${API_URL}/mobile/devices/${deviceId}`, {
                method: 'DELETE',
                headers
            });
            if (res.ok) {
                setDevices(prev => prev.filter(d => d.id !== deviceId));
                toast.success('Device removed');
            }
        } catch (e) {
            toast.error('Failed to remove device');
        }
    };

    const checkAlerts = async () => {
        try {
            const res = await fetch(`${API_URL}/mobile/check-alerts`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                const data = await res.json();
                if (data.alerts?.length > 0) {
                    toast.success(`${data.alerts.length} new alerts created`);
                    fetchData();
                } else {
                    toast.info('No new alerts');
                }
            }
        } catch (e) {
            toast.error('Failed to check alerts');
        }
    };

    // Locked state for non-Fintech plans
    if (!isFintechPlan) {
        return (
            <div className="bg-gradient-to-br from-slate-50 to-purple-50 rounded-xl border-2 border-dashed border-purple-200 p-8">
                <div className="text-center max-w-md mx-auto">
                    <div className="w-16 h-16 bg-purple-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                        <Lock className="text-purple-600" size={32} />
                    </div>
                    <h3 className="text-xl font-bold text-slate-800 mb-2">
                        Mobile Push Alerts
                    </h3>
                    <p className="text-slate-600 mb-4">
                        Recibe alertas críticas en tiempo real en tu dispositivo móvil.
                    </p>
                    <p className="text-sm text-slate-500 mb-6">
                        APNs (iOS) • FCM (Android) • Quiet Hours • Badge alerts
                    </p>
                    <button
                        onClick={() => navigate('/upgrade')}
                        className="bg-purple-600 hover:bg-purple-700 text-white px-6 py-3 rounded-xl font-medium transition"
                    >
                        Upgrade to Fintech Plan
                    </button>
                </div>
            </div>
        );
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center py-12">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-600"></div>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Header with unread count */}
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-gradient-to-br from-purple-500 to-pink-600 rounded-xl flex items-center justify-center">
                        <Bell className="text-white" size={24} />
                    </div>
                    <div>
                        <h2 className="text-xl font-bold text-slate-800">Mobile Alerts</h2>
                        <p className="text-sm text-slate-500">
                            {unreadCount} unread • {devices.length} devices
                        </p>
                    </div>
                </div>
                <div className="flex gap-2">
                    <button
                        onClick={checkAlerts}
                        className="bg-slate-100 hover:bg-slate-200 text-slate-700 px-4 py-2 rounded-lg text-sm flex items-center gap-2 transition"
                    >
                        <RefreshCw size={16} /> Check Now
                    </button>
                    {unreadCount > 0 && (
                        <button
                            onClick={acknowledgeAll}
                            className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-lg text-sm flex items-center gap-2 transition"
                        >
                            <Check size={16} /> Mark All Read
                        </button>
                    )}
                </div>
            </div>

            {/* Tab Navigation */}
            <div className="flex gap-2 border-b">
                {[
                    { key: 'alerts', label: 'Alerts', icon: Bell },
                    { key: 'devices', label: 'Devices', icon: Smartphone }
                ].map(tab => (
                    <button
                        key={tab.key}
                        onClick={() => setActiveTab(tab.key)}
                        className={`flex items-center gap-2 px-4 py-2 font-medium border-b-2 -mb-[2px] transition ${activeTab === tab.key
                                ? 'border-purple-600 text-purple-600'
                                : 'border-transparent text-slate-500 hover:text-slate-700'
                            }`}
                    >
                        <tab.icon size={16} /> {tab.label}
                    </button>
                ))}
            </div>

            {/* Alerts Tab */}
            {activeTab === 'alerts' && (
                <div className="space-y-3">
                    {alerts.length === 0 ? (
                        <div className="text-center py-12 text-slate-500">
                            <Bell className="mx-auto mb-2 text-slate-300" size={40} />
                            <p>No alerts yet</p>
                            <p className="text-sm">Alerts will appear when critical events occur</p>
                        </div>
                    ) : (
                        alerts.map(alert => (
                            <AlertCard
                                key={alert.id}
                                alert={alert}
                                onAcknowledge={() => acknowledgeAlert(alert.id)}
                            />
                        ))
                    )}
                </div>
            )}

            {/* Devices Tab */}
            {activeTab === 'devices' && (
                <div className="space-y-4">
                    {devices.length === 0 ? (
                        <div className="text-center py-12 text-slate-500">
                            <Smartphone className="mx-auto mb-2 text-slate-300" size={40} />
                            <p>No devices registered</p>
                            <p className="text-sm">Install the mobile app to receive push notifications</p>
                        </div>
                    ) : (
                        devices.map(device => (
                            <DeviceCard
                                key={device.id}
                                device={device}
                                onRemove={() => removeDevice(device.id)}
                                headers={headers}
                            />
                        ))
                    )}

                    {/* SDK Installation Guide */}
                    <div className="bg-slate-50 rounded-xl p-6 border-2 border-dashed border-slate-200">
                        <h3 className="font-bold text-slate-800 mb-2">📱 Install Mobile SDK</h3>
                        <p className="text-sm text-slate-600 mb-4">
                            Add push notifications to your mobile app:
                        </p>
                        <div className="bg-slate-800 rounded-lg p-4 font-mono text-sm text-emerald-400">
                            <p>npm install @prescripto/mobile-sdk</p>
                        </div>
                        <p className="text-xs text-slate-500 mt-2">
                            Supports React Native, Expo, iOS (Swift), Android (Kotlin)
                        </p>
                    </div>
                </div>
            )}
        </div>
    );
}


// ============================================
// ALERT CARD
// ============================================

function AlertCard({ alert, onAcknowledge }) {
    const icons = {
        runway_critical: { icon: AlertTriangle, color: 'text-red-500', bg: 'bg-red-50' },
        po_unsafe: { icon: AlertTriangle, color: 'text-orange-500', bg: 'bg-orange-50' },
        risk_high: { icon: TrendingDown, color: 'text-amber-500', bg: 'bg-amber-50' },
        risk_critical: { icon: AlertTriangle, color: 'text-red-600', bg: 'bg-red-100' },
        badge_unlocked: { icon: Trophy, color: 'text-amber-500', bg: 'bg-amber-50' },
        health_improved: { icon: Check, color: 'text-emerald-500', bg: 'bg-emerald-50' }
    };

    const config = icons[alert.type] || { icon: Bell, color: 'text-slate-500', bg: 'bg-slate-50' };
    const Icon = config.icon;

    return (
        <div className={`flex items-start gap-4 p-4 rounded-xl border-2 transition ${alert.is_read
                ? 'border-slate-100 bg-slate-50/50 opacity-60'
                : 'border-slate-200 bg-white'
            }`}>
            <div className={`w-10 h-10 rounded-lg ${config.bg} flex items-center justify-center flex-shrink-0`}>
                <Icon className={config.color} size={20} />
            </div>

            <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                    <p className="font-bold text-slate-800">{alert.title}</p>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${alert.priority === 'critical' ? 'bg-red-100 text-red-700' :
                            alert.priority === 'high' ? 'bg-orange-100 text-orange-700' :
                                'bg-slate-100 text-slate-600'
                        }`}>
                        {alert.priority}
                    </span>
                </div>
                <p className="text-sm text-slate-600">{alert.body}</p>
                <p className="text-xs text-slate-400 mt-1">
                    {new Date(alert.created_at).toLocaleString()}
                </p>
            </div>

            {!alert.is_read && (
                <button
                    onClick={onAcknowledge}
                    className="p-2 text-slate-400 hover:text-purple-600 transition"
                    title="Mark as read"
                >
                    <Check size={18} />
                </button>
            )}
        </div>
    );
}


// ============================================
// DEVICE CARD
// ============================================

function DeviceCard({ device, onRemove, headers }) {
    const [showPrefs, setShowPrefs] = useState(false);
    const [prefs, setPrefs] = useState({
        alerts_enabled: device.alerts_enabled,
        critical_only: device.critical_only
    });

    const updatePrefs = async (newPrefs) => {
        try {
            const res = await fetch(`${API_URL}/mobile/devices/${device.id}/preferences`, {
                method: 'PUT',
                headers,
                body: JSON.stringify(newPrefs)
            });
            if (res.ok) {
                setPrefs(newPrefs);
                toast.success('Preferences updated');
            }
        } catch (e) {
            toast.error('Failed to update preferences');
        }
    };

    return (
        <div className="bg-white rounded-xl border-2 border-slate-100 p-4">
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                    <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${device.platform === 'ios' ? 'bg-slate-100' :
                            device.platform === 'android' ? 'bg-emerald-100' : 'bg-blue-100'
                        }`}>
                        <Smartphone className={
                            device.platform === 'ios' ? 'text-slate-600' :
                                device.platform === 'android' ? 'text-emerald-600' : 'text-blue-600'
                        } size={24} />
                    </div>
                    <div>
                        <p className="font-bold text-slate-800">
                            {device.device_name || `${device.platform} Device`}
                        </p>
                        <p className="text-sm text-slate-500 capitalize">{device.platform}</p>
                    </div>
                </div>

                <div className="flex items-center gap-2">
                    {prefs.alerts_enabled ? (
                        <Bell className="text-purple-500" size={18} />
                    ) : (
                        <BellOff className="text-slate-400" size={18} />
                    )}
                    <button
                        onClick={() => setShowPrefs(!showPrefs)}
                        className="p-2 text-slate-400 hover:text-slate-600 transition"
                    >
                        <Settings size={18} />
                    </button>
                    <button
                        onClick={onRemove}
                        className="p-2 text-slate-400 hover:text-red-500 transition"
                    >
                        <Trash2 size={18} />
                    </button>
                </div>
            </div>

            {showPrefs && (
                <div className="mt-4 pt-4 border-t space-y-3">
                    <label className="flex items-center justify-between cursor-pointer">
                        <span className="text-sm text-slate-700">Enable Alerts</span>
                        <input
                            type="checkbox"
                            checked={prefs.alerts_enabled}
                            onChange={(e) => updatePrefs({ ...prefs, alerts_enabled: e.target.checked })}
                            className="w-5 h-5 accent-purple-600"
                        />
                    </label>
                    <label className="flex items-center justify-between cursor-pointer">
                        <span className="text-sm text-slate-700">Critical Only</span>
                        <input
                            type="checkbox"
                            checked={prefs.critical_only}
                            onChange={(e) => updatePrefs({ ...prefs, critical_only: e.target.checked })}
                            className="w-5 h-5 accent-purple-600"
                        />
                    </label>
                    <p className="text-xs text-slate-500">
                        Last seen: {device.last_seen ? new Date(device.last_seen).toLocaleString() : 'Never'}
                    </p>
                </div>
            )}
        </div>
    );
}
