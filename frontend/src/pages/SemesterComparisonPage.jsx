import React, { useCallback, useEffect, useState } from 'react';
import { ArrowDownRight, ArrowUpRight, Minus } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';
import { EmptyState, ErrorBanner, KpiCard, LoadingState, PageHeader } from '../components/UI';

export default function SemesterComparisonPage() {
  const { isAdmin } = useAuth();
  const { masters, branchId, setBranchId, academicYearId } = useFilters();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.semesterComparison({ branch_id: isAdmin ? branchId : undefined, academic_year_id: academicYearId });
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [isAdmin, branchId, academicYearId]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <LoadingState label="Comparing semester trends..." />;

  const sems = data?.semesters || [];
  const traj = data?.trajectory_summary || {};

  return (
    <div>
      <PageHeader
        title="Semester-wise Performance Comparison"
        subtitle="Track SGPA/CGPA progression, passed-subject ratios, backlog trends, and improvement/decline trajectories."
        actions={
          isAdmin && (
            <select value={branchId} onChange={(e) => setBranchId(e.target.value)} className="input-field w-auto py-2 text-xs">
              <option value="">All Branches</option>
              {masters.branches.map((b) => <option key={b.id} value={b.id}>{b.code} — {b.name}</option>)}
            </select>
          )
        }
      />
      <ErrorBanner message={error} onRetry={load} />

      {sems.length === 0 ? (
        <EmptyState title="No semester data available" />
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
            <KpiCard title="Improved Performance" value={traj.improved_count ?? 0} subtitle="SGPA gain ≥ +0.40" icon={ArrowUpRight} tone="green" />
            <KpiCard title="Consistent Performance" value={traj.consistent_count ?? 0} subtitle="Within ±0.40 SGPA" icon={Minus} tone="indigo" />
            <KpiCard title="Declining Performance" value={traj.declining_count ?? 0} subtitle="SGPA drop ≤ -0.40" icon={ArrowDownRight} tone="red" />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-6">
            <div className="card p-5">
              <h3 className="text-sm font-bold text-[#0F1F4B] mb-4">SGPA vs CGPA Across Semesters</h3>
              <ResponsiveContainer width="100%" height={270}>
                <LineChart data={sems}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="semester" tick={{ fontSize: 12 }} />
                  <YAxis domain={[0, 10]} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="avg_sgpa" name="Avg SGPA" stroke="#4F46E5" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="avg_cgpa" name="Avg CGPA" stroke="#0F1F4B" strokeWidth={2.5} strokeDasharray="4 4" />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="card p-5">
              <h3 className="text-sm font-bold text-[#0F1F4B] mb-4">Passed Subjects % &amp; Active Backlogs</h3>
              <ResponsiveContainer width="100%" height={270}>
                <BarChart data={sems}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="semester" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="passed_subjects_pct" name="Passed Subjects %" fill="#10B981" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="active_backlogs" name="Pending Backlogs" fill="#F59E0B" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card overflow-hidden mb-6">
            <div className="px-5 py-4 border-b border-slate-100">
              <h3 className="text-sm font-bold text-[#0F1F4B]">Semester Comparison Summary</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 text-left uppercase text-slate-500 border-b border-slate-100">
                    <th className="py-3 px-4">Semester</th>
                    <th className="py-3 px-4 text-right">Records</th>
                    <th className="py-3 px-4 text-right">Avg SGPA</th>
                    <th className="py-3 px-4 text-right">Avg CGPA</th>
                    <th className="py-3 px-4 text-right">Marks %</th>
                    <th className="py-3 px-4 text-right">Passed Subj %</th>
                    <th className="py-3 px-4 text-right">Backlogs</th>
                    <th className="py-3 px-4">Trend</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {sems.map((s) => (
                    <tr key={s.semester}>
                      <td className="py-2.5 px-4 font-bold text-[#0F1F4B]">{s.semester}</td>
                      <td className="py-2.5 px-4 text-right">{s.students_count}</td>
                      <td className="py-2.5 px-4 text-right font-semibold">{s.avg_sgpa.toFixed(2)}</td>
                      <td className="py-2.5 px-4 text-right">{s.avg_cgpa.toFixed(2)}</td>
                      <td className="py-2.5 px-4 text-right">{s.avg_marks_pct.toFixed(1)}%</td>
                      <td className="py-2.5 px-4 text-right text-emerald-700 font-semibold">{s.passed_subjects_pct.toFixed(1)}%</td>
                      <td className="py-2.5 px-4 text-right text-amber-700 font-semibold">{s.active_backlogs}</td>
                      <td className="py-2.5 px-4 capitalize font-semibold">
                        <span className={s.trend === 'improved' ? 'text-emerald-600' : s.trend === 'declined' ? 'text-rose-600' : 'text-slate-500'}>
                          {s.trend} {s.sgpa_delta !== 0 ? `(${s.sgpa_delta > 0 ? '+' : ''}${s.sgpa_delta})` : ''}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {isAdmin && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="card p-5">
                <h3 className="text-sm font-bold text-emerald-700 mb-3">Most Improved Students</h3>
                <div className="divide-y divide-slate-100 text-xs">
                  {(data.improved_students || []).map((st) => (
                    <div key={st.student_id} className="py-2.5 flex items-center justify-between">
                      <span><strong>{st.full_name}</strong> ({st.branch_code}) · {st.from_semester} → {st.to_semester}</span>
                      <span className="font-bold text-emerald-700">+{st.change.toFixed(2)} SGPA</span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="card p-5">
                <h3 className="text-sm font-bold text-rose-700 mb-3">Declining Performance Alerts</h3>
                <div className="divide-y divide-slate-100 text-xs">
                  {(data.declining_students || []).map((st) => (
                    <div key={st.student_id} className="py-2.5 flex items-center justify-between">
                      <span><strong>{st.full_name}</strong> ({st.branch_code}) · {st.from_semester} → {st.to_semester}</span>
                      <span className="font-bold text-rose-700">{st.change.toFixed(2)} SGPA</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
