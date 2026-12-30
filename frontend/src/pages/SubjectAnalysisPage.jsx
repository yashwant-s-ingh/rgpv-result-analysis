import React, { useCallback, useEffect, useState } from 'react';
import { AlertTriangle, Download } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';
import { EmptyState, ErrorBanner, LoadingState, PageHeader } from '../components/UI';

export default function SubjectAnalysisPage() {
  const { isAdmin } = useAuth();
  const { masters, academicYearId, semesterId, branchId, setBranchId } = useFilters();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.subjectAnalytics({ academic_year_id: academicYearId, semester_id: semesterId, branch_id: branchId });
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [academicYearId, semesterId, branchId]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <LoadingState label="Analyzing subject-wise performance..." />;

  const subjects = data?.subjects || [];
  const difficult = data?.most_difficult || [];

  return (
    <div>
      <PageHeader
        title="Subject-wise Performance Analysis"
        subtitle="Pass/fail rates, average marks, difficulty ranking, and subjects with consistently high failure rates."
        actions={
          <>
            <select value={branchId} onChange={(e) => setBranchId(e.target.value)} className="input-field w-auto py-2 text-xs">
              <option value="">All Branches</option>
              {masters.branches.map((b) => <option key={b.id} value={b.id}>{b.code} — {b.name}</option>)}
            </select>
            {isAdmin && (
              <button
                onClick={() => api.downloadReport('subjects', { academic_year_id: academicYearId, semester_id: semesterId, branch_id: branchId }, 'pdf')}
                className="btn-navy text-xs"
              >
                <Download className="w-4 h-4" /> Subject PDF
              </button>
            )}
          </>
        }
      />
      <ErrorBanner message={error} onRetry={load} />

      {subjects.length === 0 ? (
        <EmptyState title="No subject statistics found" />
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-6">
            <div className="card p-5">
              <h3 className="text-sm font-bold text-[#0F1F4B] mb-1">Highest Failure Rate Subjects</h3>
              <p className="text-xs text-slate-500 mb-4">Subjects requiring urgent faculty intervention</p>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={data.highest_failure_rate.slice(0, 8)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="code" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="fail_percentage" name="Fail %" fill="#EF4444" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="avg_percentage" name="Avg Marks %" fill="#4F46E5" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="card p-5">
              <h3 className="text-sm font-bold text-[#0F1F4B] mb-1">Most Difficult Subjects (Composite Index)</h3>
              <p className="text-xs text-slate-500 mb-4">Weighted from failure rate (65%) and inverse avg marks (35%)</p>
              <div className="space-y-2.5 max-h-[280px] overflow-y-auto pr-1">
                {difficult.slice(0, 7).map((s, idx) => (
                  <div key={s.subject_id} className="flex items-center justify-between gap-3 rounded-xl bg-slate-50 px-3.5 py-2.5 border border-slate-100">
                    <div className="min-w-0">
                      <p className="text-xs font-bold text-[#0F1F4B] truncate">
                        #{idx + 1} · {s.code} — {s.name}
                      </p>
                      <p className="text-[11px] text-slate-500">{s.branch_code} · {s.semester} · Avg {s.avg_percentage.toFixed(1)}%</p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {s.consistent_high_failure && (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-50 text-rose-700 border border-rose-200">
                          <AlertTriangle className="w-3 h-3" /> High Fail
                        </span>
                      )}
                      <span className="text-xs font-bold text-rose-600">{s.fail_percentage.toFixed(1)}% fail</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-100">
              <h3 className="text-sm font-bold text-[#0F1F4B]">Complete Subject Ranking ({subjects.length} subjects)</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 text-left uppercase text-slate-500 border-b border-slate-100">
                    <th className="py-3 px-3">Code</th>
                    <th className="py-3 px-3">Subject Name</th>
                    <th className="py-3 px-3">Branch</th>
                    <th className="py-3 px-3">Sem</th>
                    <th className="py-3 px-3 text-right">Students</th>
                    <th className="py-3 px-3 text-right">Pass</th>
                    <th className="py-3 px-3 text-right">Fail</th>
                    <th className="py-3 px-3 text-right">Pass %</th>
                    <th className="py-3 px-3 text-right">Avg Marks</th>
                    <th className="py-3 px-3 text-right">Low / High</th>
                    <th className="py-3 px-3 text-right">Avg GP</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {subjects.map((s) => (
                    <tr key={s.subject_id} className="hover:bg-slate-50/70">
                      <td className="py-2.5 px-3 font-mono font-semibold text-indigo-700">{s.code}</td>
                      <td className="py-2.5 px-3 font-medium text-slate-800">{s.name}</td>
                      <td className="py-2.5 px-3">{s.branch_code}</td>
                      <td className="py-2.5 px-3">{s.semester}</td>
                      <td className="py-2.5 px-3 text-right tabular-nums">{s.students_count}</td>
                      <td className="py-2.5 px-3 text-right text-emerald-700 font-semibold">{s.passed_count}</td>
                      <td className="py-2.5 px-3 text-right text-rose-700 font-semibold">{s.failed_count}</td>
                      <td className="py-2.5 px-3 text-right font-bold">{s.pass_percentage.toFixed(1)}%</td>
                      <td className="py-2.5 px-3 text-right tabular-nums">{s.avg_marks.toFixed(1)}/{s.max_marks}</td>
                      <td className="py-2.5 px-3 text-right tabular-nums text-slate-500">{s.lowest_marks} / {s.highest_marks}</td>
                      <td className="py-2.5 px-3 text-right font-semibold text-[#0F1F4B]">{s.avg_grade_point.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
