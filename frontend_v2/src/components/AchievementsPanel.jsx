import { useState, useEffect } from 'react';
import { Award, Star, Lock, Trophy, X, Sparkles } from 'lucide-react';
import { toast } from 'sonner';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

// Badge icon mapping
const BADGE_ICONS = {
    safe_starter: '🟢',
    smart_saver: '💰',
    risk_dodger: '🛡️',
    cash_king: '👑',
    forecast_pro: '📊',
    decision_master: '🎯'
};

/**
 * AchievementsPanel - Display user badges and progress
 * "Not empty gamification - reinforcement of correct financial decisions."
 */
export default function AchievementsPanel() {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [selectedBadge, setSelectedBadge] = useState(null);
    const [checking, setChecking] = useState(false);

    const token = localStorage.getItem('prescripto_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };

    useEffect(() => {
        fetchBadges();
    }, []);

    const fetchBadges = async () => {
        try {
            const res = await fetch(`${API_URL}/badges`, { headers });
            if (res.ok) {
                setData(await res.json());
            }
        } catch (e) {
            console.error('Badges error:', e);
        } finally {
            setLoading(false);
        }
    };

    const checkBadges = async () => {
        setChecking(true);
        try {
            const res = await fetch(`${API_URL}/badges/check`, {
                method: 'POST',
                headers
            });
            if (res.ok) {
                const result = await res.json();
                if (result.newly_awarded?.length > 0) {
                    result.newly_awarded.forEach(badge => {
                        toast.success(`🎉 ${badge.action === 'unlocked' ? 'Badge Unlocked' : 'Badge Upgraded'}: ${badge.name}`);
                    });
                } else {
                    toast.info('No new badges to award');
                }
                fetchBadges();
            }
        } catch (e) {
            toast.error('Failed to check badges');
        } finally {
            setChecking(false);
        }
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center py-12">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-amber-600"></div>
            </div>
        );
    }

    const badges = data?.badges || [];
    const stats = data?.stats || {};

    return (
        <div className="space-y-6">
            {/* Stats Header */}
            <div className="bg-gradient-to-r from-amber-500 via-orange-500 to-red-500 rounded-xl p-6 text-white">
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <div className="w-16 h-16 bg-white/20 rounded-2xl flex items-center justify-center">
                            <Trophy size={32} />
                        </div>
                        <div>
                            <h2 className="text-2xl font-bold">Achievements</h2>
                            <p className="text-amber-100">
                                {stats.unlocked || 0} of {stats.total || 6} badges unlocked
                            </p>
                        </div>
                    </div>

                    <div className="text-right">
                        <div className="text-3xl font-bold">
                            {Math.round(stats.completion_percent || 0)}%
                        </div>
                        <button
                            onClick={checkBadges}
                            disabled={checking}
                            className="mt-2 bg-white/20 hover:bg-white/30 px-4 py-1 rounded-lg text-sm transition disabled:opacity-50"
                        >
                            {checking ? 'Checking...' : 'Check for new badges'}
                        </button>
                    </div>
                </div>

                {/* Progress bar */}
                <div className="mt-4 bg-white/20 rounded-full h-2 overflow-hidden">
                    <div
                        className="h-full bg-white transition-all duration-500"
                        style={{ width: `${stats.completion_percent || 0}%` }}
                    />
                </div>
            </div>

            {/* Badge Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {badges.map(badge => (
                    <BadgeCard
                        key={badge.type}
                        badge={badge}
                        onClick={() => setSelectedBadge(badge)}
                    />
                ))}
            </div>

            {/* Badge Detail Modal */}
            {selectedBadge && (
                <BadgeModal
                    badge={selectedBadge}
                    onClose={() => setSelectedBadge(null)}
                />
            )}
        </div>
    );
}


// ============================================
// BADGE CARD
// ============================================

function BadgeCard({ badge, onClick }) {
    const isUnlocked = badge.unlocked;
    const progress = badge.progress || 0;

    return (
        <div
            onClick={onClick}
            className={`relative p-5 rounded-xl border-2 cursor-pointer transition-all hover:scale-105 ${isUnlocked
                    ? 'border-amber-200 bg-gradient-to-br from-amber-50 to-orange-50 shadow-lg'
                    : 'border-slate-200 bg-slate-50 opacity-75'
                }`}
        >
            {/* Level indicator */}
            {isUnlocked && badge.level > 1 && (
                <div className="absolute -top-2 -right-2 bg-amber-500 text-white text-xs font-bold w-6 h-6 rounded-full flex items-center justify-center">
                    {badge.level}
                </div>
            )}

            <div className="flex items-start gap-4">
                {/* Icon */}
                <div className={`w-14 h-14 rounded-xl flex items-center justify-center text-3xl ${isUnlocked
                        ? 'bg-gradient-to-br from-amber-100 to-orange-100'
                        : 'bg-slate-200 grayscale'
                    }`}>
                    {isUnlocked ? badge.icon : <Lock className="text-slate-400" size={24} />}
                </div>

                {/* Content */}
                <div className="flex-1 min-w-0">
                    <h4 className={`font-bold ${isUnlocked ? 'text-amber-800' : 'text-slate-500'}`}>
                        {badge.name}
                    </h4>
                    {isUnlocked ? (
                        <p className="text-sm text-amber-600 font-medium">
                            {badge.level_name}
                        </p>
                    ) : (
                        <p className="text-sm text-slate-400">
                            {badge.description}
                        </p>
                    )}
                </div>
            </div>

            {/* Progress bar */}
            <div className="mt-4">
                <div className="flex justify-between text-xs mb-1">
                    <span className={isUnlocked ? 'text-amber-600' : 'text-slate-400'}>
                        {isUnlocked ? `Level ${badge.level}` : 'Locked'}
                    </span>
                    <span className={isUnlocked ? 'text-amber-600' : 'text-slate-400'}>
                        {Math.round(progress)}%
                    </span>
                </div>
                <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                    <div
                        className={`h-full transition-all duration-500 ${isUnlocked
                                ? 'bg-gradient-to-r from-amber-400 to-orange-400'
                                : 'bg-slate-300'
                            }`}
                        style={{ width: `${progress}%` }}
                    />
                </div>
                {badge.next_level && (
                    <p className="text-xs text-slate-400 mt-1">
                        Next: {badge.next_level.description}
                    </p>
                )}
            </div>
        </div>
    );
}


// ============================================
// BADGE DETAIL MODAL
// ============================================

function BadgeModal({ badge, onClose }) {
    const isUnlocked = badge.unlocked;

    return (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl max-w-md w-full shadow-xl overflow-hidden">
                {/* Header with gradient */}
                <div className={`p-6 text-center ${isUnlocked
                        ? 'bg-gradient-to-br from-amber-500 via-orange-500 to-red-500 text-white'
                        : 'bg-slate-100 text-slate-600'
                    }`}>
                    <button
                        onClick={onClose}
                        className="absolute top-4 right-4 text-white/70 hover:text-white"
                    >
                        <X size={20} />
                    </button>

                    <div className={`w-20 h-20 rounded-2xl mx-auto mb-4 flex items-center justify-center text-5xl ${isUnlocked ? 'bg-white/20' : 'bg-slate-200'
                        }`}>
                        {isUnlocked ? badge.icon : <Lock className="text-slate-400" size={40} />}
                    </div>

                    <h2 className="text-2xl font-bold">{badge.name}</h2>

                    {isUnlocked && (
                        <p className="text-amber-100 mt-1">
                            Level {badge.level}: {badge.level_name}
                        </p>
                    )}
                </div>

                {/* Content */}
                <div className="p-6">
                    <p className="text-slate-600 text-center mb-6">
                        {badge.description}
                    </p>

                    {isUnlocked && (
                        <>
                            {/* Value snapshot */}
                            {badge.value_snapshot > 0 && (
                                <div className="bg-green-50 border border-green-200 rounded-xl p-4 mb-4 text-center">
                                    <p className="text-sm text-green-600">When earned:</p>
                                    <p className="text-2xl font-bold text-green-700">
                                        €{badge.value_snapshot.toLocaleString('de-DE', { minimumFractionDigits: 2 })}
                                    </p>
                                </div>
                            )}

                            {/* Unlocked date */}
                            <p className="text-sm text-slate-400 text-center">
                                Unlocked: {new Date(badge.unlocked_at).toLocaleDateString()}
                            </p>
                        </>
                    )}

                    {/* Level progression */}
                    {badge.next_level && (
                        <div className="mt-6 p-4 bg-slate-50 rounded-xl">
                            <p className="text-sm font-medium text-slate-700 mb-2">
                                {isUnlocked ? 'Next Level' : 'To unlock'}
                            </p>
                            <p className="text-lg font-bold text-slate-800">
                                {badge.next_level.name}
                            </p>
                            <p className="text-sm text-slate-500">
                                {badge.next_level.description}
                            </p>

                            <div className="mt-3">
                                <div className="flex justify-between text-xs text-slate-500 mb-1">
                                    <span>Progress</span>
                                    <span>{Math.round(badge.progress || 0)}%</span>
                                </div>
                                <div className="h-2 bg-slate-200 rounded-full">
                                    <div
                                        className="h-full bg-amber-500 rounded-full transition-all"
                                        style={{ width: `${badge.progress || 0}%` }}
                                    />
                                </div>
                            </div>
                        </div>
                    )}
                </div>

                <div className="px-6 pb-6">
                    <button
                        onClick={onClose}
                        className="w-full py-3 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-xl font-medium transition"
                    >
                        Close
                    </button>
                </div>
            </div>
        </div>
    );
}


// ============================================
// UNLOCK NOTIFICATION (for toasts)
// ============================================

export function BadgeUnlockToast({ badge }) {
    return (
        <div className="flex items-center gap-3">
            <div className="w-12 h-12 bg-gradient-to-br from-amber-100 to-orange-100 rounded-xl flex items-center justify-center text-2xl">
                {badge.icon}
            </div>
            <div>
                <p className="font-bold text-slate-800">
                    {badge.action === 'unlocked' ? '🎉 Badge Unlocked!' : '⬆️ Badge Upgraded!'}
                </p>
                <p className="text-sm text-slate-600">
                    {badge.name}: {badge.level_name}
                </p>
                {badge.value > 0 && (
                    <p className="text-xs text-green-600">
                        €{badge.value.toLocaleString('de-DE')} protected
                    </p>
                )}
            </div>
        </div>
    );
}
