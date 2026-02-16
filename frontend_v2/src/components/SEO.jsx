import React, { useState } from 'react';
import { Search, Globe, CheckCircle, AlertTriangle, XCircle, Zap, Layout, FileText, Smartphone, Wand2, Swords, Trophy, Link as LinkIcon, ExternalLink } from 'lucide-react';
import { toast } from 'sonner';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function SEOAudit() {
    const [url, setUrl] = useState("https://myshopify-store.com");
    const [competitorUrl, setCompetitorUrl] = useState("https://competitor.com");
    const [result, setResult] = useState(null);
    const [compResult, setCompResult] = useState(null);
    const [loading, setLoading] = useState(false);
    const [compLoading, setCompLoading] = useState(false);
    const [activeTab, setActiveTab] = useState('overview');
    const [aiMeta, setAiMeta] = useState(null);

    const token = localStorage.getItem("prescripto_token");

    const handleAudit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setResult(null);
        setAiMeta(null);
        try {
            const res = await fetch(`${API_URL}/seo/audit?url=${encodeURIComponent(url)}`, { headers: { 'Authorization': `Bearer ${token}` } });
            if (!res.ok) throw new Error("Audit failed");
            const data = await res.json();
            setResult(data);
        } catch (e) {
            console.error(e);
            toast.error("SEO Audit failed. Please try again.");
        } finally {
            setLoading(false);
        }
    };

    const handleCompetitor = async () => {
        setCompLoading(true);
        setCompResult(null); // Clear previous
        try {
            const res = await fetch(`${API_URL}/seo/competitor`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
                body: JSON.stringify({ my_url: url, comp_url: competitorUrl })
            });

            if (!res.ok) throw new Error("Competitor analysis failed");

            const data = await res.json();
            setCompResult(data);
        } catch (e) {
            console.error(e);
            toast.error("Competitor analysis failed. Please try again.");
        } finally {
            setCompLoading(false);
        }
    };

    const generateFix = async () => {
        try {
            const res = await fetch(`${API_URL}/seo/generate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
                body: JSON.stringify({ product: "Your Homepage", keyword: "Online Store" })
            });
            const data = await res.json();
            setAiMeta(data);
        } catch (e) {
            console.error(e);
        }
    };

    return (
        <div className="max-w-6xl mx-auto space-y-8 pb-32">
            <div className="animate-in fade-in slide-in-from-top-4 duration-700">
                <h1 className="text-3xl font-bold text-slate-900 tracking-tight flex items-center gap-3">
                    <Search className="text-purple-600" size={32} /> SEO Expert Suite
                </h1>
                <p className="text-slate-500 mt-1 text-lg">
                    Advanced technical audit, Competitor Intelligence, and AI Content optimization.
                </p>
            </div>

            {/* Input */}
            <form onSubmit={handleAudit} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex items-center gap-4">
                <Globe className="text-slate-400" size={24} />
                <input
                    type="url"
                    value={url}
                    onChange={e => setUrl(e.target.value)}
                    className="flex-1 p-2 outline-none text-slate-800 font-medium placeholder:text-slate-300"
                    placeholder="Enter store URL..."
                />
                <button
                    disabled={loading}
                    className="bg-purple-600 hover:bg-purple-700 text-white px-6 py-2 rounded-lg font-bold transition flex items-center gap-2"
                >
                    {loading ? "Analyzing..." : "Run Expert Audit"}
                </button>
            </form>

            {/* Results */}
            {result && (
                <div className="animate-in slide-in-from-bottom-4 space-y-6">
                    {/* Navigation Tabs */}
                    <div className="flex gap-4 border-b border-slate-200">
                        {['overview', 'technical', 'content', 'competitor'].map(tab => (
                            <button
                                key={tab}
                                onClick={() => setActiveTab(tab)}
                                className={`pb-3 px-2 text-sm font-bold capitalize transition-colors ${activeTab === tab ? 'text-purple-600 border-b-2 border-purple-600' : 'text-slate-500 hover:text-purple-500'}`}
                            >
                                {tab}
                            </button>
                        ))}
                    </div>

                    {/* OVERVIEW TAB */}
                    {activeTab === 'overview' && (
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                            {/* Score */}
                            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col items-center justify-center text-center">
                                <h3 className="text-slate-400 font-bold uppercase tracking-wider text-xs mb-2">Authority Score</h3>
                                <div className={`text-6xl font-black mb-2 ${result.score > 80 ? 'text-emerald-500' : 'text-orange-500'}`}>
                                    {result.score}
                                </div>
                                <span className="px-3 py-1 bg-slate-100 text-slate-600 rounded-full text-xs font-bold">{result.health} Health</span>
                            </div>

                            {/* Core Web Vitals */}
                            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm col-span-2">
                                <h3 className="font-bold text-slate-700 flex items-center gap-2 mb-4">
                                    <Zap size={18} className="text-amber-500" /> Core Web Vitals (Simulation)
                                </h3>
                                <div className="grid grid-cols-3 gap-4">
                                    <div className={`p-4 rounded-lg border text-center ${parseFloat(result.metrics?.lcp) < 2.5 ? 'bg-emerald-50 border-emerald-100' : 'bg-red-50 border-red-100'}`}>
                                        <div className="text-2xl font-bold mb-1">{result.metrics?.lcp}</div>
                                        <div className="text-xs font-bold opacity-70">LCP (Load)</div>
                                    </div>
                                    <div className={`p-4 rounded-lg border text-center ${result.metrics?.cls < 0.1 ? 'bg-emerald-50 border-emerald-100' : 'bg-orange-50 border-orange-100'}`}>
                                        <div className="text-2xl font-bold mb-1">{result.metrics?.cls}</div>
                                        <div className="text-xs font-bold opacity-70">CLS (Stability)</div>
                                    </div>
                                    <div className="p-4 rounded-lg border border-slate-100 bg-slate-50 text-center">
                                        <div className="text-2xl font-bold mb-1 text-slate-700">{result.metrics?.fid}</div>
                                        <div className="text-xs font-bold text-slate-500">FID (Interact)</div>
                                    </div>
                                </div>
                            </div>

                            {/* Backlinks */}
                            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-center">
                                <div className="flex items-center gap-2 mb-2 text-slate-500 font-bold text-xs uppercase">
                                    <LinkIcon size={14} /> Backlinks Detected
                                </div>
                                <div className="text-3xl font-black text-slate-800">{result.backlinks?.toLocaleString()}</div>
                                <div className="text-xs text-slate-400 mt-1">Domain Authority: <strong className="text-purple-600">{result.domain_authority}/100</strong></div>
                            </div>
                        </div>
                    )}

                    {/* TECHNICAL TAB */}
                    {activeTab === 'technical' && (
                        <div className="space-y-4">
                            {result.issues.filter(i => i.category === 'Technical' || i.category === 'Speed').map((issue, idx) => (
                                <div key={idx} className="bg-white p-4 rounded-lg border border-slate-200 shadow-sm flex items-start gap-4">
                                    <div className="text-red-500 mt-1"><AlertTriangle /></div>
                                    <div>
                                        <h4 className="font-bold text-slate-800">{issue.check}</h4>
                                        <p className="text-slate-600 text-sm">{issue.message}</p>
                                    </div>
                                </div>
                            ))}
                            {result.issues.filter(i => i.category === 'Technical').length === 0 && (
                                <div className="p-8 text-center text-slate-400 italic">No technical issues found. Great job! 🚀</div>
                            )}
                        </div>
                    )}

                    {/* CONTENT TAB */}
                    {activeTab === 'content' && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                            {/* SERP PREVIEW */}
                            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
                                <h3 className="font-bold text-slate-700 mb-4 flex items-center gap-2"><Globe size={18} /> Google Search Preview</h3>
                                <div className="bg-white p-4 rounded border border-slate-100 shadow-sm max-w-lg">
                                    <div className="text-xs text-slate-800 flex items-center gap-2 mb-1">
                                        <div className="w-6 h-6 bg-slate-100 rounded-full flex items-center justify-center text-[10px]">Logo</div>
                                        <span className="opacity-80">myshop.com</span>
                                        <span className="text-slate-400">⋮</span>
                                    </div>
                                    <div className="text-[#1a0dab] text-xl font-medium truncate cursor-pointer hover:underline mb-1">
                                        {aiMeta ? aiMeta.title : "My Online Store - Great Products"}
                                    </div>
                                    <div className="text-sm text-[#4d5156] leading-relaxed line-clamp-2">
                                        {aiMeta ? aiMeta.description : "Shop the best products at My Store. We offer great quality and fast shipping. Buy now and save big on your first order..."}
                                    </div>
                                </div>
                                <p className="text-xs text-slate-400 mt-4 italic">
                                    * This is how your store appears on Google. Use the AI Generator to improve click-through rates.
                                </p>
                            </div>

                            {/* AI Playground */}
                            <div className="bg-slate-900 text-slate-300 p-6 rounded-xl border border-slate-800">
                                <h3 className="font-bold text-white mb-4 flex items-center gap-2"><Wand2 className="text-purple-400" /> AI Meta Generator</h3>
                                {aiMeta ? (
                                    <div className="space-y-4 animate-in fade-in slide-in-from-bottom-2">
                                        <div>
                                            <div className="text-xs uppercase font-bold text-slate-500 mb-1">Generated Title</div>
                                            <div className="bg-slate-800 p-3 rounded text-green-400 font-mono text-sm border border-green-900/50">
                                                {aiMeta.title}
                                            </div>
                                        </div>
                                        <div>
                                            <div className="text-xs uppercase font-bold text-slate-500 mb-1">Generated Description</div>
                                            <div className="bg-slate-800 p-3 rounded text-slate-200 text-sm border border-slate-700">
                                                {aiMeta.description}
                                            </div>
                                        </div>
                                        <div className="text-xs text-purple-300 italic">
                                            🤖 AI Reasoning: {aiMeta.reasoning}
                                        </div>
                                    </div>
                                ) : (
                                    <div className="text-center py-10 text-slate-500 text-sm">
                                        <button onClick={generateFix} className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-lg font-bold">
                                            Generate Optimized Meta Tags
                                        </button>
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* COMPETITOR TAB */}
                    {activeTab === 'competitor' && (
                        <div className="space-y-6">
                            <div className="flex gap-4">
                                <input
                                    type="url"
                                    value={competitorUrl}
                                    onChange={e => setCompetitorUrl(e.target.value)}
                                    className="flex-1 p-3 border rounded-lg bg-slate-50"
                                    placeholder="Enter Competitor URL (e.g. competitor.com)"
                                />
                                <button onClick={handleCompetitor} className="bg-slate-900 text-white px-6 font-bold rounded-lg hover:bg-slate-800">
                                    {compLoading ? "Spying..." : "Compare"}
                                </button>
                            </div>

                            {compResult && (
                                <div className="grid grid-cols-2 gap-8 animate-in slide-in-from-bottom-4">
                                    {/* Me */}
                                    <div className={`p-6 rounded-xl border-4 ${compResult.winner === 'Me' ? 'border-emerald-100 bg-emerald-50' : 'border-slate-100 bg-white'}`}>
                                        <div className="flex items-center gap-2 mb-4">
                                            {compResult.winner === 'Me' && <Trophy className="text-emerald-500" />}
                                            <h3 className="font-bold text-lg text-slate-800">My Store</h3>
                                        </div>
                                        <div className="space-y-2">
                                            <div className="flex justify-between border-b border-slate-200 pb-2">
                                                <span>Score</span> <span className="font-black text-xl">{compResult.me?.score}</span>
                                            </div>
                                            <div className="flex justify-between border-b border-slate-200 pb-2">
                                                <span>Authority (DA)</span> <span className="font-bold">{compResult.me?.da}</span>
                                            </div>
                                            <div className="flex justify-between">
                                                <span>Speed (LCP)</span> <span className="font-mono">{compResult.me?.lcp}</span>
                                            </div>
                                        </div>
                                    </div>

                                    {/* Them */}
                                    <div className={`p-6 rounded-xl border-4 ${compResult.winner === 'Competitor' ? 'border-red-100 bg-red-50' : 'border-slate-100 bg-white'}`}>
                                        <div className="flex items-center gap-2 mb-4">
                                            {compResult.winner === 'Competitor' && <Trophy className="text-red-500" />}
                                            <h3 className="font-bold text-lg text-slate-800">Competitor</h3>
                                        </div>
                                        <div className="space-y-2">
                                            <div className="flex justify-between border-b border-slate-200 pb-2">
                                                <span>Score</span> <span className="font-black text-xl">{compResult.competitor?.score}</span>
                                            </div>
                                            <div className="flex justify-between border-b border-slate-200 pb-2">
                                                <span>Authority (DA)</span> <span className="font-bold">{compResult.competitor?.da}</span>
                                            </div>
                                            <div className="flex justify-between">
                                                <span>Speed (LCP)</span> <span className="font-mono">{compResult.competitor?.lcp}</span>
                                            </div>
                                        </div>
                                    </div>

                                    <div className="col-span-2 text-center bg-slate-900 text-white p-4 rounded-lg font-bold">
                                        🤖 Analysis: {compResult.insight}
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
