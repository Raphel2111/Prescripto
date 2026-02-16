import React from 'react';
import { LayoutDashboard, Package, Truck, BarChart3, Settings, Megaphone, Search, LogOut, Wallet } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';

export default function Sidebar({ onLogout }) {
    const location = useLocation();

    const isActive = (path) => location.pathname === path;

    const navItems = [
        { icon: LayoutDashboard, label: 'Overview', path: '/' },
        { icon: Package, label: 'Inventory', path: '/inventory' },
        { icon: Truck, label: 'Suppliers', path: '/suppliers' },
        { icon: Megaphone, label: 'Marketing', path: '/marketing' },
        { icon: Search, label: 'SEO Audit', path: '/seo' },
        { icon: Wallet, label: 'Cashflow', path: '/cashflow', highlight: true },
        { icon: BarChart3, label: 'Reports', path: '/reports' },
        { icon: Settings, label: 'Settings', path: '/settings' },
    ];

    return (
        <div className="w-64 bg-slate-900 min-h-screen text-slate-300 flex flex-col fixed left-0 top-0 z-50 transition-all">
            <div className="p-6 border-b border-slate-800">
                <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
                    <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
                        <span className="text-white font-bold">P</span>
                    </div>
                    Prescripto<span className="text-blue-500">AI</span>
                </h1>
                <p className="text-xs text-slate-500 mt-1 uppercase tracking-wider font-semibold pl-10">Enterprise One</p>
            </div>

            <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
                {navItems.map((item) => (
                    <Link
                        key={item.path}
                        to={item.path}
                        className={`flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${isActive(item.path)
                            ? 'bg-blue-600/10 text-blue-400 border-r-2 border-blue-500'
                            : 'hover:bg-slate-800 hover:text-white'
                            }`}
                    >
                        <item.icon size={20} className={isActive(item.path) ? 'text-blue-400' : 'text-slate-400'} />
                        {item.label}
                    </Link>
                ))}
            </nav>

            <div className="p-4 border-t border-slate-800">
                <button
                    onClick={onLogout}
                    className="flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-red-400 hover:bg-red-900/10 hover:text-red-300 w-full transition-all"
                >
                    <LogOut size={20} />
                    Sign Out
                </button>
            </div>
        </div>
    );
}
