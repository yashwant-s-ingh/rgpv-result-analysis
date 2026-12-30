import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Download, Search } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';
import { EmptyState, ErrorBanner, KpiCard, LoadingState, PageHeader, StatusBadge } from '../components/UI';

export default function ResultAnalysisPage() {
  const { user, isAdmin } = useAuth();
  const { masters, academicYearId, semesterId } = useFilters();
  const [params] = useSearchParams();

  const [studentsList, setStudentsList] = useState([]);
  const [selectedStudentId, setSelectedStudentId] = useState(params.get('student_id') || '');
  const [detail, setDetail] = useState(null);
  const [tableRows, setTableRows] = useState([]);
  const [branchFilter, setBranchFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [enrSearch, setEnrSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!isAdmin && user?.student_id) {
      setSelectedStudentId(String(user.student_id));
      return;
    }
    if (isAdmin) {
      api.students({ page_size: 200 }).then((res) => {
        setStudentsList(res.items || []);
        if (!selectedStudentId && res.items?.length) {
          setSelectedStudentId(String(res.items[0].id));
        }
      }).catch(() => {});
    }
  }, [isAdmin, user]);

  const loadDetailAndTable = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const promises = [
        api.results({
          branch_id: isAdmin ? branchFilter : undefined,
          semester_id: semesterId,
          academic_year_id: academicYearId,
          result_status: statusFilter,
          enrollment_number: isAdmin ? enrSearch : undefined,
          page_size: 100,
        }),
      ];
      if (selectedStudentId) {
        promises.push(api.studentResults(selectedStudentId, { semester_id: semesterId }));
      }
      const [tbl, det] = await Promise.all(promises);
      setTableRows(tbl.items || []);
      if (det) setDetail(det);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [selectedStudentId, isAdmin, branchFilter, semesterId, academicYearId, statusFilter, enrSearch]);

  useEffect(() => {
    loadDetailAndTable();
  }, [loadDetailAndTable]);

  const chartSubjects = (detail?.subject_results || []).filter((r) => r.is_latest_effective).slice(0, 16);

  return (
    <div>
      <PageHeader
        title="Result Analysis"
        subtitle="Detailed student mark sheets, internal vs external breakdown, SGPA/CGPA progression, and filtered subject table."
        actions={
          detail?.student && (
            <button
              onClick={() => api.downloadReport('student', { student_id: detail.student.id }, 'pdf')}
              className="btn-navy text-xs"
            >
              <Download className="w-4 h-4" /> Export Student PDF
            </button>
          )
        }
      />
      <ErrorBanner message={error} onRetry={loadDetailAndTable} />

      {/* Student Selector (Admin) */}
      {isAdmin && (
        <div className="card p-4 mb-5 flex flex-wrap gap-3 items-center">
          <div className="flex-1 min-w-[240px]">
            <label className="label-text">Inspect Student</label>
            <select
              value={selectedStudentId}
              onChange={(e) => setSelectedStudentId(e.target.value)}
              className="input-field py-2"
            >
              {studentsList.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.enrollment_number} — {s.full_name} ({s.branch_code})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label-text">Branch Filter</label>
            <select value={branchFilter} onChange={(e) => setBranchFilter(e.target.value)} className="input-field py-2">
              <option value="">All Branches</option>
              {masters.branches.map((b) => <option key={b.id} value={b.id}>{b.code}</option>)}
            </select>
          </div>
          <div>
            <label className="label-text">Result Status</label>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="input-field py-2">
              <option value="">All Statuses</option>
              <option value="PASS">PASS</option>
              <option value="FAIL">FAIL</option>
              <option value="GRACE">GRACE</option>
              <option value="ABSENT">ABSENT</option>
            </select>
          </div>
          <div>
            <label className="label-text">Enrollment Filter</label>
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input value={enrSearch} onChange={(e) => setEnrSearch(e.target.value)} placeholder="0103CS..." className="input-field py-2 pl-8" />
            </div>
          </div>
        </div>
      )}

      {loading ? (
        <LoadingState />
      ) : !detail ? (
        <EmptyState title="No student result data available" />
      ) : (
        <>
          {/* Student Overview Header */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
            <KpiCard title="Student" value={detail.student.enrollment_number} subtitle={`${detail.student.full_name} · ${detail.student.branch_code}`} tone="navy" />
            <KpiCard title="Latest SGPA" value={detail.summary.latest_sgpa.toFixed(2)} subtitle={`Marks %: ${detail.summary.latest_marks_percentage.toFixed(1)}%`} tone="indigo" />
            <KpiCard title="Current CGPA" value={detail.summary.cgpa.toFixed(2)} subtitle={`Scheme: ${detail.student.grading_scheme_code}`} tone="green" />
            <KpiCard title="Pending Backlogs" value={detail.summary.pending_backlogs} subtitle={`${detail.summary.cleared_backlogs} cleared`} tone={detail.summary.pending_backlogs > 0 ? 'orange' : 'green'} />
          </div>

          {/* Visuals */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-6">
            <div className="card p-5">
              <h3 className="text-sm font-bold text-[#0F1F4B] mb-3">Subject-wise Marks (Internal vs External)</h3>
              <ResponsiveContainer width="100%" height={270}>
                <BarChart data={chartSubjects}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="subject_code" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="internal_marks" name="Internal" stackId="a" fill="#4F46E5" />
                  <Bar dataKey="external_marks" name="External" stackId="a" fill="#0F1F4B" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="card p-5">
              <h3 className="text-sm font-bold text-[#0F1F4B] mb-3">SGPA &amp; CGPA Progression</h3>
              <ResponsiveContainer width="100%" height={270}>
                <LineChart data={detail.semesters}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="semester" tick={{ fontSize: 12 }} />
                  <YAxis domain={[0, 10]} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="sgpa" name="SGPA" stroke="#4F46E5" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="cgpa" name="CGPA" stroke="#10B981" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Student Subject Marks Table (Includes all attempts for transparency) */}
          <div className="card overflow-hidden mb-6">
            <div className="px-5 py-4 border-b border-slate-100">
              <h3 className="text-sm font-bold text-[#0F1F4B]">Complete Attempt History — {detail.student.full_name}</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 text-left uppercase text-slate-500 border-b border-slate-100">
                    <th className="py-2.5 px-3">Sem</th>
                    <th className="py-2.5 px-3">Year</th>
                    <th className="py-2.5 px-3">Subject</th>
                    <th className="py-2.5 px-3">Exam</th>
                    <th className="py-2.5 px-3 text-right">Credits</th>
                    <th className="py-2.5 px-3 text-right">Internal</th>
                    <th className="py-2.5 px-3 text-right">External</th>
                    <th className="py-2.5 px-3 text-right">Total / Max</th>
                    <th className="py-2.5 px-3 text-center">Grade</th>
                    <th className="py-2.5 px-3 text-center">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {detail.subject_results.map((r) => (
                    <tr key={r.id} className={!r.is_latest_effective ? 'opacity-60 bg-slate-50/40' : ''}>
                      <td className="py-2.5 px-3">{r.semester}</td>
                      <td className="py-2.5 px-3">{r.academic_year}</td>
                      <td className="py-2.5 px-3 font-medium text-slate-800">{r.subject_code} — {r.subject_name}</td>
                      <td className="py-2.5 px-3 capitalize">{r.exam_type} (#{r.attempt_number})</td>
                      <td className="py-2.5 px-3 text-right">{r.credits}</td>
                      <td className="py-2.5 px-3 text-right tabular-nums">{r.internal_marks}</td>
                      <td className="py-2.5 px-3 text-right tabular-nums">{r.external_marks}</td>
                      <td className="py-2.5 px-3 text-right font-semibold tabular-nums">{r.total_marks} / {r.max_marks}</td>
                      <td className="py-2.5 px-3 text-center font-bold text-[#0F1F4B]">{r.grade}</td>
                      <td className="py-2.5 px-3 text-center"><StatusBadge status={r.result_status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Filtered Records Table for Admin */}
          {isAdmin && (
            <div className="card overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-100">
                <h3 className="text-sm font-bold text-[#0F1F4B]">Filtered Examination Results ({tableRows.length} shown)</h3>
              </div>
              <div className="overflow-x-auto max-h-96">
                <table className="w-full text-xs">
                  <thead className="sticky top-0 bg-slate-50 border-b border-slate-100">
                    <tr className="text-left uppercase text-slate-500">
                      <th className="py-2.5 px-3">Enrollment</th>
                      <th className="py-2.5 px-3">Student</th>
                      <th className="py-2.5 px-3">Branch</th>
                      <th className="py-2.5 px-3">Sem</th>
                      <th className="py-2.5 px-3">Subject</th>
                      <th className="py-2.5 px-3 text-right">Total</th>
                      <th className="py-2.5 px-3 text-center">Grade</th>
                      <th className="py-2.5 px-3 text-center">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {tableRows.map((r) => (
                      <tr key={r.id} className="hover:bg-slate-50">
                        <td className="py-2 px-3 font-mono font-semibold text-indigo-700">{r.enrollment_number}</td>
                        <td className="py-2 px-3">{r.student_name}</td>
                        <td className="py-2 px-3">{r.branch_code}</td>
                        <td className="py-2 px-3">{r.semester}</td>
                        <td className="py-2 px-3">{r.subject_code}</td>
                        <td className="py-2 px-3 text-right tabular-nums">{r.total_marks}/{r.max_marks}</td>
                        <td className="py-2 px-3 text-center font-semibold">{r.grade}</td>
                        <td className="py-2 px-3 text-center"><StatusBadge status={r.result_status} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
