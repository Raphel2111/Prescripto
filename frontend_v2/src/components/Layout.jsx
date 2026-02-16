import React from 'react';
import Sidebar from './Sidebar';
import { Outlet } from 'react-router-dom';

export default function Layout({ onLogout }) {
    return (
        <div className="flex bg-slate-50 min-h-screen font-sans antialiased text-slate-900">
            <Sidebar onLogout={onLogout} />
            <main className="flex-1 ml-64 p-8 transition-all duration-300 ease-in-out">
                <Outlet />
            </main>
        </div>
    );
}
