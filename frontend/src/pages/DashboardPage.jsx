import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertOctagon,
  AlertTriangle,
  Award,
  Brain,
  Building2,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  TrendingUp,
  UploadCloud,
  UserPlus,
  Users,
  XCircle,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';
import {
  EmptyState,
  ErrorBanner,
  KpiCard,
  LoadingState,
  PageHeader,
  StatusBadge,
} from '../components/UI';

export default function DashboardPage() {
  const { user, isAdmin } = useAuth();
  const navigate = useNavigate();
  const { academicYearId, semesterId, branchId, setBranchId, masters } = useFilters();

  const [data, setData] = useState(null);
  const [studentDetail, setStudentDetail] = useState(null);
  const [studentInsight, setStudentInsight] = useState(null);
  const [colleges, setColleges] = useState([]);
  const [mlResult, setMlResult] = useState(null);
  const [mlAlgo, setMlAlgo] = useState('random_forest');
  const [mlLoading, setMlLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      if (isAdmin) {
        const [dash, colData] = await Promise.all([
          api.dashboard({ academic_year_id: academicYearId, semester_id: semesterId, branch_id: branchId }),
          api.colleges({ academic_year_id: academicYearId, semester_id: semesterId }),
        ]);
        setData(dash);
        setColleges(colData.colleges || []);
      } else if (user?.student_id) {
        const [detail, insight] = await Promise.all([
          api.studentResults(user.student_id, { semester_id: semesterId }),
          api.studentInsights(user.student_id),
        ]);
        setStudentDetail(detail);
        setStudentInsight(insight);
      } else {
        setStudentDetail(null);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [isAdmin, user, academicYearId, semesterId, branchId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleTrainML = async () => {
    setMlLoading(true);
    setError('');
    try {
      const res = await api.trainML({ algorithm: mlAlgo, branch_id: branchId ? Number(branchId) : null });
      setMlResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setMlLoading(false);
    }
  };

  if (loading) return <LoadingState label="Computing live academic analytics..." />;

  // STUDENT DASHBOARD
  if (!isAdmin) {
    if (!studentDetail) {
      return (
        <div>
          <PageHeader title="Student Dashboard" subtitle={`Welcome, ${user?.full_name}`} />
          <EmptyState
            title="No linked student profile yet"
            message="Your login account is not yet linked to an enrollment record with uploaded results. Contact your college administrator."
          />
        </div>
      );
    }
    const { student, summary, semesters, backlogs } = studentDetail;
    return (
      <div>
        <PageHeader
          title={`Welcome, ${student.full_name}`}
          subtitle={`${student.enrollment_number} · ${student.branch_name} · Batch ${student.admission_batch} · Scheme ${student.grading_scheme_code}`}
          actions={
            <button
              onClick={() => api.downloadReport('student', { student_id: student.id }, 'pdf')}
              className="btn-navy"
            >
              <Download className="w-4 h-4" />
              Download My Report (PDF)
            </button>
          }
        />
        <ErrorBanner message={error} onRetry={loadData} />

        {summary.semesters_completed === 0 && (
          <div className="card p-6 mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-indigo-100 bg-indigo-50/40">
            <div>
              <h3 className="text-sm font-bold text-[#0F1F4B]">No examination results uploaded yet</h3>
              <p className="text-xs text-slate-600 mt-1">
                Your enrollment (<strong>{student.enrollment_number}</strong>) is linked. Once your institution uploads results for your batch, your SGPA, CGPA, subjects, and reports will appear here automatically.
              </p>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
          <KpiCard title="Current CGPA" value={summary.cgpa.toFixed(2)} subtitle={`Scheme: ${student.grading_scheme_code}`} icon={Award} tone="indigo" />
          <KpiCard title="Latest SGPA" value={summary.latest_sgpa.toFixed(2)} subtitle={`${summary.semesters_completed} semesters completed`} icon={TrendingUp} tone="green" />
          <KpiCard title="Latest Marks %" value={`${summary.latest_marks_percentage.toFixed(1)}%`} subtitle="Distinct from SGPA/CGPA" icon={CheckCircle2} tone="navy" />
          <KpiCard
            title="Pending Backlogs"
            value={summary.pending_backlogs}
            subtitle={`${summary.cleared_backlogs} cleared previously`}
            icon={AlertTriangle}
            tone={summary.pending_backlogs > 0 ? 'orange' : 'green'}
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 mb-6">
          <div className="card p-5 lg:col-span-2">
            <h3 className="text-sm font-bold text-[#0F1F4B] mb-4">SGPA &amp; CGPA Progression</h3>
            {semesters.length ? (
              <ResponsiveContainer width="100%" height={270}>
                <LineChart data={semesters}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="semester" tick={{ fontSize: 12 }} />
                  <YAxis domain={[0, 10]} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="sgpa" name="SGPA" stroke="#4F46E5" strokeWidth={2.5} dot={{ r: 4 }} />
                  <Line type="monotone" dataKey="cgpa" name="CGPA" stroke="#0F1F4B" strokeWidth={2.5} strokeDasharray="5 5" />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState title="No semester trend yet" />
            )}
          </div>

          <div className="card p-5">
            <div className="flex items-center gap-2 mb-3">
              <div className="p-2 rounded-xl bg-indigo-50 text-indigo-600">
                <Brain className="w-4 h-4" />
              </div>
              <h3 className="text-sm font-bold text-[#0F1F4B]">Personalized Study Insights</h3>
            </div>
            {studentInsight?.status === 'ready' ? (
              <div className="space-y-3 text-xs">
                <div className="flex items-center justify-between bg-slate-50 rounded-xl p-3">
                  <span className="text-slate-600">Estimated Next SGPA (Trend)</span>
                  <span className="font-bold text-[#0F1F4B] text-sm">{studentInsight.estimated_next_sgpa.toFixed(2)}</span>
                </div>
                <div className="flex items-center justify-between bg-slate-50 rounded-xl p-3">
                  <span className="text-slate-600">Support Priority</span>
                  <StatusBadge status={studentInsight.risk_tier} />
                </div>
                <ul className="space-y-2 text-slate-600 list-disc pl-4 leading-relaxed">
                  {studentInsight.suggestions.map((tip, idx) => (
                    <li key={idx}>{tip}</li>
                  ))}
                </ul>
                <p className="text-[11px] text-slate-400 italic pt-1 border-t border-slate-100">
                  {studentInsight.disclaimer}
                </p>
              </div>
            ) : (
              <p className="text-xs text-slate-500">More semester history is needed for personalized insights.</p>
            )}
          </div>
        </div>

        <div className="card p-5">
          <h3 className="text-sm font-bold text-[#0F1F4B] mb-3">Backlog History</h3>
          {backlogs.length === 0 ? (
            <p className="text-sm text-emerald-700 bg-emerald-50 rounded-xl p-4">Clean record — no backlog history found.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-100">
                    <th className="py-2.5 px-3">Subject</th>
                    <th className="py-2.5 px-3">Semester</th>
                    <th className="py-2.5 px-3">Origin Year</th>
                    <th className="py-2.5 px-3">Attempts</th>
                    <th className="py-2.5 px-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {backlogs.map((b) => (
                    <tr key={b.id}>
                      <td className="py-2.5 px-3 font-medium text-slate-800">{b.subject_code} — {b.subject_name}</td>
                      <td className="py-2.5 px-3">{b.semester}</td>
                      <td className="py-2.5 px-3">{b.origin_year}</td>
                      <td className="py-2.5 px-3">{b.attempts_count}</td>
                      <td className="py-2.5 px-3"><StatusBadge status={b.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    );
  }

  // ADMIN DASHBOARD
  const kpis = data?.kpis || {};
  const charts = data?.charts || {};

  return (
    <div>
      <PageHeader
        title="Academic Analytics Dashboard"
        subtitle="Real-time metrics calculated directly from database examination records."
        actions={
          <>
            <select
              value={branchId}
              onChange={(e) => setBranchId(e.target.value)}
              className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700"
            >
              <option value="">All Branches</option>
              {masters.branches.map((b) => (
                <option key={b.id} value={b.id}>{b.code} — {b.name}</option>
              ))}
            </select>
            <button onClick={() => api.downloadReport('college', { academic_year_id: academicYearId, semester_id: semesterId }, 'pdf')} className="btn-navy text-xs">
              <Download className="w-4 h-4" />
              College PDF
            </button>
          </>
        }
      />

      <ErrorBanner message={error} onRetry={loadData} />

      {/* Clean First-Run Onboarding Banner when DB has 0 results */}
      {(kpis.total_results_uploaded ?? 0) === 0 && (
        <div className="card p-8 mb-6 border-indigo-100 bg-gradient-to-br from-white via-white to-indigo-50/50">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 text-[11px] font-semibold mb-3">
              Clean Database · Ready for Real Data
            </span>
            <h2 className="text-xl font-bold text-[#0F1F4B] tracking-tight">
              Your workspace is ready — upload your first examination result sheet
            </h2>
            <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">
              No placeholder or fake records are stored in your database. Import a CSV or Excel result file to automatically create student profiles, calculate SGPA/CGPA, track backlogs, and unlock all dashboard charts.
            </p>
            <div className="mt-5 flex flex-wrap gap-3">
              <button onClick={() => navigate('/upload')} className="btn-primary">
                <UploadCloud className="w-4 h-4" /> Upload Result Sheet
              </button>
              <button onClick={() => navigate('/students')} className="btn-secondary">
                <UserPlus className="w-4 h-4" /> Add Student Manually
              </button>
              <button onClick={() => navigate('/settings')} className="btn-secondary">
                <Building2 className="w-4 h-4" /> Configure Institution &amp; Schemes
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 8 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <KpiCard title="Total Students" value={kpis.total_students ?? 0} subtitle="Active profiles" icon={Users} tone="navy" />
        <KpiCard title="Results Uploaded" value={kpis.total_results_uploaded ?? 0} subtitle={`${kpis.effective_subject_results ?? 0} effective latest`} icon={FileSpreadsheet} tone="indigo" />
        <KpiCard title="Overall Pass %" value={`${(kpis.pass_percentage ?? 0).toFixed(1)}%`} subtitle="Across effective results" icon={CheckCircle2} tone="green" />
        <KpiCard title="Overall Fail %" value={`${(kpis.fail_percentage ?? 0).toFixed(1)}%`} subtitle="Failed / Absent" icon={XCircle} tone="red" />
        <KpiCard title="Total Backlogs" value={kpis.total_backlogs ?? 0} subtitle="Deduplicated pending" icon={AlertOctagon} tone="orange" />
        <KpiCard title="Average SGPA" value={(kpis.avg_sgpa ?? 0).toFixed(2)} subtitle="Credit-weighted scale" icon={TrendingUp} tone="indigo" />
        <KpiCard title="Highest SGPA" value={(kpis.highest_sgpa ?? 0).toFixed(2)} subtitle="Peak semester score" icon={Award} tone="green" />
        <KpiCard title="Students w/ Backlogs" value={kpis.students_with_backlogs ?? 0} subtitle="Unique pending students" icon={AlertTriangle} tone="orange" />
      </div>

      {/* 6 Interactive Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-6">
        {/* Chart 1: Pass vs Fail Pie */}
        <div className="card p-5">
          <h3 className="text-sm font-bold text-[#0F1F4B] mb-1">Pass vs Fail Distribution</h3>
          <p className="text-xs text-slate-500 mb-4">Based on latest effective subject attempts</p>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={charts.pass_vs_fail || []}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={62}
                outerRadius={95}
                paddingAngle={3}
                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(1)}%`}
              >
                {(charts.pass_vs_fail || []).map((entry, idx) => (
                  <Cell key={idx} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Chart 2: Branch-wise Performance Bar */}
        <div className="card p-5">
          <h3 className="text-sm font-bold text-[#0F1F4B] mb-1">Branch-wise Performance</h3>
          <p className="text-xs text-slate-500 mb-4">Pass percentage vs average marks percentage</p>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={charts.branch_performance || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="branch_code" tick={{ fontSize: 12 }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="pass_percentage" name="Pass %" fill="#10B981" radius={[6, 6, 0, 0]} />
              <Bar dataKey="avg_marks_pct" name="Avg Marks %" fill="#4F46E5" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Chart 3: Semester-wise SGPA Line */}
        <div className="card p-5">
          <h3 className="text-sm font-bold text-[#0F1F4B] mb-1">Semester-wise SGPA &amp; CGPA Trend</h3>
          <p className="text-xs text-slate-500 mb-4">Average progression across semesters</p>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={charts.semester_sgpa_trend || []}>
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

        {/* Chart 4: Subject-wise Average Marks */}
        <div className="card p-5">
          <h3 className="text-sm font-bold text-[#0F1F4B] mb-1">Subject-wise Average Marks %</h3>
          <p className="text-xs text-slate-500 mb-4">Lowest scoring subjects shown first to flag weak areas</p>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={charts.subject_averages || []} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="subject_code" tick={{ fontSize: 11 }} width={62} />
              <Tooltip formatter={(val) => [`${val}%`, 'Avg Marks']} />
              <Bar dataKey="avg_marks_pct" name="Avg Marks %" fill="#0F1F4B" radius={[0, 6, 6, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Chart 5: Academic Performance Distribution */}
        <div className="card p-5">
          <h3 className="text-sm font-bold text-[#0F1F4B] mb-1">SGPA Performance Distribution</h3>
          <p className="text-xs text-slate-500 mb-4">Semester records grouped by SGPA bands</p>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={charts.performance_distribution || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="range" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" name="Students/Sem Records" fill="#4F46E5" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Chart 6: Backlog Distribution */}
        <div className="card p-5">
          <h3 className="text-sm font-bold text-[#0F1F4B] mb-1">Backlog Distribution by Semester</h3>
          <p className="text-xs text-slate-500 mb-4">Pending vs cleared unique subject backlogs</p>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={charts.backlog_distribution || []}>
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

      {/* Authorized College Comparison */}
      {colleges.length > 1 && (
        <div className="card p-5 mb-6">
          <div className="flex items-center gap-2 mb-3">
            <Building2 className="w-4 h-4 text-indigo-600" />
            <h3 className="text-sm font-bold text-[#0F1F4B]">Authorized College-wise Comparison</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs uppercase text-slate-500 border-b border-slate-100">
                  <th className="py-2.5 px-3">Code</th>
                  <th className="py-2.5 px-3">College Name</th>
                  <th className="py-2.5 px-3">City</th>
                  <th className="py-2.5 px-3 text-right">Students</th>
                  <th className="py-2.5 px-3 text-right">Pass %</th>
                  <th className="py-2.5 px-3 text-right">Avg SGPA</th>
                  <th className="py-2.5 px-3 text-right">Backlogs</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {colleges.map((c) => (
                  <tr key={c.college_id} className="hover:bg-slate-50/70">
                    <td className="py-2.5 px-3 font-mono text-xs font-semibold text-indigo-700">{c.code}</td>
                    <td className="py-2.5 px-3 font-medium text-slate-800">{c.name}</td>
                    <td className="py-2.5 px-3 text-slate-500">{c.city || '-'}</td>
                    <td className="py-2.5 px-3 text-right tabular-nums">{c.total_students}</td>
                    <td className="py-2.5 px-3 text-right font-semibold text-emerald-700">{c.pass_percentage.toFixed(1)}%</td>
                    <td className="py-2.5 px-3 text-right font-semibold text-[#0F1F4B]">{c.avg_sgpa.toFixed(2)}</td>
                    <td className="py-2.5 px-3 text-right text-amber-700 font-semibold">{c.total_backlogs}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Optional AI / ML Performance Intelligence Module */}
      <div className="card p-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2.5">
            <div className="p-2.5 rounded-xl bg-indigo-50 text-indigo-600">
              <Brain className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-[#0F1F4B]">AI Performance Intelligence (Optional ML Module)</h3>
              <p className="text-xs text-slate-500">Scikit-learn early-warning analysis to identify students needing academic support.</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={mlAlgo}
              onChange={(e) => setMlAlgo(e.target.value)}
              className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium"
            >
              <option value="random_forest">Random Forest</option>
              <option value="logistic_regression">Logistic Regression</option>
              <option value="decision_tree">Decision Tree</option>
            </select>
            <button onClick={handleTrainML} disabled={mlLoading} className="btn-primary text-xs">
              {mlLoading ? 'Training...' : 'Train & Evaluate'}
            </button>
          </div>
        </div>

        {!mlResult ? (
          <div className="rounded-xl bg-slate-50 border border-dashed border-slate-200 p-5 text-xs text-slate-500">
            Select an algorithm and click <strong>Train &amp; Evaluate</strong> to run live preprocessing, train/test evaluation,
            feature importance, and support-risk scoring. Statistical estimates are never guaranteed predictions.
          </div>
        ) : mlResult.status !== 'trained' ? (
          <div className="rounded-xl bg-amber-50 border border-amber-200 p-4 text-xs text-amber-800">
            <p className="font-semibold mb-1">{mlResult.status.replaceAll('_', ' ').toUpperCase()}</p>
            <p>{mlResult.message}</p>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="rounded-xl bg-amber-50/80 border border-amber-200 px-4 py-2.5 text-xs text-amber-900">
              {mlResult.disclaimer}
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[
                ['Accuracy', `${mlResult.metrics.accuracy}%`],
                ['Precision', `${mlResult.metrics.precision}%`],
                ['Recall', `${mlResult.metrics.recall}%`],
                ['F1 Score', `${mlResult.metrics.f1_score}%`],
              ].map(([lbl, val]) => (
                <div key={lbl} className="rounded-xl bg-slate-50 p-3 text-center border border-slate-100">
                  <p className="text-[11px] uppercase font-semibold text-slate-500">{lbl}</p>
                  <p className="text-lg font-bold text-[#0F1F4B] mt-0.5">{val}</p>
                </div>
              ))}
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div>
                <p className="text-xs font-semibold text-slate-600 mb-2">Feature Importance (%)</p>
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={mlResult.feature_importance} layout="vertical" margin={{ left: 30 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis type="number" tick={{ fontSize: 10 }} />
                    <YAxis type="category" dataKey="feature" tick={{ fontSize: 10 }} width={95} />
                    <Tooltip />
                    <Bar dataKey="importance" fill="#4F46E5" radius={[0, 5, 5, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div>
                <p className="text-xs font-semibold text-slate-600 mb-2">Top Students Flagged for Academic Support</p>
                <div className="max-h-52 overflow-y-auto divide-y divide-slate-100 border border-slate-100 rounded-xl">
                  {mlResult.predictions.slice(0, 6).map((p) => (
                    <div key={p.student_id} className="p-2.5 flex items-center justify-between gap-2 text-xs">
                      <div className="min-w-0">
                        <p className="font-semibold text-slate-800 truncate">{p.full_name} ({p.branch_code})</p>
                        <p className="text-[11px] text-slate-500">{p.enrollment_number} · Est. Next SGPA: {p.estimated_next_sgpa}</p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span className="font-semibold text-slate-700">{p.support_risk_pct}%</span>
                        <StatusBadge status={p.risk_tier} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
