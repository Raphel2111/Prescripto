import { useState, useEffect } from 'react';
import {
    Palette, Upload, Layout, Image as ImageIcon, Save,
    RefreshCcw, Monitor, Smartphone, Globe, Lock
} from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';
import { HexColorPicker } from 'react-colorful'; // Assuming installed or use input type=color

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * TenantBrandingPanel - White-label customization
 * Features: Logo upload, color picking, font selection, preview
 */
export default function TenantBrandingPanel() {
    const [brand, setBrand] = useState(null);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [activeTab, setActiveTab] = useState('visual');
    const [previewMode, setPreviewMode] = useState('desktop');

    const { plan } = usePlan();
    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    // Enterprise/Fintech only
    const isAllowed = ['fintech', 'enterprise'].includes(plan?.plan) || plan?.is_trial;

    useEffect(() => {
        if (isAllowed) {
            fetchBranding();
        } else {
            setLoading(false);
        }
    }, [isAllowed]);

    const fetchBranding = async () => {
        try {
            const res = await fetch(`${API_URL}/tenant/branding`, { headers });
            if (res.ok) {
                const data = await res.json();
                setBrand(data);
            }
        } catch (e) {
            console.error('Branding fetch error:', e);
        } finally {
            setLoading(false);
        }
    };

    const handleSave = async () => {
        setSaving(true);
        try {
            const res = await fetch(`${API_URL}/tenant/branding`, {
                method: 'PUT',
                headers,
                body: JSON.stringify(brand)
            });

            if (res.ok) {
                toast.success('Branding updated successfully');
                // Force reload custom css/colors in real app
                window.location.reload();
            } else {
                toast.error('Failed to update branding');
            }
        } catch (e) {
            toast.error('Error saving branding');
        } finally {
            setSaving(false);
        }
    };

    const updateField = (field, value) => {
        setBrand(prev => ({ ...prev, [field]: value }));
    };

    if (!isAllowed) {
        return (
            <div className="bg-gradient-to-br from-slate-50 to-indigo-50 rounded-xl border-2 border-dashed border-indigo-200 p-8">
                <div className="text-center max-w-md mx-auto">
                    <div className="w-16 h-16 bg-indigo-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                        <Lock className="text-indigo-600" size={32} />
                    </div>
                    <h3 className="text-xl font-bold text-slate-800 mb-2">
                        White-Label Branding
                    </h3>
                    <p className="text-slate-600 mb-4">
                        Customize the platform with your own logo, colors, and domain.
                        Available on Fintech & Enterprise plans.
                    </p>
                    <button className="bg-indigo-600 text-white px-6 py-2 rounded-lg font-medium hover:bg-indigo-700 transition">
                        Upgrade Plan
                    </button>
                </div>
            </div>
        );
    }

    if (loading || !brand) {
        return <div className="p-12 text-center text-slate-500">Loading branding...</div>;
    }

    return (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Editor Column */}
            <div className="space-y-6">
                <div className="flex items-center justify-between">
                    <div>
                        <h2 className="text-xl font-bold text-slate-800">Branding & Customization</h2>
                        <p className="text-sm text-slate-500">Customize the look and feel of your tenant</p>
                    </div>
                    <button
                        onClick={handleSave}
                        disabled={saving}
                        className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700 transition disabled:opacity-50"
                    >
                        <Save size={18} /> {saving ? 'Saving...' : 'Save Changes'}
                    </button>
                </div>

                {/* Tabs */}
                <div className="flex border-b">
                    {[
                        { id: 'visual', label: 'Visual Identity', icon: Palette },
                        { id: 'company', label: 'Company Info', icon: Globe },
                        { id: 'email', label: 'Emails', icon: Layout }
                    ].map(tab => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id)}
                            className={`flex items-center gap-2 px-4 py-3 border-b-2 transition ${activeTab === tab.id
                                    ? 'border-indigo-600 text-indigo-600 font-medium'
                                    : 'border-transparent text-slate-500 hover:text-slate-700'
                                }`}
                        >
                            <tab.icon size={16} /> {tab.label}
                        </button>
                    ))}
                </div>

                <div className="bg-white rounded-xl border p-6 space-y-6">
                    {activeTab === 'visual' && (
                        <>
                            {/* Logo */}
                            <div>
                                <label className="block text-sm font-medium text-slate-700 mb-2">Logo URL</label>
                                <div className="flex gap-4">
                                    <div className="relative group w-24 h-24 bg-slate-50 border-2 border-dashed rounded-lg flex items-center justify-center overflow-hidden">
                                        {brand.logo_url ? (
                                            <img src={brand.logo_url} alt="Logo" className="w-full h-full object-contain p-2" />
                                        ) : (
                                            <ImageIcon className="text-slate-300" size={32} />
                                        )}
                                        <div className="absolute inset-0 bg-black/50 flex items-center justify-center opacity-0 group-hover:opacity-100 transition">
                                            <Upload className="text-white" size={24} />
                                        </div>
                                    </div>
                                    <div className="flex-1 space-y-3">
                                        <input
                                            type="text"
                                            value={brand.logo_url || ''}
                                            onChange={(e) => updateField('logo_url', e.target.value)}
                                            placeholder="https://example.com/logo.png"
                                            className="w-full px-3 py-2 border rounded-lg text-sm"
                                        />
                                        <input
                                            type="text"
                                            value={brand.favicon_url || ''}
                                            onChange={(e) => updateField('favicon_url', e.target.value)}
                                            placeholder="Favicon URL"
                                            className="w-full px-3 py-2 border rounded-lg text-sm"
                                        />
                                    </div>
                                </div>
                            </div>

                            {/* Colors */}
                            <div>
                                <h3 className="text-sm font-medium text-slate-900 mb-4">Brand Colors</h3>
                                <div className="grid grid-cols-2 gap-4">
                                    <ColorInput
                                        label="Primary"
                                        value={brand.primary_color}
                                        onChange={(v) => updateField('primary_color', v)}
                                    />
                                    <ColorInput
                                        label="Secondary"
                                        value={brand.secondary_color}
                                        onChange={(v) => updateField('secondary_color', v)}
                                    />
                                    <ColorInput
                                        label="Accent"
                                        value={brand.accent_color}
                                        onChange={(v) => updateField('accent_color', v)}
                                    />
                                    <ColorInput
                                        label="Background"
                                        value={brand.background_color}
                                        onChange={(v) => updateField('background_color', v)}
                                    />
                                </div>
                            </div>

                            {/* Fonts */}
                            <div>
                                <label className="block text-sm font-medium text-slate-700 mb-2">Font Family</label>
                                <select
                                    value={brand.font_family}
                                    onChange={(e) => updateField('font_family', e.target.value)}
                                    className="w-full px-3 py-2 border rounded-lg text-sm"
                                >
                                    <option value="Inter">Inter (Default)</option>
                                    <option value="Roboto">Roboto</option>
                                    <option value="Open Sans">Open Sans</option>
                                    <option value="Lato">Lato</option>
                                    <option value="Poppins">Poppins</option>
                                </select>
                            </div>
                        </>
                    )}

                    {activeTab === 'company' && (
                        <div className="space-y-4">
                            <InputGroup label="Company Name" value={brand.company_name} onChange={(v) => updateField('company_name', v)} />
                            <InputGroup label="Website" value={brand.company_website} onChange={(v) => updateField('company_website', v)} />
                            <InputGroup label="Support Email" value={brand.support_email} onChange={(v) => updateField('support_email', v)} />
                        </div>
                    )}

                    {activeTab === 'email' && (
                        <div className="space-y-4">
                            <div>
                                <label className="block text-sm font-medium text-slate-700 mb-2">Email Header HTML</label>
                                <textarea
                                    value={brand.email_header_html || ''}
                                    onChange={(e) => updateField('email_header_html', e.target.value)}
                                    rows={4}
                                    className="w-full px-3 py-2 border rounded-lg text-sm font-mono"
                                    placeholder="<div><img src='...' /></div>"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-slate-700 mb-2">Email Footer HTML</label>
                                <textarea
                                    value={brand.email_footer_html || ''}
                                    onChange={(e) => updateField('email_footer_html', e.target.value)}
                                    rows={4}
                                    className="w-full px-3 py-2 border rounded-lg text-sm font-mono"
                                    placeholder="<p>&copy; 2024 Your Company</p>"
                                />
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {/* Preview Column */}
            <div className="sticky top-6 h-fit">
                <div className="flex items-center justify-between mb-4">
                    <h3 className="font-bold text-slate-700">Live Preview</h3>
                    <div className="bg-white border rounded-lg p-1 flex">
                        <button
                            onClick={() => setPreviewMode('desktop')}
                            className={`p-1.5 rounded ${previewMode === 'desktop' ? 'bg-slate-100' : ''}`}
                        >
                            <Monitor size={16} />
                        </button>
                        <button
                            onClick={() => setPreviewMode('mobile')}
                            className={`p-1.5 rounded ${previewMode === 'mobile' ? 'bg-slate-100' : ''}`}
                        >
                            <Smartphone size={16} />
                        </button>
                    </div>
                </div>

                <div className={`bg-slate-100 rounded-xl border-4 border-slate-800 overflow-hidden shadow-2xl transition-all duration-300 ${previewMode === 'mobile' ? 'w-[320px] mx-auto' : 'w-full'
                    }`}>
                    {/* Mock Dashboard UI */}
                    <div
                        className="min-h-[500px]"
                        style={{ backgroundColor: brand.background_color, fontFamily: brand.font_family }}
                    >
                        {/* Header */}
                        <div className="bg-white border-b px-6 py-4 flex items-center justify-between">
                            <div className="flex items-center gap-3">
                                {brand.logo_url ? (
                                    <img src={brand.logo_url} className="h-8" alt="Logo" />
                                ) : (
                                    <div className="h-8 w-8 rounded bg-slate-200" />
                                )}
                                <span className="font-bold text-slate-800">{brand.company_name || 'Brand'}</span>
                            </div>
                            <div className="w-8 h-8 rounded-full bg-slate-100" />
                        </div>

                        {/* Content */}
                        <div className="p-6 space-y-6">
                            <div className="flex items-center justify-between">
                                <h1 className="text-2xl font-bold" style={{ color: brand.text_color }}>Dashboard</h1>
                                <button
                                    className="px-4 py-2 rounded-lg text-white font-medium shadow-sm transition-transform active:scale-95"
                                    style={{ backgroundColor: brand.primary_color }}
                                >
                                    Primary Action
                                </button>
                            </div>

                            {/* Cards */}
                            <div className="grid grid-cols-2 gap-4">
                                <div className="bg-white p-4 rounded-xl border shadow-sm">
                                    <div className="flex items-center gap-3 mb-2">
                                        <div className="p-2 rounded-lg" style={{ backgroundColor: `${brand.secondary_color}20` }}>
                                            <RefreshCcw size={16} style={{ color: brand.secondary_color }} />
                                        </div>
                                        <span className="text-sm text-slate-500">Revenue</span>
                                    </div>
                                    <p className="text-2xl font-bold" style={{ color: brand.text_color }}>$124,500</p>
                                </div>
                                <div className="bg-white p-4 rounded-xl border shadow-sm">
                                    <div className="flex items-center gap-3 mb-2">
                                        <div className="p-2 rounded-lg" style={{ backgroundColor: `${brand.accent_color}20` }}>
                                            <Monitor size={16} style={{ color: brand.accent_color }} />
                                        </div>
                                        <span className="text-sm text-slate-500">Active Users</span>
                                    </div>
                                    <p className="text-2xl font-bold" style={{ color: brand.text_color }}>1,234</p>
                                </div>
                            </div>

                            {/* Table Mock */}
                            <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
                                <div className="px-4 py-3 border-b bg-slate-50">
                                    <span className="text-sm font-medium">Recent Activity</span>
                                </div>
                                <div className="divide-y">
                                    {[1, 2, 3].map(i => (
                                        <div key={i} className="px-4 py-3 flex items-center justify-between text-sm">
                                            <span>User signed up</span>
                                            <span style={{ color: brand.secondary_color }}>Just now</span>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

function ColorInput({ label, value, onChange }) {
    return (
        <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">{label}</label>
            <div className="flex gap-2">
                <input
                    type="color"
                    value={value}
                    onChange={(e) => onChange(e.target.value)}
                    className="w-10 h-10 rounded cursor-pointer border-0 p-0"
                />
                <input
                    type="text"
                    value={value}
                    onChange={(e) => onChange(e.target.value)}
                    className="flex-1 px-3 py-2 border rounded-lg text-sm uppercase"
                />
            </div>
        </div>
    );
}

function InputGroup({ label, value, onChange }) {
    return (
        <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">{label}</label>
            <input
                type="text"
                value={value || ''}
                onChange={(e) => onChange(e.target.value)}
                className="w-full px-3 py-2 border rounded-lg text-sm"
            />
        </div>
    );
}
