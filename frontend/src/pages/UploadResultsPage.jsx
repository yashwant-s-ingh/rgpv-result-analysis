import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Download, FileSpreadsheet, RefreshCw, UploadCloud } from 'lucide-react';
import { api } from '../services/api';
import { ErrorBanner, PageHeader, StatusBadge } from '../components/UI';

export default function UploadResultsPage() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [mapping, setMapping] = useState({});
  const [updateExisting, setUpdateExisting] = useState(true);
  const [notes, setNotes] = useState('');
  const [loading, setLoading] = useState(false);
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState('');

  const loadHistory = async () => {
    try {
      const h = await api.uploadHistory();
      setHistory(h || []);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const runPreview = async (selectedFile, customMap = null) => {
    if (!selectedFile) return;
    setLoading(true);
    setError('');
    setImportResult(null);
    try {
      const fd = new FormData();
      fd.append('file', selectedFile);
      if (customMap) fd.append('column_mapping_json', JSON.stringify(customMap));
      const res = await api.previewUpload(fd);
      setPreview(res);
      setMapping(res.column_mapping || {});
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (e) => {
    const f = e.target.files?.[0];
    if (f) {
      setFile(f);
      runPreview(f);
    }
  };

  const handleConfirmImport = async () => {
    if (!file) return;
    setImporting(true);
    setError('');
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('column_mapping_json', JSON.stringify(mapping));
      fd.append('update_existing', String(updateExisting));
      if (notes) fd.append('notes', notes);
      const res = await api.confirmUpload(fd);
      setImportResult(res);
      loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setImporting(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Upload Examination Results"
        subtitle="Flexible CSV / Excel importer with auto column mapping, duplicate detection, and safe re-upload."
      />
      <ErrorBanner message={error} />

      {/* File Drop Zone */}
      <div className="card p-6 mb-6">
        <label className="flex flex-col items-center justify-center border-2 border-dashed border-indigo-200 hover:border-indigo-500 rounded-2xl p-10 bg-indigo-50/30 cursor-pointer transition">
          <div className="w-14 h-14 rounded-2xl bg-indigo-100 text-indigo-600 flex items-center justify-center mb-3">
            <UploadCloud className="w-7 h-7" />
          </div>
          <p className="text-sm font-semibold text-[#0F1F4B]">
            {file ? file.name : 'Click to choose a CSV or Excel result file (.csv, .xlsx, .xls)'}
          </p>
          <p className="text-xs text-slate-500 mt-1">
            Supports different RGPV formats — you can customize column mapping before importing. Max 10 MB.
          </p>
          <input type="file" accept=".csv,.xlsx,.xls" className="hidden" onChange={handleFileChange} />
        </label>
        {loading && <p className="text-xs text-indigo-600 mt-3 font-medium">Analyzing headers and validating rows...</p>}
      </div>

      {/* Column Mapping + Validation Preview */}
      {preview && (
        <div className="space-y-5 mb-6">
          <div className="card p-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
              <div>
                <h3 className="text-sm font-bold text-[#0F1F4B]">Step 1 — Flexible Column Mapping</h3>
                <p className="text-xs text-slate-500">Map your file columns to standard academic fields, then re-validate preview.</p>
              </div>
              <button onClick={() => runPreview(file, mapping)} className="btn-secondary text-xs">
                <RefreshCw className="w-3.5 h-3.5" /> Re-Validate Preview
              </button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {preview.canonical_fields.map((field) => (
                <div key={field.key}>
                  <label className="text-[11px] font-semibold text-slate-600 block mb-1">
                    {field.label} {field.required && <span className="text-rose-500">*</span>}
                  </label>
                  <select
                    value={mapping[field.key] || ''}
                    onChange={(e) => setMapping({ ...mapping, [field.key]: e.target.value })}
                    className="input-field py-2 text-xs"
                  >
                    <option value="">— Not Mapped —</option>
                    {preview.detected_headers.map((h) => (
                      <option key={h} value={h}>{h}</option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          </div>

          {/* Validation Summary */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div className="card p-4 text-center">
              <p className="text-[11px] uppercase font-semibold text-slate-500">Total Rows</p>
              <p className="text-xl font-bold text-[#0F1F4B] mt-1">{preview.total_rows}</p>
            </div>
            <div className="card p-4 text-center border-emerald-100">
              <p className="text-[11px] uppercase font-semibold text-emerald-600">Valid Rows</p>
              <p className="text-xl font-bold text-emerald-700 mt-1">{preview.valid_rows}</p>
            </div>
            <div className="card p-4 text-center border-amber-100">
              <p className="text-[11px] uppercase font-semibold text-amber-600">Duplicates</p>
              <p className="text-xl font-bold text-amber-700 mt-1">{preview.duplicate_rows}</p>
            </div>
            <div className="card p-4 text-center border-rose-100">
              <p className="text-[11px] uppercase font-semibold text-rose-600">Invalid Rows</p>
              <p className="text-xl font-bold text-rose-700 mt-1">{preview.error_rows}</p>
            </div>
          </div>

          {preview.errors.length > 0 && (
            <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4">
              <div className="flex items-center gap-2 text-rose-800 font-semibold text-xs mb-2">
                <AlertCircle className="w-4 h-4" /> Validation Errors Detected ({preview.errors.length})
              </div>
              <ul className="text-xs text-rose-700 space-y-1 max-h-40 overflow-y-auto list-disc pl-5">
                {preview.errors.slice(0, 25).map((er, i) => (
                  <li key={i}>Row {er.row} {er.enrollment ? `(${er.enrollment} / ${er.subject})` : ''}: {er.message}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Data Preview Table */}
          <div className="card overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-[#0F1F4B]">Step 2 — Data Preview (first 100 rows)</h3>
              <div className="flex items-center gap-3 text-xs">
                <label className="flex items-center gap-1.5 text-slate-600">
                  <input type="checkbox" checked={updateExisting} onChange={(e) => setUpdateExisting(e.target.checked)} />
                  Safe update existing records
                </label>
              </div>
            </div>
            <div className="overflow-x-auto max-h-80">
              <table className="w-full text-xs">
                <thead className="sticky top-0 bg-slate-50 border-b border-slate-100">
                  <tr className="text-left uppercase text-slate-500">
                    <th className="py-2.5 px-3">Row</th>
                    <th className="py-2.5 px-3">Enrollment</th>
                    <th className="py-2.5 px-3">Name</th>
                    <th className="py-2.5 px-3">Branch</th>
                    <th className="py-2.5 px-3">Sem</th>
                    <th className="py-2.5 px-3">Subject</th>
                    <th className="py-2.5 px-3">Int / Ext / Total</th>
                    <th className="py-2.5 px-3">Exam Type</th>
                    <th className="py-2.5 px-3">Validation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {preview.preview_rows.map((r) => (
                    <tr key={r.row} className={!r.is_valid ? 'bg-rose-50/60' : r.is_duplicate ? 'bg-amber-50/50' : ''}>
                      <td className="py-2 px-3 text-slate-400">{r.row}</td>
                      <td className="py-2 px-3 font-mono font-semibold">{r.enrollment_number}</td>
                      <td className="py-2 px-3">{r.student_name}</td>
                      <td className="py-2 px-3">{r.branch}</td>
                      <td className="py-2 px-3">{r.semester}</td>
                      <td className="py-2 px-3">{r.subject_code}</td>
                      <td className="py-2 px-3 tabular-nums">{r.internal_marks} / {r.external_marks} / <strong>{r.total_marks}</strong></td>
                      <td className="py-2 px-3 capitalize">{r.exam_type} (#{r.attempt_number})</td>
                      <td className="py-2 px-3">
                        {!r.is_valid ? (
                          <span className="text-rose-700 font-semibold">{r.errors[0]}</span>
                        ) : r.is_duplicate ? (
                          <span className="text-amber-700 font-semibold">Duplicate</span>
                        ) : (
                          <span className="text-emerald-700 font-semibold">Valid</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="p-4 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <input
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Optional upload note (e.g. Nov-Dec 2024 Regular Exam)"
                className="input-field max-w-md py-2 text-xs"
              />
              <button
                onClick={handleConfirmImport}
                disabled={importing || preview.valid_rows === 0}
                className="btn-navy"
              >
                <FileSpreadsheet className="w-4 h-4" />
                {importing ? 'Importing & Recalculating...' : `Confirm & Import (${preview.valid_rows} valid rows)`}
              </button>
            </div>
          </div>
        </div>
      )}

      {importResult && (
        <div className="mb-6 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-start gap-2.5 text-emerald-900 text-sm">
            <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
            <div>
              <p className="font-bold">Import completed ({importResult.status})</p>
              <p className="text-xs mt-0.5">
                Inserted: <strong>{importResult.inserted_rows}</strong> · Updated: <strong>{importResult.updated_rows}</strong> ·
                Skipped: <strong>{importResult.skipped_rows}</strong> · Errors: <strong>{importResult.error_rows}</strong>.
                SGPA, CGPA, and backlogs have been recalculated automatically.
              </p>
            </div>
          </div>
          {importResult.error_rows > 0 && (
            <button onClick={() => api.downloadErrorReport(importResult.upload_id)} className="btn-secondary text-xs shrink-0">
              <Download className="w-3.5 h-3.5" /> Download Error Report CSV
            </button>
          )}
        </div>
      )}

      {/* Upload History */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100">
          <h3 className="text-sm font-bold text-[#0F1F4B]">Upload History</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50/70 text-left text-xs uppercase text-slate-500 border-b border-slate-100">
                <th className="py-2.5 px-4">Filename</th>
                <th className="py-2.5 px-4">Uploaded By</th>
                <th className="py-2.5 px-4 text-right">Total</th>
                <th className="py-2.5 px-4 text-right">Inserted</th>
                <th className="py-2.5 px-4 text-right">Updated</th>
                <th className="py-2.5 px-4 text-right">Errors</th>
                <th className="py-2.5 px-4">Status</th>
                <th className="py-2.5 px-4 text-right">Report</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {history.map((h) => (
                <tr key={h.id} className="hover:bg-slate-50/60">
                  <td className="py-2.5 px-4">
                    <p className="font-medium text-slate-800">{h.filename}</p>
                    {h.is_synthetic && <span className="text-[10px] font-semibold text-indigo-600 uppercase">Synthetic Seed</span>}
                  </td>
                  <td className="py-2.5 px-4 text-slate-600">{h.uploaded_by}</td>
                  <td className="py-2.5 px-4 text-right tabular-nums">{h.total_rows}</td>
                  <td className="py-2.5 px-4 text-right text-emerald-700 font-semibold">{h.inserted_rows}</td>
                  <td className="py-2.5 px-4 text-right text-indigo-700 font-semibold">{h.updated_rows}</td>
                  <td className="py-2.5 px-4 text-right text-rose-700 font-semibold">{h.error_rows}</td>
                  <td className="py-2.5 px-4"><StatusBadge status={h.status} /></td>
                  <td className="py-2.5 px-4 text-right">
                    {h.error_rows > 0 ? (
                      <button onClick={() => api.downloadErrorReport(h.id)} className="text-xs font-semibold text-indigo-600 hover:underline">
                        Errors CSV
                      </button>
                    ) : (
                      <span className="text-xs text-slate-400">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
