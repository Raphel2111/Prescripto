import React, { useState, useEffect } from 'react';
import { TrendingUp, AlertTriangle, Zap, DollarSign, Calendar, Activity } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import api from '../services/api';

const KPICard = ({ title, value, subtitle, icon: Icon, colorClass, trend }) => (
    <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm hover:shadow-md transition-all">
        <div className="flex justify-between items-start mb-4">
            <div className={`p-3 rounded-xl ${colorClass}`}>
                <Icon size={24} />
            </div>
            {trend && (
                <span className={`text-xs font-bold px-2 py-1 rounded-full ${trend > 0 ? 'bg-emerald-50 text-emerald-600' : 'bg-red-50 text-red-600'}`}>
                    {trend > 0 ? '+' : ''}{trend}%
                </span>
            )}
        </div>
        <h3 className="text-slate-500 text-sm font-medium">{title}</h3>
        <div className="mt-1 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-slate-900">{value}</span>
            {subtitle && <span className="text-slate-400 text-xs">{subtitle}</span>}
        </div>
    </div>
);

export default function KPIDashboard() {
    const { t } = useTranslation();
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchKPIs = async () => {
            try {
                const response = await api.get('/dashboard/summary');
                setData(response.data);
            } catch (error) {
                console.error("Error fetching KPIs:", error);
            } finally {
                setLoading(false);
            }
        };
        fetchKPIs();
    }, []);

    if (loading) return (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 animate-pulse">
            {[1, 2, 3].map(i => <div key={i} className="h-32 bg-slate-100 rounded-2xl"></div>)}
        </div>
    );

    if (!data) return null;

    const { business_metrics, operational_health, economic_impact } = data;

    return (
        <section className="mb-12">
            <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-bold text-slate-800 flex items-center gap-2">
                    <Activity className="text-blue-600" size={20} /> Executive Intelligence
                </h2>
                <span className="text-xs text-slate-400 font-medium italic">Data refreshed: {new Date(data.timestamp).toLocaleTimeString()}</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {/* Business Performance */}
                <KPICard
                    title="Revenue (Last 30 Days)"
                    value={`€${business_metrics.total_revenue_30d.toLocaleString()}`}
                    trend={business_metrics.sales_growth}
                    icon={TrendingUp}
                    colorClass="bg-blue-50 text-blue-600"
                />

                {/* Operational Risk */}
                <KPICard
                    title="Stockout Critical Items"
                    value={operational_health.critical_stockout_risk}
                    subtitle={`Risk: ${operational_health.risk_label}`}
                    icon={AlertTriangle}
                    colorClass={operational_health.critical_stockout_risk > 0 ? "bg-red-50 text-red-600" : "bg-emerald-50 text-emerald-600"}
                />

                {/* AI Economic Impact */}
                <KPICard
                    title="AI-Driven Savings"
                    value={`€${economic_impact.ai_estimated_savings.toLocaleString()}`}
                    subtitle={`Runway: ${economic_impact.projected_runway_days} days`}
                    icon={Zap}
                    colorClass="bg-amber-50 text-amber-600"
                />
            </div>

            <div className="mt-6 bg-gradient-to-r from-blue-600 to-indigo-700 p-1 rounded-2xl">
                <div className="bg-white/95 backdrop-blur-sm p-4 rounded-xl flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center text-blue-600">
                            <Zap size={20} className="fill-blue-600" />
                        </div>
                        <div>
                            <h4 className="font-bold text-slate-800 text-sm">Optimization Pulse</h4>
                            <p className="text-xs text-slate-500">Your inventory turnover has increased by 14% this month due to AI restock timing.</p>
                        </div>
                    </div>
                    <button className="text-blue-600 text-xs font-bold hover:underline">View Roadmap &rarr;</button>
                </div>
            </div>
        </section>
    );
}
