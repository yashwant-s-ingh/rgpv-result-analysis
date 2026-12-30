import React, { useCallback, useEffect, useState } from 'react';
import { AlertOctagon, AlertTriangle, CheckCircle2, Download, ShieldAlert } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';
import { ErrorBanner, KpiCard, LoadingState, PageHeader, StatusBadge } from '../components/UI';

export default function BacklogAnalysisPage() {
  const { isAdmin } = useAuth();
  const { masters, academicYearId, semesterId, branchId, setBranchId } = useFilters();

  const [data, setData] = useState(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.backlogAnalytics({
        academic_year_id: academicYearId,
        semester_id: semesterId,
        branch_id: isAdmin ? branchId : undefined,
      });
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [academicYearId, semesterId, branchId, isAdmin]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <LoadingState label="Analyzing deduplicated backlog records..." />;

  const sm = data?.summary || {};
  const history = (data?.history || []).filter((h) => !statusFilter || h.status === statusFilter);
  const alerts = data?.multiple_backlog_alerts || [];

  return (
    <div>
      <PageHeader
        title="Backlog Analysis & Tracking"
        subtitle="Unique student–subject backlog lifecycle. Supplementary attempts clear pending backlogs without creating duplicates."
        actions={
          <>
            {isAdmin && (
              <>
                <select value={branchId} onChange={(e) => setBranchId(e.target.value)} className="input-field w-auto py-2 text-xs">
                  <option value="">All Branches</option>
                  {masters.branches.map((b) => <option key={b.id} value={b.id}>{b.code}</option>)}
                </select>
                <button
                  onClick={() => api.downloadReport('backlogs', { academic_year_id: academicYearId, semester_id: semesterId, branch_id: branchId }, 'pdf')}
                  className="btn-navy text-xs"
                >
                  <Download className="w-4 h-4" /> Backlog PDF
                </button>
              </>
            )}
          </>
        }
      />
      <ErrorBanner message={error} onRetry={load} />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <KpiCard title="Unique Backlogs" value={sm.total_unique_backlogs ?? 0} subtitle="Deduplicated across attempts" icon={AlertOctagon} tone="navy" />
        <KpiCard title="Pending Backlogs" value={sm.pending_backlogs ?? 0} subtitle={`${sm.students_with_pending_backlogs ?? 0} students affected`} icon={AlertTriangle} tone="orange" />
        <KpiCard title="Cleared Backlogs" value={sm.cleared_backlogs ?? 0} subtitle={`${sm.clearance_rate ?? 0}% clearance rate`} icon={CheckCircle2} tone="green" />
        <KpiCard title="Multiple Pending (2+)" value={sm.students_with_multiple_backlogs ?? 0} subtitle="Priority mentoring alerts" icon={ShieldAlert} tone="red" />
      </div>

      {/* Warning banner for students with multiple pending backlogs */}
      {isAdmin && alerts.length > 0 && (
        <div className="mb-6 rounded-2xl border border-amber-300 bg-amber-50 p-4">
          <div className="flex items-center gap-2 text-amber-900 font-bold text-sm mb-2">
            <AlertTriangle className="w-4 h-4" />
            Multiple Pending Backlog Warnings ({alerts.length} students)
          </div>
          <div className="flex flex-wrap gap-2">
            {alerts.slice(0, 12).map((a) => (
              <span key={a.student_id} className="inline-flex items-center gap-1.5 rounded-xl bg-white border border-amber-200 px-3 py-1.5 text-xs">
                <strong className="text-[#0F1F4B]">{a.enrollment_number}</strong>
                <span className="text-slate-600">{a.full_name} ({a.branch_code})</span>
                <StatusBadge status={a.warning_level} />
                <span className="font-bold text-rose-600">{a.pending_count} pending</span>
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-6">
        <div className="card p-5">
          <h3 className="text-sm font-bold text-[#0F1F4B] mb-4">Subject-wise Backlog Distribution</h3>
          <ResponsiveContainer width="100%" height={270}>
            <BarChart data={(data?.by_subject || []).slice(0, 10)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="subject_code" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="pending" name="Pending" stackId="a" fill="#F59E0B" />
              <Bar dataKey="cleared" name="Cleared" stackId="a" fill="#10B981" radius={[5, 5, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card p-5">
          <h3 className="text-sm font-bold text-[#0F1F4B] mb-4">Semester-wise Backlog Distribution</h3>
          <ResponsiveContainer width="100%" height={270}>
            <BarChart data={data?.by_semester || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="semester" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="pending" name="Pending" fill="#F59E0B" radius={[6, 6, 0, 0]} />
              <Bar dataKey="cleared" name="Cleared" fill="#10B981" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Full Backlog History */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-100 flex items-center justify-between">
          <h3 className="text-sm font-bold text-[#0F1F4B]">Backlog Lifecycle History ({history.length})</h3>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="input-field w-auto py-1.5 text-xs">
            <option value="">All Statuses</option>
            <option value="PENDING">Pending Only</option>
            <option value="CLEARED">Cleared Only</option>
          </select>
        </div>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-xs">
            <thead className="sticky top-0 bg-slate-50 border-b border-slate-100">
              <tr className="text-left uppercase text-slate-500">
                <th className="py-2.5 px-3">Enrollment</th>
                <th className="py-2.5 px-3">Student</th>
                <th className="py-2.5 px-3">Branch</th>
                <th className="py-2.5 px-3">Subject</th>
                <th className="py-2.5 px-3">Sem</th>
                <th className="py-2.5 px-3">Origin Year</th>
                <th className="py-2.5 px-3">Cleared Year</th>
                <th className="py-2.5 px-3 text-center">Attempts</th>
                <th className="py-2.5 px-3 text-center">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {history.map((h) => (
                <tr key={h.backlog_id} className="hover:bg-slate-50">
                  <td className="py-2.5 px-3 font-mono font-semibold text-indigo-700">{h.enrollment_number}</td>
                  <td className="py-2.5 px-3">{h.student_name}</td>
                  <td className="py-2.5 px-3">{h.branch_code}</td>
                  <td className="py-2.5 px-3 font-medium">{h.subject_code} — {h.subject_name}</td>
                  <td className="py-2.5 px-3">{h.semester}</td>
                  <td className="py-2.5 px-3">{h.origin_year}</td>
                  <td className="py-2.5 px-3">{h.cleared_year || '—'}</td>
                  <td className="py-2.5 px-3 text-center font-semibold">{h.attempts_count}</td>
                  <td className="py-2.5 px-3 text-center"><StatusBadge status={h.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
