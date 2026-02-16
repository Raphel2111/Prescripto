import React, { useState, useEffect } from 'react';
import { Megaphone, Users, Send, CheckCircle, BarChart } from 'lucide-react';
import { toast } from 'sonner';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export default function Marketing() {
    const [segments, setSegments] = useState(null);
    const [selectedSegment, setSelectedSegment] = useState(null);
    const [analyzing, setAnalyzing] = useState(true);
    const [launching, setLaunching] = useState(false);

    const token = localStorage.getItem("prescripto_token");

    useEffect(() => {
        fetchSegments();
    }, []);

    const fetchSegments = async () => {
        try {
            const res = await fetch(`${API_URL}/analytics/customers`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const data = await res.json();
            setSegments(data);
            setAnalyzing(false);
        } catch (e) {
            console.error(e);
            setAnalyzing(false);
        }
    };

    const handleLaunch = async () => {
        if (!selectedSegment) return;
        setLaunching(true);
        try {
            const res = await fetch(`${API_URL}/marketing/campaign?segment=${selectedSegment.name}`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const json = await res.json();

            if (res.ok) {
                toast.success(json.message);
                setTimeout(() => setLaunching(false), 2000); // Fake delay for UX
            } else {
                toast.error("Campaign failed to launch.");
                setLaunching(false);
            }
        } catch (e) {
            toast.error(e.message);
            setLaunching(false);
        }
    };

    if (analyzing) return <div className="p-10 text-center animate-pulse text-slate-500">🧠 Analyzing Customer Database...</div>;

    return (
        <div className="max-w-5xl mx-auto space-y-8 pb-32">
            <div className="animate-in fade-in slide-in-from-top-4 duration-700">
                <h1 className="text-3xl font-bold text-slate-900 tracking-tight flex items-center gap-3">
                    <Megaphone className="text-blue-600" size={32} /> Marketing Auto-Pilot
                </h1>
                <p className="text-slate-500 mt-1 text-lg">
                    Automatically target users with the right message at the right time.
                </p>
            </div>

            {/* Segments Grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {segments?.segments?.map((seg) => (
                    <div
                        key={seg.name}
                        onClick={() => setSelectedSegment(seg)}
                        className={`cursor-pointer p-6 rounded-xl border-2 transition-all hover:shadow-lg relative overflow-hidden ${selectedSegment?.name === seg.name
                                ? 'border-blue-500 bg-blue-50'
                                : 'border-slate-100 bg-white hover:border-blue-200'
                            }`}
                    >
                        <div className="flex items-center justify-between mb-4">
                            <h3 className="font-bold text-slate-700 text-lg">{seg.name}</h3>
                            <span className="bg-white px-2 py-1 rounded text-xs font-bold border border-slate-200 shadow-sm">
                                {seg.count} Users
                            </span>
                        </div>
                        <p className="text-sm text-slate-500 mb-4 h-10">{seg.description}</p>
                        <div className="flex items-center gap-2 text-xs font-bold text-blue-600">
                            <Users size={14} /> Select Target
                        </div>
                    </div>
                ))}
            </div>

            {/* Campaign Wizard */}
            {selectedSegment && (
                <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden animate-in slide-in-from-bottom-4">
                    <div className="bg-slate-50 p-4 border-b border-slate-100 flex justify-between items-center">
                        <h3 className="font-bold text-slate-800">Drafting Campaign for: <span className="text-blue-600">{selectedSegment.name}</span></h3>
                        <span className="text-xs text-slate-400 uppercase font-bold tracking-wider">Step 2 of 2</span>
                    </div>
                    <div className="p-8 grid grid-cols-1 md:grid-cols-2 gap-10">
                        {/* Preview */}
                        <div className="bg-white border rounded-lg p-6 shadow-sm relative">
                            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-blue-500 to-purple-500 rounded-t-lg"></div>
                            <div className="mb-4 flex items-center gap-3 border-b pb-4">
                                <div className="w-8 h-8 bg-slate-100 rounded-full"></div>
                                <div className="text-xs">
                                    <div className="font-bold text-slate-800">Your Brand</div>
                                    <div className="text-slate-400">to: {selectedSegment.name.toLowerCase()}@client.com</div>
                                </div>
                            </div>
                            <h4 className="font-bold text-lg mb-2">We miss you! Here is 20% OFF 🎁</h4>
                            <p className="text-slate-600 text-sm leading-relaxed mb-4">
                                Hello! It's been a while since your last visit.
                                We have reserved a special discount just for you.
                                Use code <strong>SAVE20</strong> at checkout.
                            </p>
                            <button className="w-full bg-blue-600 text-white py-2 rounded text-sm font-bold">Shop Now</button>
                        </div>

                        {/* Actions */}
                        <div className="flex flex-col justify-center space-y-4">
                            <div className="space-y-2">
                                <label className="text-sm font-bold text-slate-700">Campaign Goal</label>
                                <select className="w-full p-2 border rounded-lg bg-slate-50 text-sm">
                                    <option>Conversion (Sales)</option>
                                    <option>Retention (Login)</option>
                                </select>
                            </div>

                            <div className="bg-blue-50 text-blue-800 p-4 rounded-lg text-sm mb-4">
                                <strong>AI Prediction:</strong> <br />
                                This campaign is expected to generate roughly <strong>${(selectedSegment.count * 125 * 0.05).toLocaleString()}</strong> in revenue based on a 5% conversion rate.
                            </div>

                            <button
                                onClick={handleLaunch}
                                disabled={launching}
                                className="w-full bg-slate-900 text-white py-3 rounded-xl font-bold hover:bg-slate-800 transition flex items-center justify-center gap-2"
                            >
                                {launching ? <div className="animate-spin text-white">⏳</div> : <Send size={18} />}
                                {launching ? "Launching..." : "Launch Campaign Now"}
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
