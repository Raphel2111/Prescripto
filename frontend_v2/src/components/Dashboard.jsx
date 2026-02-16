import React, { useEffect, useState } from 'react';
import ActionCard from './ActionCard';
import StatsCard from './StatsCard';
import DataUpload from './DataUpload';
import DemandChart from './DemandChart';
import SimulationPanel from './SimulationPanel';
import CustomerSegments from './CustomerSegments';
import { LayoutDashboard, Zap, TrendingUp, Download, Megaphone, Search, Truck, HelpCircle, Package, LogOut } from 'lucide-react';
import Skeleton from './Skeleton';
import { useTranslation } from 'react-i18next';
import KPIDashboard from './KPIDashboard';
import { toast } from 'sonner';
import { startTour } from './Tour';
import Profitability from './Profitability';
import CashflowBar from './CashflowBar';
import CashflowAlerts from './CashflowAlerts';
import AnomalyAlerts from './AnomalyAlerts';
import POModal from './POModal';

import { useAuth } from '../context/AuthContext';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function Dashboard() {
    const { token, logout } = useAuth();
    const { t } = useTranslation();
    const [stats, setStats] = useState({});
    const [recommendations, setRecommendations] = useState([]);
    const [chartData, setChartData] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [simFactor, setSimFactor] = useState(1.0);
    const [poModal, setPoModal] = useState(null);
    const [refreshTrigger, setRefreshTrigger] = useState(0);

    const handleGeneratePO = async () => {
        try {
            const res = await fetch(`${API_URL}/procurement/generate?factor=${simFactor}`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (!res.ok) throw new Error("Failed to generate PO");
            const data = await res.json();
            setPoModal(data); // Store the whole object (content + items)
        } catch (e) {
            toast.error(e.message);
        }
    };

    useEffect(() => {
        const fetchData = async () => {
            try {
                // Fetch Stats
                const statsRes = await fetch(`${API_URL}/stats`);
                if (!statsRes.ok) throw new Error("Failed to fetch stats");
                const statsData = await statsRes.json();
                setStats(statsData || {});

                // Fetch Recommendations (Protected)
                const recsRes = await fetch(`${API_URL}/recommendations?factor=${simFactor}`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });

                // Fetch Chart Data (Protected)
                const chartRes = await fetch(`${API_URL}/analytics/demand?factor=${simFactor}`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });

                if (recsRes.status === 401 || chartRes.status === 401) {
                    logout();
                    return;
                }

                if (!recsRes.ok) throw new Error("Failed to fetch recommendations");
                const recsData = await recsRes.json();
                setRecommendations(recsData || []);

                if (chartRes.ok) {
                    const cData = await chartRes.json();
                    setChartData(cData || []);
                }

            } catch (error) {
                console.error("Failed to fetch data", error);
                setError(error.message);
                setStats({ total_revenue: 0, avg_ticket: 0, total_transactions: 0, best_selling_product: "N/A" });
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, [token, logout, simFactor, refreshTrigger]);

    // Derived state for Anti-Waste Alerts
    const wasteAlerts = recommendations.filter(r => r.type === 'ANTI_WASTE');

    if (loading) return (
        <div className="min-h-screen bg-slate-50 p-8">
            <header className="mb-10 flex items-center justify-between">
                <div>
                    <Skeleton className="h-8 w-48 mb-2" />
                    <Skeleton className="h-4 w-64" />
                </div>
                <Skeleton className="h-10 w-32" />
            </header>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-10">
                {[1, 2, 3, 4].map(i => <Skeleton key={i} className="h-32 w-full rounded-xl" />)}
            </div>

            <Skeleton className="h-64 w-full mb-10 rounded-xl" />

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <div className="lg:col-span-2 space-y-4">
                    {[1, 2, 3].map(i => <Skeleton key={i} className="h-24 w-full rounded-xl" />)}
                </div>
                <div className="space-y-6">
                    <Skeleton className="h-48 w-full rounded-xl" />
                </div>
            </div>
        </div>
    );

    // ... inside Dashboard component ...

    const handleExportCSV = async () => {
        try {
            const res = await fetch(`${API_URL}/analytics/export`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) {
                const blob = await res.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = "prescripto_analytics.csv";
                document.body.appendChild(a);
                a.click();
                a.remove();
                toast.success("CSV Downloaded!");
            } else {
                toast.error("Export Failed");
            }
        } catch (e) {
            toast.error(e.message);
        }
    };

    return (
        <div className="min-h-screen bg-slate-50 p-8">
            <header className="mb-10 flex items-center justify-between" id="tour-welcome">
                <div>
                    <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-2">
                        <Zap className="text-blue-600 fill-blue-600" /> PrescriptoAI
                    </h1>
                    <p className="text-slate-500 mt-1">{t('dashboard_title')}</p>
                </div>
                <div className="text-right flex items-center gap-4">
                    <button onClick={() => startTour(t)} className="flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-blue-600">
                        <HelpCircle size={16} /> Tour
                    </button>
                    <a href="/inventory" className="text-sm font-medium text-slate-600 hover:text-blue-600 flex items-center gap-1">
                        <Package size={16} /> Inventory
                    </a>
                    <a href="/suppliers" className="text-sm font-medium text-slate-600 hover:text-blue-600 flex items-center gap-1">
                        <Truck size={16} /> Suppliers
                    </a>
                    <a href="/reports" className="text-sm font-medium text-slate-600 hover:text-blue-600">{t('reports')}</a>
                    <a href="/pricing" className="text-sm font-bold text-blue-600 hover:underline">{t('upgrade')}</a>
                    <a href="/settings" className="text-sm text-slate-600 hover:text-slate-900">{t('settings')}</a>
                    <button onClick={logout} className="flex items-center gap-2 px-4 py-2 text-sm text-red-600 bg-red-50 hover:bg-red-100 rounded-lg">
                        <LogOut size={16} /> {t('sign_out')}
                    </button>
                </div>
            </header>

            {/* Client-Facing Executive KPIs */}
            <KPIDashboard />

            {/* Cashflow Intelligence Bar */}
            <CashflowBar />

            {/* Cashflow Alerts */}
            <CashflowAlerts />

            {/* Anomaly Detection Alerts (Sprint 18) */}
            <AnomalyAlerts />

            {/* Simulator */}
            <SimulationPanel activeFactor={simFactor} onSimulate={setSimFactor} onReset={() => setSimFactor(1.0)} />

            {/* Upload */}
            <div id="tour-upload">
                <DataUpload onUploadSuccess={() => {
                    setRefreshTrigger(p => p + 1);
                    toast.success(t('upload_success'));
                }} />
            </div>

            {/* KPI Section */}
            <section className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-10" id="tour-stats">
                <StatsCard title={t('total_revenue')} value={`€${(stats.total_revenue || 0).toLocaleString('de-DE')}`} type="revenue" />
                <StatsCard title={t('avg_ticket')} value={`€${(stats.avg_ticket || 0).toFixed(2)}`} type="ticket" />
                <StatsCard title={t('total_transactions')} value={(stats.total_transactions || 0).toLocaleString()} type="transactions" />
                <StatsCard title={t('best_seller')} value={stats.best_selling_product || 'N/A'} type="product" />
            </section>

            {/* Chart */}
            <section className="mb-10" id="tour-chart">
                <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-bold text-slate-800 flex items-center gap-2">
                        <TrendingUp size={20} /> {t('demand_intel')}
                    </h2>
                    <button onClick={handleExportCSV} className="text-xs bg-white border border-slate-200 text-slate-600 px-3 py-1.5 rounded-lg hover:bg-slate-50 flex items-center gap-2 shadow-sm">
                        <Download size={14} /> Export CSV
                    </button>
                </div>
                <DemandChart data={chartData} />
            </section>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <div className="lg:col-span-2" id="tour-actions">
                    <div className="flex items-center justify-between mb-6">
                        <h2 className="text-xl font-bold text-slate-800 flex items-center gap-2">
                            <LayoutDashboard size={20} /> {t('rec_actions')}
                        </h2>
                        <button id="tour-po-btn" onClick={handleGeneratePO} className="text-sm bg-slate-900 text-white px-4 py-2 rounded-lg hover:bg-slate-700 flex items-center gap-2">
                            {t('generate_po')}
                        </button>
                    </div>
                    <div className="space-y-4">
                        {recommendations.filter(r => r.type !== 'ANTI_WASTE').length > 0 ? (
                            recommendations.filter(r => r.type !== 'ANTI_WASTE').map((rec, idx) => <ActionCard key={idx} action={rec} />)
                        ) : (
                            <p className="text-slate-500 italic">Operations are optimal.</p>
                        )}
                    </div>
                </div>

            </div>

            {/* Quick Access Tools Grid */}
            <div className="mt-8 border-t border-slate-100 pt-8" id="tour-tools">
                <h3 className="font-bold text-slate-700 text-lg flex items-center gap-2 mb-6">
                    <Zap size={20} className="text-amber-500" /> Executive Tools
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {/* Marketing */}
                    <a href="/marketing" className="group bg-white p-6 rounded-xl border border-slate-100 hover:border-blue-300 hover:shadow-md transition flex flex-col items-center text-center cursor-pointer relative overflow-hidden">
                        <div className="absolute top-0 right-0 bg-blue-600 text-white text-[10px] uppercase font-bold px-2 py-1 rounded-bl-lg">Auto-Pilot</div>
                        <div className="w-14 h-14 bg-blue-50 text-blue-600 rounded-full flex items-center justify-center mb-4 group-hover:scale-110 transition">
                            <Megaphone size={28} />
                        </div>
                        <h4 className="font-bold text-slate-800 mb-1">Marketing Blast</h4>
                        <p className="text-sm text-slate-500">Launch segments-based email campaigns automatically.</p>
                    </a>

                    {/* SEO */}
                    <a href="/seo" className="group bg-white p-6 rounded-xl border border-slate-100 hover:border-purple-300 hover:shadow-md transition flex flex-col items-center text-center cursor-pointer">
                        <div className="w-14 h-14 bg-purple-50 text-purple-600 rounded-full flex items-center justify-center mb-4 group-hover:scale-110 transition">
                            <Search size={28} />
                        </div>
                        <h4 className="font-bold text-slate-800 mb-1">SEO Auditor</h4>
                        <p className="text-sm text-slate-500">Check your store's health and ranking signals.</p>
                    </a>

                    {/* Suppliers */}
                    <a href="/suppliers" className="group bg-white p-6 rounded-xl border border-slate-100 hover:border-emerald-300 hover:shadow-md transition flex flex-col items-center text-center cursor-pointer">
                        <div className="w-14 h-14 bg-emerald-50 text-emerald-600 rounded-full flex items-center justify-center mb-4 group-hover:scale-110 transition">
                            <Truck size={28} />
                        </div>
                        <h4 className="font-bold text-slate-800 mb-1">Supplier Hub</h4>
                        <p className="text-sm text-slate-500">Manage contacts, lead times and agreements.</p>
                    </a>
                </div>
            </div>



            {/* Enhanced PO Modal with Cashflow Intelligence */}
            {poModal && (
                <POModal
                    poData={poModal}
                    onClose={() => setPoModal(null)}
                    onApprove={(items) => {
                        toast.success(t('po_approved') + " " + t('po_sent'));
                    }}
                />
            )}
        </div >
    );
}
