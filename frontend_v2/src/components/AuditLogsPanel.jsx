import { useState, useEffect } from 'react';
import {
    FileText, Search, Download, Filter, ChevronDown, ChevronUp,
    Shield, AlertTriangle, Info, AlertCircle, Clock, User, Lock
} from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * AuditLogsPanel - Compliance-ready audit log viewer
 * Features: Filter, search, paginate, export
 */
export default function AuditLogsPanel() {
    const [logs, setLogs] = useState([]);
    const [stats, setStats] = useState(null);
    const [actions, setActions] = useState({});
    const [total, setTotal] = useState(0);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('logs');
    const [expandedLog, setExpandedLog] = useState(null);

    // Filters
    const [filters, setFilters] = useState({
        severity: '',
        action: '',
        start_date: '',
        end_date: '',
        limit: 50,
        offset: 0
    });

    const { plan } = usePlan();
    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    const isAdmin = plan?.plan === 'fintech' || plan?.is_trial || plan?.role === 'admin';

    useEffect(() => {
        if (isAdmin) {
            fetchData();
        } else {
            setLoading(false);
        }
    }, [isAdmin, filters]);

    const fetchData = async () => {
        try {
            const params = new URLSearchParams();
            Object.entries(filters).forEach(([k, v]) => {
                if (v) params.append(k, v);
            });

            const [logsRes, statsRes, actionsRes] = await Promise.all([
                fetch(`${API_URL}/admin/audit/logs?${params}`, { headers }),
                fetch(`${API_URL}/admin/audit/stats`, { headers }),
                fetch(`${API_URL}/admin/audit/actions`, { headers })
            ]);

            if (logsRes.ok) {
                const data = await logsRes.json();
                setLogs(data.logs || []);
                setTotal(data.total || 0);
            }
            if (statsRes.ok) setStats(await statsRes.json());
            if (actionsRes.ok) setActions(await actionsRes.json());
        } catch (e) {
            console.error('Audit error:', e);
        } finally {
            setLoading(false);
        }
    };

    const handleExport = async (format) => {
        try {
            const res = await fetch(`${API_URL}/admin/audit/export`, {
                method: 'POST',
                headers,
                body: JSON.stringify({
                    format,
                    start_date: filters.start_date,
                    end_date: filters.end_date
                })
            });

            if (res.ok) {
                const data = await res.json();

                const blob = format === 'csv'
                    ? new Blob([data.content], { type: 'text/csv' })
                    : new Blob([JSON.stringify(data.content, null, 2)], { type: 'application/json' });

                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `audit_logs_${new Date().toISOString().split('T')[0]}.${format}`;
                a.click();

                toast.success(`Exported ${data.count} logs`);
            }
        } catch (e) {
            toast.error('Export failed');
        }
    };

    const nextPage = () => {
        setFilters(f => ({ ...f, offset: f.offset + f.limit }));
    };

    const prevPage = () => {
        setFilters(f => ({ ...f, offset: Math.max(0, f.offset - f.limit) }));
    };

    // Locked state
    if (!isAdmin) {
        return (
            <div className="bg-gradient-to-br from-slate-50 to-violet-50 rounded-xl border-2 border-dashed border-violet-200 p-8">
                <div className="text-center max-w-md mx-auto">
                    <div className="w-16 h-16 bg-violet-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                        <Lock className="text-violet-600" size={32} />
                    </div>
                    <h3 className="text-xl font-bold text-slate-800 mb-2">
                        Audit Logs
                    </h3>
                    <p className="text-slate-600 mb-4">
                        Acceso restringido a administradores.
                    </p>
                    <p className="text-sm text-slate-500">
                        GDPR • SOC2 • ISO27001 Ready
                    </p>
                </div>
            </div>
        );
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center py-12">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-violet-600"></div>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-gradient-to-br from-violet-500 to-purple-600 rounded-xl flex items-center justify-center">
                        <FileText className="text-white" size={24} />
                    </div>
                    <div>
                        <h2 className="text-xl font-bold text-slate-800">Audit Logs</h2>
                        <p className="text-sm text-slate-500">
                            {total.toLocaleString()} total events
                        </p>
                    </div>
                </div>
                <div className="flex gap-2">
                    <button
                        onClick={() => handleExport('csv')}
                        className="px-4 py-2 border rounded-lg text-sm hover:bg-slate-50 flex items-center gap-2"
                    >
                        <Download size={16} /> CSV
                    </button>
                    <button
                        onClick={() => handleExport('json')}
                        className="px-4 py-2 border rounded-lg text-sm hover:bg-slate-50 flex items-center gap-2"
                    >
                        <Download size={16} /> JSON
                    </button>
                </div>
            </div>

            {/* Stats Cards */}
            {stats && (
                <div className="grid grid-cols-4 gap-4">
                    <StatCard
                        label="Total Events"
                        value={stats.total_events}
                        icon={FileText}
                        color="slate"
                    />
                    <StatCard
                        label="Security Events"
                        value={stats.security_events}
                        icon={Shield}
                        color="red"
                    />
                    <StatCard
                        label="Critical Events"
                        value={stats.critical_events}
                        icon={AlertCircle}
                        color="orange"
                    />
                    <StatCard
                        label="Actions Tracked"
                        value={Object.keys(stats.by_action).length}
                        icon={Clock}
                        color="violet"
                    />
                </div>
            )}

            {/* Tab Navigation */}
            <div className="flex gap-2 border-b">
                {[
                    { key: 'logs', label: 'Event Logs' },
                    { key: 'stats', label: 'Statistics' }
                ].map(tab => (
                    <button
                        key={tab.key}
                        onClick={() => setActiveTab(tab.key)}
                        className={`px-4 py-2 font-medium border-b-2 -mb-[2px] transition ${activeTab === tab.key
                                ? 'border-violet-600 text-violet-600'
                                : 'border-transparent text-slate-500 hover:text-slate-700'
                            }`}
                    >
                        {tab.label}
                    </button>
                ))}
            </div>

            {/* Logs Tab */}
            {activeTab === 'logs' && (
                <div className="space-y-4">
                    {/* Filters */}
                    <div className="flex gap-3 flex-wrap">
                        <select
                            value={filters.severity}
                            onChange={(e) => setFilters(f => ({ ...f, severity: e.target.value, offset: 0 }))}
                            className="px-3 py-2 border rounded-lg text-sm"
                        >
                            <option value="">All Severities</option>
                            <option value="info">Info</option>
                            <option value="warning">Warning</option>
                            <option value="critical">Critical</option>
                            <option value="security">Security</option>
                        </select>

                        <select
                            value={filters.action}
                            onChange={(e) => setFilters(f => ({ ...f, action: e.target.value, offset: 0 }))}
                            className="px-3 py-2 border rounded-lg text-sm max-w-xs"
                        >
                            <option value="">All Actions</option>
                            {Object.keys(actions).map(action => (
                                <option key={action} value={action}>{action}</option>
                            ))}
                        </select>

                        <input
                            type="date"
                            value={filters.start_date}
                            onChange={(e) => setFilters(f => ({ ...f, start_date: e.target.value, offset: 0 }))}
                            className="px-3 py-2 border rounded-lg text-sm"
                            placeholder="Start Date"
                        />

                        <input
                            type="date"
                            value={filters.end_date}
                            onChange={(e) => setFilters(f => ({ ...f, end_date: e.target.value, offset: 0 }))}
                            className="px-3 py-2 border rounded-lg text-sm"
                            placeholder="End Date"
                        />

                        <button
                            onClick={() => setFilters({ severity: '', action: '', start_date: '', end_date: '', limit: 50, offset: 0 })}
                            className="px-3 py-2 text-sm text-slate-500 hover:text-slate-700"
                        >
                            Clear
                        </button>
                    </div>

                    {/* Logs Table */}
                    <div className="bg-white rounded-xl border overflow-hidden">
                        <div className="divide-y max-h-[600px] overflow-auto">
                            {logs.length === 0 ? (
                                <div className="p-8 text-center text-slate-500">No logs found</div>
                            ) : (
                                logs.map(log => (
                                    <LogRow
                                        key={log.id}
                                        log={log}
                                        expanded={expandedLog === log.id}
                                        onToggle={() => setExpandedLog(expandedLog === log.id ? null : log.id)}
                                    />
                                ))
                            )}
                        </div>

                        {/* Pagination */}
                        <div className="flex items-center justify-between p-4 border-t bg-slate-50">
                            <span className="text-sm text-slate-500">
                                Showing {filters.offset + 1} - {Math.min(filters.offset + filters.limit, total)} of {total}
                            </span>
                            <div className="flex gap-2">
                                <button
                                    onClick={prevPage}
                                    disabled={filters.offset === 0}
                                    className="px-3 py-1 border rounded text-sm disabled:opacity-50"
                                >
                                    Previous
                                </button>
                                <button
                                    onClick={nextPage}
                                    disabled={filters.offset + filters.limit >= total}
                                    className="px-3 py-1 border rounded text-sm disabled:opacity-50"
                                >
                                    Next
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* Stats Tab */}
            {activeTab === 'stats' && stats && (
                <div className="grid grid-cols-2 gap-6">
                    {/* By Severity */}
                    <div className="bg-white rounded-xl border p-6">
                        <h3 className="font-bold text-slate-800 mb-4">By Severity</h3>
                        <div className="space-y-3">
                            {Object.entries(stats.by_severity).map(([sev, count]) => (
                                <div key={sev} className="flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <SeverityBadge severity={sev} />
                                        <span className="text-sm text-slate-600 capitalize">{sev}</span>
                                    </div>
                                    <span className="font-bold text-slate-800">{count}</span>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Top Actions */}
                    <div className="bg-white rounded-xl border p-6">
                        <h3 className="font-bold text-slate-800 mb-4">Top Actions</h3>
                        <div className="space-y-2 max-h-64 overflow-auto">
                            {Object.entries(stats.by_action).slice(0, 10).map(([action, count]) => (
                                <div key={action} className="flex items-center justify-between py-1">
                                    <code className="text-xs text-slate-600">{action}</code>
                                    <span className="text-sm font-medium text-slate-800">{count}</span>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}


// ============================================
// STAT CARD
// ============================================

function StatCard({ label, value, icon: Icon, color }) {
    const colors = {
        slate: 'bg-slate-100 text-slate-600',
        red: 'bg-red-100 text-red-600',
        orange: 'bg-orange-100 text-orange-600',
        violet: 'bg-violet-100 text-violet-600'
    };

    return (
        <div className="bg-white rounded-xl border p-4">
            <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${colors[color]}`}>
                    <Icon size={20} />
                </div>
                <div>
                    <p className="text-2xl font-bold text-slate-800">{value?.toLocaleString?.() || value}</p>
                    <p className="text-xs text-slate-500">{label}</p>
                </div>
            </div>
        </div>
    );
}


// ============================================
// LOG ROW
// ============================================

function LogRow({ log, expanded, onToggle }) {
    return (
        <div className="hover:bg-slate-50">
            <div
                className="flex items-center justify-between p-4 cursor-pointer"
                onClick={onToggle}
            >
                <div className="flex items-center gap-4">
                    <SeverityBadge severity={log.severity} />
                    <div>
                        <code className="text-sm font-medium text-slate-800">{log.action}</code>
                        <p className="text-xs text-slate-500">{log.action_description}</p>
                    </div>
                </div>
                <div className="flex items-center gap-4 text-sm text-slate-500">
                    {log.user_email && (
                        <span className="flex items-center gap-1">
                            <User size={14} /> {log.user_email}
                        </span>
                    )}
                    <span>{new Date(log.created_at).toLocaleString()}</span>
                    {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                </div>
            </div>

            {expanded && (
                <div className="px-4 pb-4">
                    <div className="bg-slate-100 rounded-lg p-4 text-sm">
                        <div className="grid grid-cols-3 gap-4 mb-3">
                            <div>
                                <span className="text-slate-500">User ID:</span>
                                <span className="ml-2 font-mono">{log.user_id || 'N/A'}</span>
                            </div>
                            <div>
                                <span className="text-slate-500">IP:</span>
                                <span className="ml-2 font-mono">{log.ip_address || 'N/A'}</span>
                            </div>
                            <div>
                                <span className="text-slate-500">Resource:</span>
                                <span className="ml-2 font-mono">
                                    {log.resource_type ? `${log.resource_type}:${log.resource_id}` : 'N/A'}
                                </span>
                            </div>
                        </div>
                        {log.metadata && Object.keys(log.metadata).length > 0 && (
                            <div>
                                <span className="text-slate-500">Metadata:</span>
                                <pre className="mt-1 p-2 bg-white rounded text-xs overflow-auto">
                                    {JSON.stringify(log.metadata, null, 2)}
                                </pre>
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}


// ============================================
// SEVERITY BADGE
// ============================================

function SeverityBadge({ severity }) {
    const config = {
        info: { icon: Info, bg: 'bg-blue-100', text: 'text-blue-600' },
        warning: { icon: AlertTriangle, bg: 'bg-amber-100', text: 'text-amber-600' },
        critical: { icon: AlertCircle, bg: 'bg-red-100', text: 'text-red-600' },
        security: { icon: Shield, bg: 'bg-purple-100', text: 'text-purple-600' }
    };

    const c = config[severity] || config.info;
    const Icon = c.icon;

    return (
        <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${c.bg}`}>
            <Icon size={16} className={c.text} />
        </div>
    );
}
