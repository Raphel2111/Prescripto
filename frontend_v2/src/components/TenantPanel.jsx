import { useState, useEffect, createContext, useContext } from 'react';
import {
    Building2, Users, Plus, Settings, ChevronDown, Check,
    UserPlus, Crown, Eye, Edit, Trash2, X, Mail, Lock
} from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';
import { useNavigate } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

// ============================================
// TENANT CONTEXT
// ============================================

const TenantContext = createContext(null);

export function TenantProvider({ children }) {
    const [tenants, setTenants] = useState([]);
    const [activeTenant, setActiveTenant] = useState(null);
    const [loading, setLoading] = useState(true);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    useEffect(() => {
        fetchTenants();
    }, []);

    const fetchTenants = async () => {
        try {
            const [tenantsRes, activeRes] = await Promise.all([
                fetch(`${API_URL}/tenants`, { headers }),
                fetch(`${API_URL}/tenants/active`, { headers })
            ]);

            if (tenantsRes.ok) setTenants(await tenantsRes.json());
            if (activeRes.ok) {
                const active = await activeRes.json();
                setActiveTenant(active);
            }
        } catch (e) {
            console.error('Tenant fetch error:', e);
        } finally {
            setLoading(false);
        }
    };

    const switchTenant = async (tenantId) => {
        try {
            const res = await fetch(`${API_URL}/tenants/${tenantId}/switch`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                const data = await res.json();
                setActiveTenant({
                    id: tenantId,
                    name: data.tenant_name,
                    role: data.role
                });
                toast.success(`Switched to ${data.tenant_name}`);
                // Refresh page to reload scoped data
                window.location.reload();
            }
        } catch (e) {
            toast.error('Failed to switch tenant');
        }
    };

    return (
        <TenantContext.Provider value={{ tenants, activeTenant, loading, fetchTenants, switchTenant }}>
            {children}
        </TenantContext.Provider>
    );
}

export function useTenant() {
    return useContext(TenantContext);
}


// ============================================
// TENANT SELECTOR (Dropdown)
// ============================================

export function TenantSelector() {
    const { tenants, activeTenant, switchTenant } = useTenant();
    const [open, setOpen] = useState(false);

    if (!tenants || tenants.length === 0) return null;

    return (
        <div className="relative">
            <button
                onClick={() => setOpen(!open)}
                className="flex items-center gap-2 px-3 py-2 bg-white border rounded-lg hover:bg-slate-50 transition"
            >
                <Building2 size={16} className="text-slate-500" />
                <span className="text-sm font-medium text-slate-700">
                    {activeTenant?.name || 'Select Tenant'}
                </span>
                <ChevronDown size={14} className={`text-slate-400 transition ${open ? 'rotate-180' : ''}`} />
            </button>

            {open && (
                <>
                    <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
                    <div className="absolute top-full mt-1 left-0 bg-white border rounded-lg shadow-xl z-50 min-w-[200px]">
                        {tenants.map(tenant => (
                            <button
                                key={tenant.id}
                                onClick={() => { switchTenant(tenant.id); setOpen(false); }}
                                className={`w-full flex items-center justify-between px-4 py-2 text-left hover:bg-slate-50 first:rounded-t-lg last:rounded-b-lg ${tenant.id === activeTenant?.id ? 'bg-purple-50' : ''
                                    }`}
                            >
                                <div className="flex items-center gap-2">
                                    <Building2 size={14} className="text-slate-400" />
                                    <span className="text-sm text-slate-700">{tenant.name}</span>
                                </div>
                                {tenant.id === activeTenant?.id && (
                                    <Check size={14} className="text-purple-600" />
                                )}
                            </button>
                        ))}
                    </div>
                </>
            )}
        </div>
    );
}


// ============================================
// TENANT PANEL (Full Management)
// ============================================

export default function TenantPanel() {
    const [tenants, setTenants] = useState([]);
    const [members, setMembers] = useState([]);
    const [activeTenantDetails, setActiveTenantDetails] = useState(null);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState('tenants');
    const [showCreateModal, setShowCreateModal] = useState(false);
    const [showInviteModal, setShowInviteModal] = useState(false);

    const { plan } = usePlan();
    const navigate = useNavigate();
    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    const isFintechPlan = plan?.plan === 'fintech' || plan?.is_trial;

    useEffect(() => {
        if (isFintechPlan) {
            fetchData();
        } else {
            setLoading(false);
        }
    }, [isFintechPlan]);

    const fetchData = async () => {
        try {
            const tenantsRes = await fetch(`${API_URL}/tenants`, { headers });
            if (tenantsRes.ok) {
                const data = await tenantsRes.json();
                setTenants(data);

                // Get active tenant details
                const active = data.find(t => t.is_active);
                if (active) {
                    const detailsRes = await fetch(`${API_URL}/tenants/${active.id}`, { headers });
                    if (detailsRes.ok) setActiveTenantDetails(await detailsRes.json());

                    const membersRes = await fetch(`${API_URL}/tenants/${active.id}/members`, { headers });
                    if (membersRes.ok) setMembers(await membersRes.json());
                }
            }
        } catch (e) {
            console.error('Tenant error:', e);
        } finally {
            setLoading(false);
        }
    };

    const switchTenant = async (tenantId) => {
        try {
            const res = await fetch(`${API_URL}/tenants/${tenantId}/switch`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                toast.success('Tenant switched');
                fetchData();
            }
        } catch (e) {
            toast.error('Failed to switch');
        }
    };

    const removeMember = async (memberId) => {
        if (!confirm('Remove this member?')) return;
        if (!activeTenantDetails) return;

        try {
            const res = await fetch(`${API_URL}/tenants/${activeTenantDetails.id}/members/${memberId}`, {
                method: 'DELETE',
                headers
            });
            if (res.ok) {
                toast.success('Member removed');
                fetchData();
            }
        } catch (e) {
            toast.error('Failed to remove');
        }
    };

    // Locked state
    if (!isFintechPlan) {
        return (
            <div className="bg-gradient-to-br from-slate-50 to-blue-50 rounded-xl border-2 border-dashed border-blue-200 p-8">
                <div className="text-center max-w-md mx-auto">
                    <div className="w-16 h-16 bg-blue-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                        <Lock className="text-blue-600" size={32} />
                    </div>
                    <h3 className="text-xl font-bold text-slate-800 mb-2">
                        Multi-Tenant for Agencies
                    </h3>
                    <p className="text-slate-600 mb-4">
                        Gestiona múltiples clientes con aislamiento de datos completo.
                    </p>
                    <p className="text-sm text-slate-500 mb-6">
                        Role-Based Access • Data Isolation • Per-Tenant Billing
                    </p>
                    <button
                        onClick={() => navigate('/upgrade')}
                        className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-xl font-medium transition"
                    >
                        Upgrade to Fintech Plan
                    </button>
                </div>
            </div>
        );
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center py-12">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center">
                        <Building2 className="text-white" size={24} />
                    </div>
                    <div>
                        <h2 className="text-xl font-bold text-slate-800">Tenants</h2>
                        <p className="text-sm text-slate-500">
                            {tenants.length} tenant{tenants.length !== 1 ? 's' : ''}
                        </p>
                    </div>
                </div>
                <button
                    onClick={() => setShowCreateModal(true)}
                    className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 transition"
                >
                    <Plus size={16} /> New Tenant
                </button>
            </div>

            {/* Tab Navigation */}
            <div className="flex gap-2 border-b">
                {[
                    { key: 'tenants', label: 'Tenants', icon: Building2 },
                    { key: 'members', label: 'Members', icon: Users }
                ].map(tab => (
                    <button
                        key={tab.key}
                        onClick={() => setActiveTab(tab.key)}
                        className={`flex items-center gap-2 px-4 py-2 font-medium border-b-2 -mb-[2px] transition ${activeTab === tab.key
                                ? 'border-blue-600 text-blue-600'
                                : 'border-transparent text-slate-500 hover:text-slate-700'
                            }`}
                    >
                        <tab.icon size={16} /> {tab.label}
                    </button>
                ))}
            </div>

            {/* Tenants Tab */}
            {activeTab === 'tenants' && (
                <div className="grid gap-4">
                    {tenants.length === 0 ? (
                        <div className="text-center py-12 text-slate-500">
                            <Building2 className="mx-auto mb-2 text-slate-300" size={40} />
                            <p>No tenants yet</p>
                            <p className="text-sm">Create your first tenant to start managing clients</p>
                        </div>
                    ) : (
                        tenants.map(tenant => (
                            <div
                                key={tenant.id}
                                className={`bg-white rounded-xl border-2 p-4 transition cursor-pointer hover:border-blue-300 ${tenant.is_active ? 'border-blue-500 bg-blue-50/50' : 'border-slate-200'
                                    }`}
                                onClick={() => switchTenant(tenant.id)}
                            >
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-4">
                                        <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${tenant.is_active ? 'bg-blue-100' : 'bg-slate-100'
                                            }`}>
                                            <Building2 className={tenant.is_active ? 'text-blue-600' : 'text-slate-400'} size={24} />
                                        </div>
                                        <div>
                                            <div className="flex items-center gap-2">
                                                <p className="font-bold text-slate-800">{tenant.name}</p>
                                                {tenant.is_owner && (
                                                    <Crown size={14} className="text-amber-500" />
                                                )}
                                                {tenant.is_active && (
                                                    <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full">
                                                        Active
                                                    </span>
                                                )}
                                            </div>
                                            <p className="text-sm text-slate-500">
                                                {tenant.role} • {tenant.plan}
                                            </p>
                                        </div>
                                    </div>
                                    <div className="flex items-center gap-2">
                                        <span className={`text-xs px-2 py-1 rounded-full ${tenant.role === 'admin' ? 'bg-purple-100 text-purple-700' :
                                                tenant.role === 'manager' ? 'bg-blue-100 text-blue-700' :
                                                    'bg-slate-100 text-slate-600'
                                            }`}>
                                            {tenant.role}
                                        </span>
                                    </div>
                                </div>
                            </div>
                        ))
                    )}
                </div>
            )}

            {/* Members Tab */}
            {activeTab === 'members' && activeTenantDetails && (
                <div className="space-y-4">
                    <div className="flex items-center justify-between">
                        <div>
                            <h3 className="font-bold text-slate-800">{activeTenantDetails.name} Members</h3>
                            <p className="text-sm text-slate-500">
                                {activeTenantDetails.member_count} / {activeTenantDetails.max_users} users
                            </p>
                        </div>
                        {['admin', 'manager'].includes(activeTenantDetails.role) && (
                            <button
                                onClick={() => setShowInviteModal(true)}
                                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm flex items-center gap-2"
                            >
                                <UserPlus size={16} /> Invite
                            </button>
                        )}
                    </div>

                    <div className="bg-white rounded-xl border divide-y">
                        {members.map(member => (
                            <div key={member.id} className="flex items-center justify-between p-4">
                                <div className="flex items-center gap-3">
                                    <div className="w-10 h-10 bg-slate-100 rounded-full flex items-center justify-center">
                                        <span className="text-slate-600 font-medium">
                                            {member.email[0].toUpperCase()}
                                        </span>
                                    </div>
                                    <div>
                                        <p className="font-medium text-slate-800">{member.name || member.email}</p>
                                        <p className="text-xs text-slate-500">{member.email}</p>
                                    </div>
                                </div>
                                <div className="flex items-center gap-2">
                                    <span className={`text-xs px-2 py-1 rounded-full ${member.role === 'admin' ? 'bg-purple-100 text-purple-700' :
                                            member.role === 'manager' ? 'bg-blue-100 text-blue-700' :
                                                'bg-slate-100 text-slate-600'
                                        }`}>
                                        {member.role === 'admin' && <Crown className="inline mr-1" size={10} />}
                                        {member.role}
                                    </span>
                                    {activeTenantDetails.role === 'admin' && member.role !== 'admin' && (
                                        <button
                                            onClick={() => removeMember(member.id)}
                                            className="p-1 text-slate-400 hover:text-red-500"
                                        >
                                            <Trash2 size={14} />
                                        </button>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Create Modal */}
            {showCreateModal && (
                <CreateTenantModal
                    onClose={() => setShowCreateModal(false)}
                    onSuccess={() => { setShowCreateModal(false); fetchData(); }}
                    headers={headers}
                />
            )}

            {/* Invite Modal */}
            {showInviteModal && activeTenantDetails && (
                <InviteMemberModal
                    tenantId={activeTenantDetails.id}
                    onClose={() => setShowInviteModal(false)}
                    onSuccess={() => { setShowInviteModal(false); fetchData(); }}
                    headers={headers}
                />
            )}
        </div>
    );
}


// ============================================
// CREATE TENANT MODAL
// ============================================

function CreateTenantModal({ onClose, onSuccess, headers }) {
    const [name, setName] = useState('');
    const [creating, setCreating] = useState(false);

    const handleCreate = async () => {
        if (!name.trim()) return;
        setCreating(true);

        try {
            const res = await fetch(`${API_URL}/tenants`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ name: name.trim() })
            });
            if (res.ok) {
                toast.success('Tenant created');
                onSuccess();
            } else {
                const err = await res.json();
                toast.error(err.detail || 'Failed to create');
            }
        } catch (e) {
            toast.error('Failed to create tenant');
        } finally {
            setCreating(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl max-w-md w-full shadow-xl">
                <div className="flex items-center justify-between p-6 border-b">
                    <h3 className="font-bold text-lg text-slate-800">Create Tenant</h3>
                    <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
                        <X size={20} />
                    </button>
                </div>
                <div className="p-6 space-y-4">
                    <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Tenant Name</label>
                        <input
                            type="text"
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            placeholder="Acme Agency..."
                            className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                        />
                    </div>
                    <button
                        onClick={handleCreate}
                        disabled={creating || !name.trim()}
                        className="w-full bg-blue-600 hover:bg-blue-700 text-white py-3 rounded-xl font-medium disabled:opacity-50"
                    >
                        {creating ? 'Creating...' : 'Create Tenant'}
                    </button>
                </div>
            </div>
        </div>
    );
}


// ============================================
// INVITE MEMBER MODAL
// ============================================

function InviteMemberModal({ tenantId, onClose, onSuccess, headers }) {
    const [email, setEmail] = useState('');
    const [role, setRole] = useState('viewer');
    const [inviting, setInviting] = useState(false);
    const [inviteLink, setInviteLink] = useState(null);

    const handleInvite = async () => {
        if (!email.trim()) return;
        setInviting(true);

        try {
            const res = await fetch(`${API_URL}/tenants/${tenantId}/invite`, {
                method: 'POST',
                headers,
                body: JSON.stringify({ email: email.trim(), role })
            });
            if (res.ok) {
                const data = await res.json();
                setInviteLink(data.token);
                toast.success('Invitation sent');
            } else {
                const err = await res.json();
                toast.error(err.detail || 'Failed to invite');
            }
        } catch (e) {
            toast.error('Failed to send invite');
        } finally {
            setInviting(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl max-w-md w-full shadow-xl">
                <div className="flex items-center justify-between p-6 border-b">
                    <h3 className="font-bold text-lg text-slate-800">
                        {inviteLink ? '✉️ Invitation Sent!' : 'Invite Member'}
                    </h3>
                    <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
                        <X size={20} />
                    </button>
                </div>
                {inviteLink ? (
                    <div className="p-6 space-y-4">
                        <p className="text-slate-600">
                            Share this invite token with {email}:
                        </p>
                        <div className="bg-slate-100 p-3 rounded-lg font-mono text-sm break-all">
                            {inviteLink}
                        </div>
                        <button
                            onClick={onSuccess}
                            className="w-full bg-slate-100 hover:bg-slate-200 text-slate-700 py-3 rounded-xl font-medium"
                        >
                            Done
                        </button>
                    </div>
                ) : (
                    <div className="p-6 space-y-4">
                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Email</label>
                            <input
                                type="email"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                placeholder="member@company.com"
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                            />
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Role</label>
                            <select
                                value={role}
                                onChange={(e) => setRole(e.target.value)}
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                            >
                                <option value="viewer">Viewer (read only)</option>
                                <option value="manager">Manager (read/write)</option>
                                <option value="admin">Admin (full access)</option>
                            </select>
                        </div>
                        <button
                            onClick={handleInvite}
                            disabled={inviting || !email.trim()}
                            className="w-full bg-blue-600 hover:bg-blue-700 text-white py-3 rounded-xl font-medium disabled:opacity-50"
                        >
                            {inviting ? 'Sending...' : 'Send Invitation'}
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}
