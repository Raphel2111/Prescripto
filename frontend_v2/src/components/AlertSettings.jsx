import { useState, useEffect } from 'react';
import { Bell, Mail, Clock, AlertTriangle, CheckCircle, Save, Send, Server, RefreshCw } from 'lucide-react';
import { toast } from 'sonner';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * AlertSettings - Configure email notifications and alert thresholds
 */
export default function AlertSettings() {
    const [config, setConfig] = useState({
        email_enabled: true,
        email_address: '',
        critical_runway_days: 14,
        warning_runway_days: 30,
        daily_digest: false,
        weekly_summary: true,
        instant_critical: true
    });
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [testSent, setTestSent] = useState(false);
    const [emailStatus, setEmailStatus] = useState(null);
    const [sendingWeekly, setSendingWeekly] = useState(false);
    const [schedulerStatus, setSchedulerStatus] = useState(null);
    const [emailMetrics, setEmailMetrics] = useState(null);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    useEffect(() => {
        const fetchConfig = async () => {
            try {
                const [configRes, statusRes, schedulerRes, metricsRes] = await Promise.all([
                    fetch(`${API_URL}/alerts/config`, { headers }),
                    fetch(`${API_URL}/email/status`, { headers }),
                    fetch(`${API_URL}/scheduler/status`, { headers }),
                    fetch(`${API_URL}/email/metrics?days=30`, { headers })
                ]);

                if (configRes.ok) {
                    const data = await configRes.json();
                    if (data.is_configured) {
                        setConfig(data);
                    }
                }
                if (statusRes.ok) {
                    setEmailStatus(await statusRes.json());
                }
                if (schedulerRes.ok) {
                    setSchedulerStatus(await schedulerRes.json());
                }
                if (metricsRes.ok) {
                    setEmailMetrics(await metricsRes.json());
                }
            } catch (e) {
                console.error('AlertSettings error:', e);
            } finally {
                setLoading(false);
            }
        };
        fetchConfig();
    }, []);

    const saveConfig = async () => {
        setSaving(true);
        try {
            const res = await fetch(`${API_URL}/alerts/config`, {
                method: 'POST',
                headers,
                body: JSON.stringify(config)
            });
            if (res.ok) {
                toast.success('Alert settings saved!');
            } else {
                toast.error('Failed to save settings');
            }
        } catch (e) {
            toast.error('Error saving settings');
        } finally {
            setSaving(false);
        }
    };

    const sendTestEmail = async () => {
        if (!config.email_address) return;

        setTestSent(true);
        try {
            const res = await fetch(`${API_URL}/email/test`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ email: config.email_address })
            });
            const result = await res.json();

            if (result.success) {
                toast.success(`Test email sent to ${config.email_address}`);
            } else {
                toast.error(result.error || 'Failed to send test email');
            }
        } catch (e) {
            toast.error('Error sending test email');
        } finally {
            setTimeout(() => setTestSent(false), 3000);
        }
    };

    const sendWeeklySummary = async () => {
        setSendingWeekly(true);
        try {
            const res = await fetch(`${API_URL}/email/send-weekly-summary`, {
                method: 'POST',
                headers
            });
            const result = await res.json();

            if (result.sent) {
                toast.success('Weekly summary sent!');
            } else {
                toast.info(result.reason || 'Summary not sent');
            }
        } catch (e) {
            toast.error('Error sending summary');
        } finally {
            setSendingWeekly(false);
        }
    };

    if (loading) {
        return (
            <div className="bg-white rounded-xl border p-6 animate-pulse">
                <div className="h-6 bg-slate-200 rounded w-1/3 mb-4"></div>
                <div className="space-y-3">
                    {[1, 2, 3, 4].map(i => <div key={i} className="h-12 bg-slate-100 rounded"></div>)}
                </div>
            </div>
        );
    }

    return (
        <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
            <div className="bg-gradient-to-r from-amber-50 to-orange-50 p-4 border-b">
                <h3 className="font-bold text-slate-800 flex items-center gap-2">
                    <Bell size={18} className="text-amber-600" />
                    Alert & Notification Settings
                </h3>
                <p className="text-sm text-slate-500 mt-1">Configure how and when you receive financial alerts</p>
            </div>

            <div className="p-4 space-y-6">
                {/* Email Settings */}
                <div>
                    <h4 className="font-medium text-slate-700 mb-3 flex items-center gap-2">
                        <Mail size={16} /> Email Notifications
                    </h4>

                    <div className="space-y-3">
                        <label className="flex items-center justify-between">
                            <span className="text-sm text-slate-600">Enable email alerts</span>
                            <input
                                type="checkbox"
                                checked={config.email_enabled}
                                onChange={e => setConfig({ ...config, email_enabled: e.target.checked })}
                                className="w-5 h-5 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                            />
                        </label>

                        {config.email_enabled && (
                            <div className="flex gap-2">
                                <input
                                    type="email"
                                    value={config.email_address || ''}
                                    onChange={e => setConfig({ ...config, email_address: e.target.value })}
                                    placeholder="your@email.com"
                                    className="flex-1 px-3 py-2 border rounded-lg focus:ring-2 focus:ring-indigo-500 focus:outline-none"
                                />
                                <button
                                    onClick={sendTestEmail}
                                    disabled={!config.email_address || testSent}
                                    className="px-3 py-2 bg-slate-100 hover:bg-slate-200 rounded-lg text-sm font-medium text-slate-600 flex items-center gap-1 disabled:opacity-50"
                                >
                                    <Send size={14} /> {testSent ? 'Sent!' : 'Test'}
                                </button>
                            </div>
                        )}
                    </div>
                </div>

                {/* Alert Thresholds */}
                <div>
                    <h4 className="font-medium text-slate-700 mb-3 flex items-center gap-2">
                        <AlertTriangle size={16} /> Alert Thresholds
                    </h4>

                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm text-slate-600 mb-1">Critical Runway (days)</label>
                            <input
                                type="number"
                                value={config.critical_runway_days}
                                onChange={e => setConfig({ ...config, critical_runway_days: parseInt(e.target.value) || 14 })}
                                className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-red-500 focus:outline-none"
                                min="1"
                                max="30"
                            />
                            <p className="text-xs text-slate-400 mt-1">Triggers critical alerts</p>
                        </div>
                        <div>
                            <label className="block text-sm text-slate-600 mb-1">Warning Runway (days)</label>
                            <input
                                type="number"
                                value={config.warning_runway_days}
                                onChange={e => setConfig({ ...config, warning_runway_days: parseInt(e.target.value) || 30 })}
                                className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-yellow-500 focus:outline-none"
                                min="7"
                                max="90"
                            />
                            <p className="text-xs text-slate-400 mt-1">Triggers warning alerts</p>
                        </div>
                    </div>
                </div>

                {/* Notification Frequency */}
                <div>
                    <h4 className="font-medium text-slate-700 mb-3 flex items-center gap-2">
                        <Clock size={16} /> Notification Frequency
                    </h4>

                    <div className="space-y-3">
                        <label className="flex items-center justify-between p-3 bg-red-50 rounded-lg border border-red-100">
                            <div>
                                <span className="text-sm font-medium text-red-800">Instant Critical Alerts</span>
                                <p className="text-xs text-red-600">Immediate notification for critical issues</p>
                            </div>
                            <input
                                type="checkbox"
                                checked={config.instant_critical}
                                onChange={e => setConfig({ ...config, instant_critical: e.target.checked })}
                                className="w-5 h-5 rounded border-red-300 text-red-600 focus:ring-red-500"
                            />
                        </label>

                        <label className="flex items-center justify-between p-3 bg-slate-50 rounded-lg border">
                            <div>
                                <span className="text-sm font-medium text-slate-800">Daily Digest</span>
                                <p className="text-xs text-slate-500">Summary of daily activity and alerts</p>
                            </div>
                            <input
                                type="checkbox"
                                checked={config.daily_digest}
                                onChange={e => setConfig({ ...config, daily_digest: e.target.checked })}
                                className="w-5 h-5 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                            />
                        </label>

                        <label className="flex items-center justify-between p-3 bg-slate-50 rounded-lg border">
                            <div>
                                <span className="text-sm font-medium text-slate-800">Weekly Summary</span>
                                <p className="text-xs text-slate-500">Cashflow overview and pending actions</p>
                            </div>
                            <input
                                type="checkbox"
                                checked={config.weekly_summary}
                                onChange={e => setConfig({ ...config, weekly_summary: e.target.checked })}
                                className="w-5 h-5 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                            />
                        </label>
                    </div>
                </div>

                {/* Email Service Status */}
                {emailStatus && (
                    <div className="bg-slate-50 rounded-lg p-4 border">
                        <h4 className="font-medium text-slate-700 mb-2 flex items-center gap-2">
                            <Server size={16} /> Email Service
                        </h4>
                        <div className="flex items-center justify-between text-sm">
                            <div className="flex items-center gap-2">
                                <span className={`w-2 h-2 rounded-full ${emailStatus.configured ? 'bg-green-500' : 'bg-red-500'}`}></span>
                                <span className="text-slate-600">
                                    Provider: <strong className="capitalize">{emailStatus.provider}</strong>
                                </span>
                            </div>
                            <span className="text-slate-500">{emailStatus.from_email}</span>
                        </div>
                    </div>
                )}

                {/* Manual Send Actions */}
                <div className="flex gap-3">
                    <button
                        onClick={sendWeeklySummary}
                        disabled={sendingWeekly || !config.email_enabled}
                        className="flex-1 flex items-center justify-center gap-2 bg-purple-100 hover:bg-purple-200 text-purple-700 font-medium py-2 rounded-lg transition disabled:opacity-50"
                    >
                        <RefreshCw size={16} className={sendingWeekly ? 'animate-spin' : ''} />
                        {sendingWeekly ? 'Sending...' : 'Send Weekly Summary Now'}
                    </button>
                </div>

                {/* Scheduler Status */}
                {schedulerStatus && (
                    <div className="bg-blue-50 rounded-lg p-4 border border-blue-100">
                        <h4 className="font-medium text-blue-800 mb-3 flex items-center gap-2">
                            <Clock size={16} /> Scheduled Jobs
                        </h4>
                        <div className="space-y-2">
                            {schedulerStatus.jobs?.map(job => (
                                <div key={job.id} className="flex items-center justify-between text-sm">
                                    <span className="text-slate-600">{job.name}</span>
                                    <span className="text-blue-600 font-mono text-xs">
                                        {job.next_run ? new Date(job.next_run).toLocaleString() : 'Not scheduled'}
                                    </span>
                                </div>
                            ))}
                        </div>
                        <div className="mt-3 text-xs text-blue-600">
                            Status: {schedulerStatus.running ? '🟢 Running' : '🔴 Stopped'}
                        </div>
                    </div>
                )}

                {/* Email Metrics */}
                {emailMetrics && emailMetrics.total_sent > 0 && (
                    <div className="bg-green-50 rounded-lg p-4 border border-green-100">
                        <h4 className="font-medium text-green-800 mb-3">📊 Email Metrics (30 days)</h4>
                        <div className="grid grid-cols-4 gap-3 text-center">
                            <div>
                                <div className="text-lg font-bold text-slate-800">{emailMetrics.total_sent}</div>
                                <div className="text-xs text-slate-500">Sent</div>
                            </div>
                            <div>
                                <div className="text-lg font-bold text-slate-800">{emailMetrics.delivery_rate}%</div>
                                <div className="text-xs text-slate-500">Delivered</div>
                            </div>
                            <div>
                                <div className="text-lg font-bold text-slate-800">{emailMetrics.open_rate}%</div>
                                <div className="text-xs text-slate-500">Opened</div>
                            </div>
                            <div>
                                <div className="text-lg font-bold text-slate-800">{emailMetrics.click_rate}%</div>
                                <div className="text-xs text-slate-500">Clicked</div>
                            </div>
                        </div>
                    </div>
                )}

                {/* Save Button */}
                <button
                    onClick={saveConfig}
                    disabled={saving}
                    className="w-full flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-3 rounded-lg transition disabled:opacity-50"
                >
                    <Save size={18} /> {saving ? 'Saving...' : 'Save Settings'}
                </button>
            </div>
        </div>
    );
}
