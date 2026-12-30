import React, { useCallback, useEffect, useState } from 'react';
import { Award, Medal, Trophy } from 'lucide-react';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';
import { EmptyState, ErrorBanner, KpiCard, LoadingState, PageHeader } from '../components/UI';

export default function TopperAnalysisPage() {
  const { masters, academicYearId, semesterId, branchId, setBranchId } = useFilters();
  const [schemeId, setSchemeId] = useState('');
  const [rankBy, setRankBy] = useState('cgpa');
  const [excludeBacklogs, setExcludeBacklogs] = useState(true);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.toppers({
        grading_scheme_id: schemeId,
        branch_id: branchId,
        semester_id: semesterId,
        academic_year_id: academicYearId,
        rank_by: rankBy,
        exclude_with_backlogs: excludeBacklogs,
      });
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [schemeId, branchId, semesterId, academicYearId, rankBy, excludeBacklogs]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <LoadingState label="Computing scheme-aware rankings..." />;

  return (
    <div>
      <PageHeader
        title="Topper & Ranking Analysis"
        subtitle="Configurable scheme-isolated rankings — never mixes incomparable examination schemes."
      />
      <ErrorBanner message={error} onRetry={load} />

      <div className="card p-4 mb-5 flex flex-wrap gap-3 items-end">
        <div>
          <label className="label-text">Grading Scheme</label>
          <select value={schemeId} onChange={(e) => setSchemeId(e.target.value)} className="input-field py-2 text-xs">
            {masters.grading_schemes.map((gs) => (
              <option key={gs.id} value={gs.id}>{gs.code} — {gs.name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label-text">Rank Criterion</label>
          <select value={rankBy} onChange={(e) => setRankBy(e.target.value)} className="input-field py-2 text-xs">
            <option value="cgpa">CGPA</option>
            <option value="sgpa">SGPA</option>
            <option value="marks_percentage">Marks Percentage</option>
          </select>
        </div>
        <div>
          <label className="label-text">Branch</label>
          <select value={branchId} onChange={(e) => setBranchId(e.target.value)} className="input-field py-2 text-xs">
            <option value="">All Branches</option>
            {masters.branches.map((b) => <option key={b.id} value={b.id}>{b.code}</option>)}
          </select>
        </div>
        <label className="flex items-center gap-2 text-xs text-slate-700 pb-2.5">
          <input type="checkbox" checked={excludeBacklogs} onChange={(e) => setExcludeBacklogs(e.target.checked)} />
          Exclude students with pending backlogs
        </label>
      </div>

      {data?.note && (
        <div className="mb-5 rounded-xl bg-indigo-50/70 border border-indigo-200/70 px-4 py-2.5 text-xs text-indigo-900">
          {data.note}
        </div>
      )}

      {!data?.top_10?.length ? (
        <EmptyState title="No eligible ranked students in this scheme/filter" />
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
            <KpiCard title="Highest CGPA" value={(data.highest_cgpa ?? 0).toFixed(2)} subtitle={data.scheme?.code} icon={Trophy} tone="indigo" />
            <KpiCard title="Highest SGPA" value={(data.highest_sgpa ?? 0).toFixed(2)} subtitle="Top semester result" icon={Award} tone="green" />
            <KpiCard title="Topper" value={data.top_10[0]?.full_name} subtitle={`${data.top_10[0]?.enrollment_number} (${data.top_10[0]?.branch_code})`} icon={Medal} tone="navy" />
          </div>

          <div className="card overflow-hidden mb-6">
            <div className="px-5 py-4 border-b border-slate-100">
              <h3 className="text-sm font-bold text-[#0F1F4B]">Top 10 Overall Ranking</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-slate-50 text-left text-xs uppercase text-slate-500 border-b border-slate-100">
                    <th className="py-3 px-4">Rank</th>
                    <th className="py-3 px-4">Enrollment</th>
                    <th className="py-3 px-4">Student Name</th>
                    <th className="py-3 px-4">Branch</th>
                    <th className="py-3 px-4">Semester</th>
                    <th className="py-3 px-4 text-right">SGPA</th>
                    <th className="py-3 px-4 text-right">CGPA</th>
                    <th className="py-3 px-4 text-right">Marks %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.top_10.map((t) => (
                    <tr key={t.student_id} className="hover:bg-indigo-50/30">
                      <td className="py-3 px-4">
                        <span className={`inline-flex w-7 h-7 rounded-full items-center justify-center text-xs font-bold ${t.rank === 1 ? 'bg-amber-400 text-amber-950' : t.rank === 2 ? 'bg-slate-200 text-slate-800' : t.rank === 3 ? 'bg-orange-200 text-orange-900' : 'bg-indigo-50 text-indigo-700'}`}>
                          {t.rank}
                        </span>
                      </td>
                      <td className="py-3 px-4 font-mono text-xs font-semibold text-indigo-700">{t.enrollment_number}</td>
                      <td className="py-3 px-4 font-semibold text-slate-800">{t.full_name}</td>
                      <td className="py-3 px-4">{t.branch_code}</td>
                      <td className="py-3 px-4">{t.semester}</td>
                      <td className="py-3 px-4 text-right tabular-nums">{t.sgpa.toFixed(2)}</td>
                      <td className="py-3 px-4 text-right font-bold text-[#0F1F4B] tabular-nums">{t.cgpa.toFixed(2)}</td>
                      <td className="py-3 px-4 text-right tabular-nums">{t.marks_percentage.toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-6">
            <div className="card p-5">
              <h3 className="text-sm font-bold text-[#0F1F4B] mb-3">Branch-wise Toppers</h3>
              <div className="divide-y divide-slate-100 text-xs">
                {data.branch_toppers.map((b) => (
                  <div key={b.branch_code} className="py-2.5 flex items-center justify-between">
                    <div>
                      <span className="px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-semibold mr-2">{b.branch_code}</span>
                      <strong className="text-slate-800">{b.full_name}</strong>
                      <span className="text-slate-500 ml-2">{b.enrollment_number}</span>
                    </div>
                    <span className="font-bold text-[#0F1F4B]">CGPA {b.cgpa.toFixed(2)}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="card p-5">
              <h3 className="text-sm font-bold text-[#0F1F4B] mb-3">Semester-wise Toppers</h3>
              <div className="divide-y divide-slate-100 text-xs">
                {data.semester_toppers.map((s) => (
                  <div key={s.semester} className="py-2.5 flex items-center justify-between">
                    <div>
                      <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold mr-2">{s.semester}</span>
                      <strong className="text-slate-800">{s.full_name}</strong>
                      <span className="text-slate-500 ml-2">({s.branch_code})</span>
                    </div>
                    <span className="font-bold text-[#0F1F4B]">SGPA {s.sgpa.toFixed(2)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-100">
              <h3 className="text-sm font-bold text-[#0F1F4B]">Subject-wise Highest Scorers</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 text-left uppercase text-slate-500 border-b border-slate-100">
                    <th className="py-2.5 px-3">Subject</th>
                    <th className="py-2.5 px-3">Branch</th>
                    <th className="py-2.5 px-3">Student</th>
                    <th className="py-2.5 px-3 text-right">Marks</th>
                    <th className="py-2.5 px-3 text-center">Grade</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.subject_toppers.map((st, idx) => (
                    <tr key={idx}>
                      <td className="py-2 px-3 font-medium">{st.subject_code} — {st.subject_name}</td>
                      <td className="py-2 px-3">{st.branch_code}</td>
                      <td className="py-2 px-3">{st.student_name} ({st.enrollment_number})</td>
                      <td className="py-2 px-3 text-right font-semibold">{st.marks_obtained}/{st.max_marks} ({st.percentage.toFixed(1)}%)</td>
                      <td className="py-2 px-3 text-center font-bold text-emerald-700">{st.grade}</td>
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
