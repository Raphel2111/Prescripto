import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { UploadCloud, CheckCircle, AlertCircle, ArrowRight, FileText } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import Papa from 'papaparse';
import { useAuth } from '../context/AuthContext';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

const SYSTEM_FIELDS = [
    { key: 'date', label: 'Transaction Date', required: true },
    { key: 'product_id', label: 'Product ID/SKU', required: true },
    { key: 'qty', label: 'Quantity Sold', required: true },
    { key: 'revenue', label: 'Total Revenue/Sales', required: true },
    { key: 'customer_id', label: 'Customer ID (Optional)', required: false }
];

export default function DataUpload({ onUploadSuccess }) {
    const { token } = useAuth();
    const { t } = useTranslation();
    const [step, setStep] = useState('upload'); // upload | map | uploading | success
    const [file, setFile] = useState(null);
    const [csvHeaders, setCsvHeaders] = useState([]);
    const [mapping, setMapping] = useState({});
    const [previewData, setPreviewData] = useState([]);

    const onDrop = useCallback(acceptedFiles => {
        const selectedFile = acceptedFiles[0];
        if (selectedFile) {
            setFile(selectedFile);
            parseFile(selectedFile);
        }
    }, []);

    const parseFile = (file) => {
        Papa.parse(file, {
            header: true,
            preview: 5, // Get first 5 rows for preview
            complete: (results) => {
                if (results.meta && results.meta.fields) {
                    setCsvHeaders(results.meta.fields);
                    setPreviewData(results.data);
                    autoMapColumns(results.meta.fields);
                    setStep('map');
                } else {
                    toast.error("Could not read CSV headers.");
                }
            },
            error: (err) => {
                toast.error(`CSV Error: ${err.message}`);
            }
        });
    };

    const autoMapColumns = (headers) => {
        const newMapping = {};
        const lowerHeaders = headers.map(h => h.toLowerCase());

        SYSTEM_FIELDS.forEach(field => {
            // Simple heuristic to find matches
            const match = headers.find(h => {
                const lower = h.toLowerCase();
                if (lower === field.key) return true;
                if (field.key === 'revenue' && (lower.includes('sales') || lower.includes('total') || lower.includes('amount') || lower.includes('price'))) return true;
                if (field.key === 'qty' && (lower.includes('quantity') || lower.includes('units') || lower.includes('vol'))) return true;
                if (field.key === 'date' && (lower.includes('day') || lower.includes('time'))) return true;
                if (field.key === 'product_id' && (lower.includes('sku') || lower.includes('item') || lower.includes('id'))) return true;
                return false;
            });
            if (match) newMapping[field.key] = match;
        });
        setMapping(newMapping);
    };

    const handleUpload = async () => {
        setStep('uploading');
        const formData = new FormData();
        formData.append('file', file);
        formData.append('mapping', JSON.stringify(mapping));

        try {
            const res = await fetch(`${API_URL}/upload/sales`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` },
                body: formData
            });

            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Upload failed");

            toast.success(`Imported: ${data.rows_processed} rows processed.`);
            setStep('success');
            onUploadSuccess();

            // Reset after delay
            setTimeout(() => {
                setStep('upload');
                setFile(null);
                setMapping({});
            }, 3000);
        } catch (e) {
            toast.error(e.message);
            setStep('map'); // Go back to map on error
        }
    };

    const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop, accept: { 'text/csv': ['.csv'], 'text/plain': ['.csv', '.txt'] } });

    if (step === 'upload') {
        return (
            <div className="bg-white p-6 rounded-xl border border-slate-100 mb-8">
                <div {...getRootProps()} className={`border-2 border-dashed border-slate-300 rounded-xl p-10 text-center cursor-pointer transition ${isDragActive ? 'bg-blue-50 border-blue-400' : 'hover:bg-slate-50'}`}>
                    <input {...getInputProps()} />
                    <UploadCloud className={`mx-auto mb-4 ${isDragActive ? 'text-blue-600' : 'text-slate-400'}`} size={48} />
                    <h3 className="font-bold text-slate-700 text-lg">
                        {isDragActive ? "Drop the file here..." : "Drag & Drop Sales CSV"}
                    </h3>
                    <p className="text-slate-500 mt-2 text-sm">Targeting universal format compatibility.</p>
                </div>
                <div className="mt-4 text-center">
                    <button onClick={() => { }} className="text-xs text-blue-600 hover:underline">
                        Need a template? Download Example
                    </button>
                </div>
            </div>
        );
    }

    if (step === 'map') {
        return (
            <div className="bg-white p-6 rounded-xl border border-slate-100 mb-8 animate-in fade-in slide-in-from-bottom-4">
                <div className="flex items-center gap-3 mb-6 border-b border-slate-100 pb-4">
                    <div className="bg-blue-100 text-blue-700 p-2 rounded-lg">
                        <FileText size={20} />
                    </div>
                    <div>
                        <h3 className="font-bold text-slate-800">Map Your Columns</h3>
                        <p className="text-xs text-slate-500">{file?.name} - Match your headers to our system.</p>
                    </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-x-8 gap-y-4 mb-8">
                    {SYSTEM_FIELDS.map(field => (
                        <div key={field.key} className="space-y-1">
                            <label className="text-xs font-bold text-slate-600 uppercase flex items-center gap-1">
                                {field.label}
                                {field.required && <span className="text-red-500">*</span>}
                            </label>
                            <select
                                className={`w-full p-2.5 rounded-lg border text-sm font-medium focus:ring-2 focus:ring-blue-500 focus:outline-none ${mapping[field.key] ? 'bg-blue-50 border-blue-200 text-blue-900' : 'bg-slate-50 border-slate-200 text-slate-600'}`}
                                value={mapping[field.key] || ""}
                                onChange={(e) => setMapping({ ...mapping, [field.key]: e.target.value })}
                            >
                                <option value="">Select Column...</option>
                                {csvHeaders.map(h => (
                                    <option key={h} value={h}>{h}</option>
                                ))}
                            </select>
                        </div>
                    ))}
                </div>

                <div className="flex justify-end gap-3">
                    <button
                        onClick={() => { setStep('upload'); setFile(null); }}
                        className="px-4 py-2 text-sm font-medium text-slate-600 hover:text-slate-900"
                    >
                        Cancel
                    </button>
                    <button
                        onClick={handleUpload}
                        disabled={!SYSTEM_FIELDS.filter(f => f.required).every(f => mapping[f.key])}
                        className="bg-blue-600 text-white px-6 py-2 rounded-lg text-sm font-bold flex items-center gap-2 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition shadow-lg shadow-blue-200"
                    >
                        Import Data <ArrowRight size={16} />
                    </button>
                </div>
            </div>
        );
    }

    if (step === 'uploading') {
        return (
            <div className="bg-white p-12 rounded-xl border border-slate-100 mb-8 text-center">
                <div className="inline-block animate-spin rounded-full h-8 w-8 border-4 border-slate-200 border-t-blue-600 mb-4"></div>
                <p className="font-bold text-slate-700">Processing Data...</p>
                <p className="text-xs text-slate-400 mt-1">Normalizing and training AI model.</p>
            </div>
        );
    }

    if (step === 'success') {
        return (
            <div className="bg-green-50 p-8 rounded-xl border border-green-100 mb-8 text-center animate-in zoom-in">
                <CheckCircle className="mx-auto text-green-600 mb-4" size={48} />
                <h3 className="font-bold text-green-800 text-lg">Import Successful!</h3>
                <p className="text-green-600 text-sm mt-1">Your data has been ingested and the model is updating.</p>
            </div>
        );
    }
}
