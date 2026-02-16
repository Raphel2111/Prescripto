import React, { useEffect, useState } from 'react';
import { Download, FileText, PieChart } from 'lucide-react';
import { PieChart as RePie, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
const COLORS = ['#10B981', '#3B82F6', '#F59E0B']; // Green, Blue, Amber

export default function Reports() {
    const [abcData, setAbcData] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchABC = async () => {
            try {
                const token = localStorage.getItem("prescripto_token");
                const res = await fetch(`${API_URL}/reports/abc`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                if (res.ok) {
                    const data = await res.json();
                    setAbcData(data);
                }
            } catch (e) {
                console.error(e);
            } finally {
                setLoading(false);
            }
        };
        fetchABC();
    }, []);

    const handleDownloadPDF = async () => {
        const token = localStorage.getItem("prescripto_token");
        try {
            const res = await fetch(`${API_URL}/reports/inventory-pdf`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (res.ok) {
                const blob = await res.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = "Prescripto_Executive_Report.pdf";
                document.body.appendChild(a);
                a.click();
                a.remove();
            }
        } catch (e) {
            alert("Download failed");
        }
    };

    // Prepare Chart Data
    const countClass = (cls) => abcData.filter(i => i.abc_class === cls).length;
    const chartData = [
        { name: 'Class A (Vital)', value: countClass('A') },
        { name: 'Class B (Important)', value: countClass('B') },
        { name: 'Class C (Long Tail)', value: countClass('C') },
    ];

    if (loading) return <div className="p-8">Loading Reports...</div>;

    return (
        <div className="p-8 max-w-6xl mx-auto min-h-screen bg-slate-50">
            <h1 className="text-3xl font-bold mb-8 text-slate-800 flex items-center gap-2">
                <FileText className="text-blue-600" /> Enterprise Reports
            </h1>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                {/* PDF Card */}
                <div className="bg-white p-6 rounded-xl shadow-sm border border-slate-200 col-span-1">
                    <h2 className="text-xl font-bold mb-4">Executive Summary</h2>
                    <p className="text-slate-500 text-sm mb-6">
                        Download a comprehensive PDF report containing financial KPIs, inventory health status, and AI recommendations.
                    </p>
                    <button
                        onClick={handleDownloadPDF}
                        className="w-full bg-slate-900 text-white py-3 rounded-lg font-bold hover:bg-slate-800 flex items-center justify-center gap-2"
                    >
                        <Download size={18} /> Download PDF
                    </button>
                </div>

                {/* Chart Card */}
                <div className="bg-white p-6 rounded-xl shadow-sm border border-slate-200 col-span-2 flex items-center">
                    <div className="flex-1">
                        <h2 className="text-xl font-bold mb-2">Portfolio Analysis (ABC)</h2>
                        <ul className="space-y-2 text-sm text-slate-600">
                            <li className="flex items-center gap-2"><div className="w-3 h-3 bg-emerald-500 rounded-full"></div> <strong>Class A:</strong> Vital high-revenue products.</li>
                            <li className="flex items-center gap-2"><div className="w-3 h-3 bg-blue-500 rounded-full"></div> <strong>Class B:</strong> Consistent sellers.</li>
                            <li className="flex items-center gap-2"><div className="w-3 h-3 bg-amber-500 rounded-full"></div> <strong>Class C:</strong> Low turnover items.</li>
                        </ul>
                    </div>
                    <div className="w-48 h-48">
                        <ResponsiveContainer width="100%" height="100%">
                            <RePie>
                                <Pie data={chartData} innerRadius={40} outerRadius={80} paddingAngle={5} dataKey="value">
                                    {chartData.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                    ))}
                                </Pie>
                                <Tooltip />
                            </RePie>
                        </ResponsiveContainer>
                    </div>
                </div>
            </div>

            {/* Table */}
            <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
                <div className="p-6 border-b border-slate-100">
                    <h2 className="text-lg font-bold">Product Classification</h2>
                </div>
                <table className="w-full text-left">
                    <thead className="bg-slate-50 text-slate-500 text-xs uppercase">
                        <tr>
                            <th className="p-4">Product</th>
                            <th className="p-4 text-right">Revenue</th>
                            <th className="p-4 text-center">Class</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                        {abcData.map((row, i) => (
                            <tr key={i} className="hover:bg-slate-50">
                                <td className="p-4 font-medium text-slate-700">{row.product_name}</td>
                                <td className="p-4 text-right">€{row.total_revenue.toLocaleString(undefined, { minimumFractionDigits: 2 })}</td>
                                <td className="p-4 text-center">
                                    <span className={`px-2 py-1 rounded text-xs font-bold 
                                        ${row.abc_class === 'A' ? 'bg-emerald-100 text-emerald-700' :
                                            row.abc_class === 'B' ? 'bg-blue-100 text-blue-700' :
                                                'bg-amber-100 text-amber-700'}`}>
                                        {row.abc_class}
                                    </span>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
}
