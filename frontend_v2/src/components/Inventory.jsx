import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { Search, Save, Package, DollarSign, RefreshCw } from 'lucide-react';
import Skeleton from './Skeleton';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function Inventory() {
    const { t } = useTranslation();
    const [products, setProducts] = useState([]);
    const [loading, setLoading] = useState(true);
    const [searchTerm, setSearchTerm] = useState("");
    const [saving, setSaving] = useState(null);

    useEffect(() => {
        fetchProducts();
    }, []);

    const fetchProducts = async () => {
        try {
            const token = localStorage.getItem("prescripto_token");
            const res = await fetch(`${API_URL}/products`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (!res.ok) throw new Error("Failed to fetch products");
            const data = await res.json();
            setProducts(data);
        } catch (e) {
            toast.error(e.message);
        } finally {
            setLoading(false);
        }
    };

    const handleUpdate = async (id, field, value) => {
        setSaving(id);
        const token = localStorage.getItem("prescripto_token");
        try {
            const res = await fetch(`${API_URL}/products/${id}`, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ [field]: value })
            });

            if (!res.ok) throw new Error("Update failed");

            // Optimistic update already happened in input, but good to confirm
            toast.success("Product updated", { duration: 1000 });
        } catch (e) {
            toast.error(e.message);
            fetchProducts(); // Revert on error
        } finally {
            setSaving(null);
        }
    };

    const filteredProducts = products.filter(p =>
        p.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        p.category.toLowerCase().includes(searchTerm.toLowerCase())
    );

    if (loading) return (
        <div className="min-h-screen bg-slate-50 p-8">
            <header className="mb-8">
                <Skeleton className="h-8 w-48 mb-2" />
                <Skeleton className="h-4 w-64" />
            </header>
            <Skeleton className="h-96 w-full rounded-xl" />
        </div>
    );

    return (
        <div className="min-h-screen bg-slate-50 p-8">
            <header className="mb-8 flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                    <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-2">
                        <Package className="text-blue-600" /> Inventory Control
                    </h1>
                    <p className="text-slate-500 mt-1">Real-time stock management and pricing.</p>
                </div>
                <div className="flex items-center gap-2">
                    <div className="relative">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
                        <input
                            type="text"
                            placeholder="Search products..."
                            className="pl-10 pr-4 py-2 rounded-lg border border-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500 w-64"
                            value={searchTerm}
                            onChange={e => setSearchTerm(e.target.value)}
                        />
                    </div>
                    <a href="/" className="text-slate-600 hover:text-blue-600 font-medium text-sm">Back to Dashboard</a>
                </div>
            </header>

            <div className="bg-white rounded-xl shadow-sm border border-slate-100 overflow-hidden">
                <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                        <thead className="bg-slate-50 text-slate-500 font-medium border-b border-slate-100">
                            <tr>
                                <th className="p-4">Product Name</th>
                                <th className="p-4">Category</th>
                                <th className="p-4 w-32">Stock Level</th>
                                <th className="p-4 w-32">Cost (€)</th>
                                <th className="p-4 w-32">Price (€)</th>
                                <th className="p-4 w-32 text-right">Margin (%)</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                            {filteredProducts.map(p => {
                                const margin = ((p.price - p.cost) / p.price * 100).toFixed(1);
                                return (
                                    <tr key={p.id} className="hover:bg-slate-50/50 transition">
                                        <td className="p-4 font-medium text-slate-800">{p.name}</td>
                                        <td className="p-4 text-slate-500">
                                            <span className="bg-slate-100 text-slate-600 px-2 py-1 rounded text-xs uppercase tracking-wide">
                                                {p.category}
                                            </span>
                                        </td>
                                        <td className="p-4">
                                            <div className="relative">
                                                <input
                                                    type="number"
                                                    className="w-full border border-slate-200 rounded px-2 py-1 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                                                    value={p.stock_level}
                                                    onChange={(e) => {
                                                        const newVal = parseInt(e.target.value) || 0;
                                                        setProducts(products.map(pr => pr.id === p.id ? { ...pr, stock_level: newVal } : pr));
                                                    }}
                                                    onBlur={(e) => handleUpdate(p.id, 'stock_level', parseInt(e.target.value) || 0)}
                                                />
                                            </div>
                                        </td>
                                        <td className="p-4">
                                            <input
                                                type="number" step="0.01"
                                                className="w-full border border-slate-200 rounded px-2 py-1 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                                                value={p.cost}
                                                onChange={(e) => {
                                                    const newVal = parseFloat(e.target.value) || 0;
                                                    setProducts(products.map(pr => pr.id === p.id ? { ...pr, cost: newVal } : pr));
                                                }}
                                                onBlur={(e) => handleUpdate(p.id, 'cost', parseFloat(e.target.value) || 0)}
                                            />
                                        </td>
                                        <td className="p-4">
                                            <input
                                                type="number" step="0.01"
                                                className="w-full border border-slate-200 rounded px-2 py-1 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                                                value={p.price}
                                                onChange={(e) => {
                                                    const newVal = parseFloat(e.target.value) || 0;
                                                    setProducts(products.map(pr => pr.id === p.id ? { ...pr, price: newVal } : pr));
                                                }}
                                                onBlur={(e) => handleUpdate(p.id, 'price', parseFloat(e.target.value) || 0)}
                                            />
                                        </td>
                                        <td className="p-4 text-right">
                                            <span className={`font-bold ${margin < 20 ? 'text-red-500' : 'text-green-600'}`}>
                                                {margin}%
                                            </span>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}
