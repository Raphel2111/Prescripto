import React, { useEffect, useState } from 'react';
import { Users, UserCheck, UserX, Crown } from 'lucide-react';

export default function CustomerSegments({ token }) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchSegments = async () => {
            try {
                const res = await fetch(`${import.meta.env.VITE_API_URL || "http://localhost:8000/api"}/analytics/customers`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                if (res.ok) {
                    setData(await res.json());
                }
            } catch (e) {
                console.error("CRM Error", e);
            } finally {
                setLoading(false);
            }
        };
        fetchSegments();
    }, [token]);

    if (!data || loading) return null;

    const getIcon = (name) => {
        switch (name) {
            case 'VIP': return <Crown className="text-yellow-500" />;
            case 'Loyal': return <UserCheck className="text-blue-500" />;
            case 'At-Risk': return <UserX className="text-red-500" />;
            default: return <Users className="text-slate-400" />;
        }
    };

    return (
        <div className="bg-white p-6 rounded-xl border border-slate-100 mb-8">
            <h3 className="font-bold text-slate-700 mb-6 flex items-center gap-2">
                <Users className="text-purple-600" /> Customer Intelligence (RFM)
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {data.segments.map((seg, idx) => (
                    <div key={idx} className="p-4 rounded-lg bg-slate-50 border border-slate-200">
                        <div className="flex justify-between items-start mb-2">
                            <span className="font-bold text-slate-700 text-lg">{seg.name}</span>
                            {getIcon(seg.name)}
                        </div>
                        <p className="text-2xl font-bold text-slate-900">{seg.count}</p>
                        <p className="text-xs text-slate-500 uppercase tracking-wide mt-1">Customers</p>
                        <div className="mt-3 pt-3 border-t border-slate-200 flex justify-between items-center">
                            <span className="text-xs text-slate-400">Avg Value</span>
                            <span className="font-mono text-sm font-medium text-slate-700">€{(seg.value / seg.count).toFixed(0)}</span>
                        </div>
                    </div>
                ))}
            </div>

            <div className="mt-6 bg-purple-50 p-4 rounded-lg flex justify-between items-center">
                <div>
                    <h4 className="font-bold text-purple-900">🚀 Actionable Insight</h4>
                    <p className="text-sm text-purple-700 mt-1">
                        You have {data.segments.find(s => s.name === 'At-Risk')?.count || 0} customers at risk.
                        Send a "Welcome Back" coupon to recover ~€{((data.segments.find(s => s.name === 'At-Risk')?.value || 0) * 0.2).toFixed(0)} in potential revenue.
                    </p>
                </div>
                <button
                    onClick={async () => {
                        if (!confirm("Launch 'Welcome Back' email sequence to At-Risk customers?")) return;
                        try {
                            const res = await fetch(`${import.meta.env.VITE_API_URL || "http://localhost:8000/api"}/marketing/campaign?segment=At-Risk`, {
                                method: 'POST',
                                headers: { 'Authorization': `Bearer ${token}` }
                            });
                            const json = await res.json();
                            alert(json.message);
                        } catch (e) {
                            alert("Campaign Failed");
                        }
                    }}
                    className="bg-purple-600 text-white px-4 py-2 rounded-lg text-sm hover:bg-purple-700 shadow-sm transition-transform active:scale-95"
                >
                    Launch Campaign
                </button>
            </div>
        </div>
    );
}
