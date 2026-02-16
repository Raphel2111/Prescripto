import React from 'react';
import { TrendingUp, DollarSign, ShoppingBag, Activity } from 'lucide-react';

const icons = {
    revenue: DollarSign,
    transactions: ShoppingBag,
    ticket: Activity,
    product: TrendingUp
};

export default function StatsCard({ title, value, type }) {
    const Icon = icons[type] || Activity;

    return (
        <div className="bg-white p-6 rounded-xl shadow-sm border border-slate-100 hover:shadow-md transition-shadow">
            <div className="flex items-center justify-between">
                <div>
                    <p className="text-sm font-medium text-slate-500">{title}</p>
                    <p className="text-2xl font-bold text-slate-800 mt-1">{value}</p>
                </div>
                <div className="bg-blue-50 p-3 rounded-full text-blue-600">
                    <Icon size={24} />
                </div>
            </div>
        </div>
    );
}
