import { useState, useEffect } from 'react';
import { Building, Plus, RefreshCw, Trash2, Star, CreditCard, X, ArrowUpRight, ArrowDownLeft, Lock } from 'lucide-react';
import { toast } from 'sonner';
import { usePlan } from './FeatureGate';
import { useNavigate } from 'react-router-dom';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * BankingPanel - Multi-account banking management
 * Features: Account list, add/remove, balances, transactions, simulation
 * Fintech Plan only
 */
export default function BankingPanel() {
    const [accounts, setAccounts] = useState([]);
    const [transactions, setTransactions] = useState([]);
    const [balance, setBalance] = useState(null);
    const [loading, setLoading] = useState(true);
    const [syncing, setSyncing] = useState(false);
    const [showAddModal, setShowAddModal] = useState(false);
    const [selectedAccount, setSelectedAccount] = useState(null);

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
            const [accRes, balRes, txRes] = await Promise.all([
                fetch(`${API_URL}/banks/accounts`, { headers }),
                fetch(`${API_URL}/banks/balance`, { headers }),
                fetch(`${API_URL}/banks/transactions`, { headers })
            ]);

            if (accRes.ok) setAccounts(await accRes.json());
            if (balRes.ok) setBalance(await balRes.json());
            if (txRes.ok) setTransactions(await txRes.json());
        } catch (e) {
            console.error('Banking error:', e);
        } finally {
            setLoading(false);
        }
    };

    const simulateSync = async () => {
        setSyncing(true);
        try {
            const res = await fetch(`${API_URL}/banks/simulate-sync`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                const data = await res.json();
                toast.success(`🏦 Synced! ${data.transactions_added} transactions added.`);
                fetchData();
            }
        } catch (e) {
            toast.error('Sync failed');
        } finally {
            setSyncing(false);
        }
    };

    const deleteAccount = async (accountId) => {
        if (!confirm('Delete this account? Transaction history will be lost.')) return;

        try {
            const res = await fetch(`${API_URL}/banks/accounts/${accountId}`, {
                method: 'DELETE',
                headers
            });
            if (res.ok) {
                toast.success('Account deleted');
                fetchData();
            }
        } catch (e) {
            toast.error('Failed to delete');
        }
    };

    const setPrimary = async (accountId) => {
        try {
            await fetch(`${API_URL}/banks/accounts/${accountId}`, {
                method: 'PUT',
                headers,
                body: JSON.stringify({ is_primary: true })
            });
            fetchData();
        } catch (e) {
            console.error(e);
        }
    };

    // Locked state for non-Fintech plans
    if (!isFintechPlan) {
        return (
            <div className="bg-gradient-to-br from-slate-50 to-purple-50 rounded-xl border-2 border-dashed border-purple-200 p-8">
                <div className="text-center max-w-md mx-auto">
                    <div className="w-16 h-16 bg-purple-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                        <Lock className="text-purple-600" size={32} />
                    </div>
                    <h3 className="text-xl font-bold text-slate-800 mb-2">
                        Banking Sync
                    </h3>
                    <p className="text-slate-600 mb-4">
                        Connect your real cash sources to your inventory decisions.
                        Available in the Fintech Plan.
                    </p>
                    <p className="text-sm text-slate-500 mb-6">
                        Multi-account • Real-time balances • Transaction history • Plaid/TrueLayer ready
                    </p>
                    <button
                        onClick={() => navigate('/upgrade')}
                        className="bg-purple-600 hover:bg-purple-700 text-white px-6 py-3 rounded-xl font-medium transition"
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
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-600"></div>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Balance Overview */}
            <div className="bg-gradient-to-r from-purple-600 to-indigo-600 rounded-xl p-6 text-white">
                <div className="flex items-center justify-between mb-4">
                    <div>
                        <p className="text-purple-100 text-sm">Total Cash Position</p>
                        <p className="text-4xl font-bold">
                            €{(balance?.total_balance || 0).toLocaleString('de-DE', { minimumFractionDigits: 2 })}
                        </p>
                    </div>
                    <div className="text-right">
                        <p className="text-purple-100 text-sm">{balance?.account_count || 0} accounts connected</p>
                        <button
                            onClick={simulateSync}
                            disabled={syncing || accounts.length === 0}
                            className="mt-2 bg-white/20 hover:bg-white/30 px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 transition disabled:opacity-50"
                        >
                            <RefreshCw size={14} className={syncing ? 'animate-spin' : ''} />
                            {syncing ? 'Syncing...' : 'Simulate Sync'}
                        </button>
                    </div>
                </div>

                {/* Balance Breakdown */}
                {balance?.breakdown?.length > 0 && (
                    <div className="flex gap-4 pt-4 border-t border-white/20">
                        {balance.breakdown.map(acc => (
                            <div key={acc.id} className="flex-1 bg-white/10 rounded-lg p-3">
                                <p className="text-sm text-purple-100">{acc.name}</p>
                                <p className="font-bold">€{acc.balance.toLocaleString('de-DE', { minimumFractionDigits: 2 })}</p>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Accounts List */}
            <div className="bg-white rounded-xl border p-6">
                <div className="flex items-center justify-between mb-4">
                    <h3 className="font-bold text-slate-800">Bank Accounts</h3>
                    <button
                        onClick={() => setShowAddModal(true)}
                        className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 transition"
                    >
                        <Plus size={16} /> Add Account
                    </button>
                </div>

                {accounts.length === 0 ? (
                    <div className="text-center py-8 text-slate-500">
                        <Building className="mx-auto mb-2 text-slate-300" size={40} />
                        <p>No accounts connected yet</p>
                        <p className="text-sm">Add your first bank account to get started</p>
                    </div>
                ) : (
                    <div className="space-y-3">
                        {accounts.map(account => (
                            <div
                                key={account.id}
                                className={`flex items-center justify-between p-4 rounded-xl border-2 transition cursor-pointer ${selectedAccount === account.id
                                    ? 'border-purple-300 bg-purple-50'
                                    : 'border-slate-100 hover:border-slate-200'
                                    }`}
                                onClick={() => setSelectedAccount(selectedAccount === account.id ? null : account.id)}
                            >
                                <div className="flex items-center gap-4">
                                    <div className="w-12 h-12 bg-gradient-to-br from-purple-100 to-indigo-100 rounded-xl flex items-center justify-center">
                                        <Building className="text-purple-600" size={24} />
                                    </div>
                                    <div>
                                        <div className="flex items-center gap-2">
                                            <p className="font-bold text-slate-800">{account.name}</p>
                                            {account.is_primary && (
                                                <span className="bg-amber-100 text-amber-700 text-xs px-2 py-0.5 rounded-full font-medium flex items-center gap-1">
                                                    <Star size={10} className="fill-current" /> Primary
                                                </span>
                                            )}
                                        </div>
                                        <p className="text-sm text-slate-500">
                                            {account.provider === 'manual' ? 'Manual Entry' :
                                                account.provider === 'mock' ? 'Mock Bank' :
                                                    account.institution_name || account.provider}
                                        </p>
                                    </div>
                                </div>

                                <div className="flex items-center gap-4">
                                    <div className="text-right">
                                        <p className="font-bold text-lg text-slate-800">
                                            €{account.balance.toLocaleString('de-DE', { minimumFractionDigits: 2 })}
                                        </p>
                                        {account.last_sync && (
                                            <p className="text-xs text-slate-400">
                                                Synced {new Date(account.last_sync).toLocaleDateString()}
                                            </p>
                                        )}
                                    </div>

                                    <div className="flex gap-1">
                                        {!account.is_primary && (
                                            <button
                                                onClick={(e) => { e.stopPropagation(); setPrimary(account.id); }}
                                                className="p-2 text-slate-400 hover:text-amber-500 transition"
                                                title="Set as primary"
                                            >
                                                <Star size={16} />
                                            </button>
                                        )}
                                        <button
                                            onClick={(e) => { e.stopPropagation(); deleteAccount(account.id); }}
                                            className="p-2 text-slate-400 hover:text-red-500 transition"
                                            title="Delete account"
                                        >
                                            <Trash2 size={16} />
                                        </button>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Transactions */}
            <div className="bg-white rounded-xl border p-6">
                <h3 className="font-bold text-slate-800 mb-4">Recent Transactions</h3>

                {transactions.length === 0 ? (
                    <div className="text-center py-8 text-slate-500">
                        <CreditCard className="mx-auto mb-2 text-slate-300" size={40} />
                        <p>No transactions yet</p>
                        <p className="text-sm">Use "Simulate Sync" to generate test data</p>
                    </div>
                ) : (
                    <div className="space-y-2 max-h-80 overflow-y-auto">
                        {transactions.filter(tx => !selectedAccount || tx.account_id === selectedAccount).slice(0, 20).map(tx => (
                            <div key={tx.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-50 hover:bg-slate-100 transition">
                                <div className="flex items-center gap-3">
                                    <div className={`w-8 h-8 rounded-full flex items-center justify-center ${tx.type === 'credit' ? 'bg-green-100' : 'bg-red-100'
                                        }`}>
                                        {tx.type === 'credit' ? (
                                            <ArrowDownLeft className="text-green-600" size={16} />
                                        ) : (
                                            <ArrowUpRight className="text-red-600" size={16} />
                                        )}
                                    </div>
                                    <div>
                                        <p className="font-medium text-slate-700 text-sm">{tx.description || 'Transaction'}</p>
                                        <p className="text-xs text-slate-400">{tx.category} • {new Date(tx.date).toLocaleDateString()}</p>
                                    </div>
                                </div>
                                <p className={`font-bold ${tx.type === 'credit' ? 'text-green-600' : 'text-red-600'}`}>
                                    {tx.type === 'credit' ? '+' : '-'}€{tx.amount.toLocaleString('de-DE', { minimumFractionDigits: 2 })}
                                </p>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Add Account Modal */}
            {showAddModal && (
                <AddAccountModal
                    onClose={() => setShowAddModal(false)}
                    onSuccess={() => {
                        setShowAddModal(false);
                        fetchData();
                    }}
                    headers={headers}
                />
            )}
        </div>
    );
}


// ============================================
// ADD ACCOUNT MODAL
// ============================================

function AddAccountModal({ onClose, onSuccess, headers }) {
    const [mode, setMode] = useState('select'); // select | manual | connecting
    const [name, setName] = useState('');
    const [balance, setBalance] = useState('');
    const [provider, setProvider] = useState('manual');
    const [saving, setSaving] = useState(false);
    const [connectionStatus, setConnectionStatus] = useState(null);

    // Check provider availability
    useEffect(() => {
        const checkStatus = async () => {
            try {
                const res = await fetch(`${API_URL}/banks/connection-status`, { headers });
                if (res.ok) {
                    setConnectionStatus(await res.json());
                }
            } catch (e) {
                console.error(e);
            }
        };
        checkStatus();
    }, []);

    const connectRealBank = async (providerType) => {
        setMode('connecting');
        try {
            const res = await fetch(`${API_URL}/banks/link-token?provider=${providerType}`, { headers });
            const data = await res.json();

            if (data.demo_mode) {
                toast.info(`${providerType} not configured. Using demo mode.`);
                setMode('select');
                return;
            }

            if (providerType === 'plaid' && data.link_token) {
                // Would integrate with Plaid Link SDK
                toast.info('Plaid Link would open here. Demo: creating mock account.');
                // For demo, create a mock account
                await createMockRealAccount(providerType);
            } else if (providerType === 'truelayer' && data.auth_url) {
                // Redirect to TrueLayer auth
                toast.info('TrueLayer auth would redirect here. Demo: creating mock account.');
                await createMockRealAccount(providerType);
            }
        } catch (e) {
            toast.error('Connection failed');
            setMode('select');
        }
    };

    const createMockRealAccount = async (providerType) => {
        // Demo: simulate account connection
        const res = await fetch(`${API_URL}/banks/accounts`, {
            method: 'POST',
            headers,
            body: JSON.stringify({
                name: `${providerType === 'plaid' ? 'Plaid' : 'TrueLayer'} Connected Account`,
                balance: Math.floor(Math.random() * 50000) + 5000,
                provider: providerType,
                institution_name: providerType === 'plaid' ? 'Santander (Demo)' : 'BBVA (Demo)'
            })
        });
        if (res.ok) {
            toast.success(`🏦 ${providerType} account connected!`);
            onSuccess();
        } else {
            toast.error('Failed to create account');
            setMode('select');
        }
    };

    const handleManualSubmit = async (e) => {
        e.preventDefault();
        if (!name.trim()) return;

        setSaving(true);
        try {
            const res = await fetch(`${API_URL}/banks/accounts`, {
                method: 'POST',
                headers,
                body: JSON.stringify({
                    name: name.trim(),
                    balance: parseFloat(balance) || 0,
                    provider
                })
            });
            if (res.ok) {
                toast.success('Account created!');
                onSuccess();
            }
        } catch (e) {
            toast.error('Failed to create account');
        } finally {
            setSaving(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl max-w-md w-full shadow-xl">
                <div className="flex items-center justify-between p-6 border-b">
                    <h3 className="font-bold text-lg text-slate-800">
                        {mode === 'connecting' ? 'Connecting...' :
                            mode === 'manual' ? 'Add Manual Account' :
                                'Add Bank Account'}
                    </h3>
                    <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
                        <X size={20} />
                    </button>
                </div>

                {mode === 'connecting' && (
                    <div className="p-8 text-center">
                        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto mb-4"></div>
                        <p className="text-slate-600">Connecting to your bank...</p>
                    </div>
                )}

                {mode === 'select' && (
                    <div className="p-6 space-y-3">
                        {/* Real Banking Options */}
                        <div className="space-y-2">
                            <p className="text-sm font-medium text-slate-700 mb-2">🏦 Connect Real Bank</p>

                            <button
                                onClick={() => connectRealBank('plaid')}
                                className="w-full p-4 rounded-xl border-2 border-emerald-200 bg-gradient-to-r from-emerald-50 to-teal-50 hover:border-emerald-400 transition text-left flex items-center gap-4"
                            >
                                <div className="w-12 h-12 bg-emerald-100 rounded-xl flex items-center justify-center text-2xl">
                                    🔗
                                </div>
                                <div className="flex-1">
                                    <p className="font-bold text-emerald-800">Plaid</p>
                                    <p className="text-sm text-emerald-600">US, Canada, UK, EU banks</p>
                                </div>
                                {connectionStatus?.providers?.plaid?.configured ? (
                                    <span className="text-xs bg-emerald-100 text-emerald-700 px-2 py-1 rounded-full">Ready</span>
                                ) : (
                                    <span className="text-xs bg-amber-100 text-amber-700 px-2 py-1 rounded-full">Demo</span>
                                )}
                            </button>

                            <button
                                onClick={() => connectRealBank('truelayer')}
                                className="w-full p-4 rounded-xl border-2 border-blue-200 bg-gradient-to-r from-blue-50 to-indigo-50 hover:border-blue-400 transition text-left flex items-center gap-4"
                            >
                                <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center text-2xl">
                                    🌐
                                </div>
                                <div className="flex-1">
                                    <p className="font-bold text-blue-800">TrueLayer</p>
                                    <p className="text-sm text-blue-600">UK, EU Open Banking</p>
                                </div>
                                {connectionStatus?.providers?.truelayer?.configured ? (
                                    <span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-full">Ready</span>
                                ) : (
                                    <span className="text-xs bg-amber-100 text-amber-700 px-2 py-1 rounded-full">Demo</span>
                                )}
                            </button>
                        </div>

                        <div className="relative py-3">
                            <div className="absolute inset-0 flex items-center">
                                <div className="w-full border-t border-slate-200"></div>
                            </div>
                            <div className="relative flex justify-center">
                                <span className="px-3 bg-white text-sm text-slate-400">or</span>
                            </div>
                        </div>

                        {/* Manual Options */}
                        <div className="grid grid-cols-2 gap-2">
                            <button
                                onClick={() => { setProvider('manual'); setMode('manual'); }}
                                className="p-4 rounded-xl border-2 border-slate-200 hover:border-slate-300 transition text-left"
                            >
                                <p className="font-medium text-slate-700">✏️ Manual Entry</p>
                                <p className="text-xs text-slate-500">Enter balance yourself</p>
                            </button>
                            <button
                                onClick={() => { setProvider('mock'); setMode('manual'); }}
                                className="p-4 rounded-xl border-2 border-slate-200 hover:border-slate-300 transition text-left"
                            >
                                <p className="font-medium text-slate-700">🎭 Mock Bank</p>
                                <p className="text-xs text-slate-500">Simulated data</p>
                            </button>
                        </div>
                    </div>
                )}

                {mode === 'manual' && (
                    <form onSubmit={handleManualSubmit} className="p-6 space-y-4">
                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Account Name</label>
                            <input
                                type="text"
                                value={name}
                                onChange={(e) => setName(e.target.value)}
                                placeholder="Main Business Account"
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500"
                                required
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-slate-700 mb-1">Starting Balance (€)</label>
                            <input
                                type="number"
                                value={balance}
                                onChange={(e) => setBalance(e.target.value)}
                                placeholder="10000"
                                step="0.01"
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-purple-500"
                            />
                        </div>

                        <div className="flex gap-2">
                            <button
                                type="button"
                                onClick={() => setMode('select')}
                                className="flex-1 py-3 border border-slate-200 text-slate-700 rounded-xl font-medium hover:bg-slate-50 transition"
                            >
                                Back
                            </button>
                            <button
                                type="submit"
                                disabled={saving || !name.trim()}
                                className="flex-1 bg-purple-600 hover:bg-purple-700 text-white py-3 rounded-xl font-medium transition disabled:opacity-50"
                            >
                                {saving ? 'Creating...' : 'Add Account'}
                            </button>
                        </div>
                    </form>
                )}
            </div>
        </div>
    );
}

