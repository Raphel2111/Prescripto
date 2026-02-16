import React, { useEffect, useState } from 'react';
import { User, CreditCard, Settings as SettingsIcon, Bell, Key } from 'lucide-react';
import BillingSettings from './BillingSettings';
import APIKeysPanel from './APIKeysPanel';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function Settings() {
    const [user, setUser] = useState(null);
    const [activeTab, setActiveTab] = useState('profile');

    useEffect(() => {
        // Check for billing success redirect
        const params = new URLSearchParams(window.location.search);
        if (params.get('billing') === 'success') {
            setActiveTab('billing');
        }

        // Fetch user profile
        setUser({
            email: "admin@prescripto.com",
            role: "free",
            id: "1"
        });
    }, []);

    const tabs = [
        { key: 'profile', label: 'Profile', icon: User },
        { key: 'billing', label: 'Billing', icon: CreditCard },
        { key: 'api', label: 'API Keys', icon: Key },
        { key: 'preferences', label: 'Preferences', icon: SettingsIcon }
    ];

    return (
        <div className="p-8 max-w-4xl mx-auto">
            <h1 className="text-3xl font-bold mb-8 text-gray-800">Account Settings</h1>

            {/* Tab Navigation */}
            <div className="flex gap-2 mb-6 border-b">
                {tabs.map(tab => (
                    <button
                        key={tab.key}
                        onClick={() => setActiveTab(tab.key)}
                        className={`flex items-center gap-2 px-4 py-2 font-medium transition border-b-2 -mb-[2px] ${activeTab === tab.key
                            ? 'border-blue-600 text-blue-600'
                            : 'border-transparent text-slate-500 hover:text-slate-700'
                            }`}
                    >
                        <tab.icon size={16} /> {tab.label}
                    </button>
                ))}
            </div>

            {/* Tab Content */}
            {activeTab === 'billing' ? (
                <BillingSettings />
            ) : activeTab === 'api' ? (
                <APIKeysPanel />
            ) : activeTab === 'preferences' ? (
                <div className="bg-white rounded-lg shadow p-6">
                    <h2 className="text-xl font-semibold mb-4 border-b pb-2">Preferences</h2>
                    <div className="flex items-center justify-between mb-4">
                        <div>
                            <div className="font-medium">Email Notifications</div>
                            <div className="text-sm text-gray-500">Receive weekly digests.</div>
                        </div>
                        <input type="checkbox" className="transform scale-150" defaultChecked />
                    </div>
                    <div className="flex items-center justify-between">
                        <div>
                            <div className="font-medium">Dark Mode</div>
                            <div className="text-sm text-gray-500">Switch between light and dark themes.</div>
                        </div>
                        <input type="checkbox" className="transform scale-150" />
                    </div>
                </div>
            ) : (
                <div className="bg-white rounded-lg shadow p-6 mb-8">
                    <h2 className="text-xl font-semibold mb-4 border-b pb-2">Profile</h2>
                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-gray-600 text-sm mb-1">Email</label>
                            <input type="text" value={user?.email || ''} disabled className="w-full p-2 bg-gray-100 rounded border" />
                        </div>
                        <div>
                            <label className="block text-gray-600 text-sm mb-1">Role</label>
                            <div className="flex items-center gap-2">
                                <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-bold uppercase">
                                    {user?.role || 'free'}
                                </span>
                                <a href="/upgrade" className="text-sm text-blue-600 hover:underline">Upgrade</a>
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

