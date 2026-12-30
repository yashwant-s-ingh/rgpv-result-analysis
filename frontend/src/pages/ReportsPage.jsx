import React, { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';
import { ErrorBanner, PageHeader } from '../components/UI';

export default function ReportsPage() {
  const { user, isAdmin } = useAuth();
  const { masters, academicYearId, semesterId } = useFilters();
  const [students, setStudents] = useState([]);
  const [studentId, setStudentId] = useState('');
  const [semNum, setSemNum] = useState(1);
  const [branchId, setBranchId] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (isAdmin) {
      api.students({ page_size: 200 }).then((r) => {
        setStudents(r.items || []);
        if (r.items?.length) setStudentId(String(r.items[0].id));
      }).catch(() => {});
    } else if (user?.student_id) {
      setStudentId(String(user.student_id));
    }
    if (masters.branches.length && !branchId) {
      setBranchId(String(masters.branches[0].id));
    }
  }, [isAdmin, user, masters.branches]);

  const triggerDownload = async (label, type, params, format) => {
    setBusy(`${type}-${format}`);
    setError('');
    try {
      await api.downloadReport(type, params, format);
    } catch (err) {
      setError(`Could not generate ${label}: ${err.message}`);
    } finally {
      setBusy('');
    }
  };

  return (
    <div>
      <PageHeader
        title="Downloadable Reports"
        subtitle="Generate publication-ready PDF reports (with embedded charts) and Excel workbooks straight from live database queries."
      />
      <ErrorBanner message={error} />

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {/* 1. Individual Student Result Report */}
        <div className="card p-5 flex flex-col justify-between">
          <div>
            <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mb-3">
              <FileText className="w-5 h-5" />
            </div>
            <h3 className="text-sm font-bold text-[#0F1F4B]">1. Individual Student Report</h3>
            <p className="text-xs text-slate-500 mt-1 mb-4">Complete subject-wise transcript, SGPA progression chart, and backlog status.</p>
            {isAdmin && (
              <select value={studentId} onChange={(e) => setStudentId(e.target.value)} className="input-field py-2 text-xs mb-4">
                {students.map((s) => (
                  <option key={s.id} value={s.id}>{s.enrollment_number} — {s.full_name}</option>
                ))}
              </select>
            )}
          </div>
          <div className="flex gap-2">
            <button
              disabled={!studentId || busy === 'student-pdf'}
              onClick={() => triggerDownload('Student Report', 'student', { student_id: studentId }, 'pdf')}
              className="btn-navy text-xs flex-1"
            >
              <Download className="w-3.5 h-3.5" /> PDF
            </button>
            <button
              disabled={!studentId || busy === 'student-xlsx'}
              onClick={() => triggerDownload('Student Report', 'student', { student_id: studentId }, 'xlsx')}
              className="btn-secondary text-xs flex-1"
            >
              <FileSpreadsheet className="w-3.5 h-3.5" /> Excel
            </button>
          </div>
        </div>

        {isAdmin && (
          <>
            {/* 2. Semester Performance Report */}
            <div className="card p-5 flex flex-col justify-between">
              <div>
                <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-3">
                  <FileText className="w-5 h-5" />
                </div>
                <h3 className="text-sm font-bold text-[#0F1F4B]">2. Semester Performance Report</h3>
                <p className="text-xs text-slate-500 mt-1 mb-4">All students SGPA, CGPA, marks %, backlog count, and pass rate for a semester.</p>
                <select value={semNum} onChange={(e) => setSemNum(Number(e.target.value))} className="input-field py-2 text-xs mb-4">
                  {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => <option key={n} value={n}>Semester {n}</option>)}
                </select>
              </div>
              <div className="flex gap-2">
                <button onClick={() => triggerDownload('Semester Report', 'semester', { semester_num: semNum, academic_year_id: academicYearId }, 'pdf')} className="btn-navy text-xs flex-1">
                  <Download className="w-3.5 h-3.5" /> PDF
                </button>
                <button onClick={() => triggerDownload('Semester Report', 'semester', { semester_num: semNum, academic_year_id: academicYearId }, 'xlsx')} className="btn-secondary text-xs flex-1">
                  <FileSpreadsheet className="w-3.5 h-3.5" /> Excel
                </button>
              </div>
            </div>

            {/* 3. Branch-wise Performance Report */}
            <div className="card p-5 flex flex-col justify-between">
              <div>
                <div className="w-10 h-10 rounded-xl bg-slate-100 text-[#0F1F4B] flex items-center justify-center mb-3">
                  <FileText className="w-5 h-5" />
                </div>
                <h3 className="text-sm font-bold text-[#0F1F4B]">3. Branch-wise Performance Report</h3>
                <p className="text-xs text-slate-500 mt-1 mb-4">Branch KPIs, semester SGPA trend chart, and subject-wise breakdown.</p>
                <select value={branchId} onChange={(e) => setBranchId(e.target.value)} className="input-field py-2 text-xs mb-4">
                  {masters.branches.map((b) => <option key={b.id} value={b.id}>{b.code} — {b.name}</option>)}
                </select>
              </div>
              <div className="flex gap-2">
                <button disabled={!branchId} onClick={() => triggerDownload('Branch Report', 'branch', { branch_id: branchId, academic_year_id: academicYearId, semester_id: semesterId }, 'pdf')} className="btn-navy text-xs flex-1">
                  <Download className="w-3.5 h-3.5" /> PDF
                </button>
                <button disabled={!branchId} onClick={() => triggerDownload('Branch Report', 'branch', { branch_id: branchId, academic_year_id: academicYearId, semester_id: semesterId }, 'xlsx')} className="btn-secondary text-xs flex-1">
                  <FileSpreadsheet className="w-3.5 h-3.5" /> Excel
                </button>
              </div>
            </div>

            {/* 4. Subject-wise Analysis Report */}
            <div className="card p-5 flex flex-col justify-between">
              <div>
                <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mb-3">
                  <FileText className="w-5 h-5" />
                </div>
                <h3 className="text-sm font-bold text-[#0F1F4B]">4. Subject-wise Analysis Report</h3>
                <p className="text-xs text-slate-500 mt-1 mb-4">Pass/fail percentages, min/max/avg marks, and difficulty chart across subjects.</p>
              </div>
              <div className="flex gap-2 mt-4">
                <button onClick={() => triggerDownload('Subject Report', 'subjects', { academic_year_id: academicYearId, semester_id: semesterId }, 'pdf')} className="btn-navy text-xs flex-1">
                  <Download className="w-3.5 h-3.5" /> PDF
                </button>
                <button onClick={() => triggerDownload('Subject Report', 'subjects', { academic_year_id: academicYearId, semester_id: semesterId }, 'xlsx')} className="btn-secondary text-xs flex-1">
                  <FileSpreadsheet className="w-3.5 h-3.5" /> Excel
                </button>
              </div>
            </div>

            {/* 5. Backlog Report */}
            <div className="card p-5 flex flex-col justify-between">
              <div>
                <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center mb-3">
                  <FileText className="w-5 h-5" />
                </div>
                <h3 className="text-sm font-bold text-[#0F1F4B]">5. Backlog Tracking Report</h3>
                <p className="text-xs text-slate-500 mt-1 mb-4">Deduplicated pending and cleared backlogs with attempts and clearance rates.</p>
              </div>
              <div className="flex gap-2 mt-4">
                <button onClick={() => triggerDownload('Backlog Report', 'backlogs', { academic_year_id: academicYearId, semester_id: semesterId }, 'pdf')} className="btn-navy text-xs flex-1">
                  <Download className="w-3.5 h-3.5" /> PDF
                </button>
                <button onClick={() => triggerDownload('Backlog Report', 'backlogs', { academic_year_id: academicYearId, semester_id: semesterId }, 'xlsx')} className="btn-secondary text-xs flex-1">
                  <FileSpreadsheet className="w-3.5 h-3.5" /> Excel
                </button>
              </div>
            </div>

            {/* 6. College-wide Analysis Report */}
            <div className="card p-5 flex flex-col justify-between">
              <div>
                <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-3">
                  <FileText className="w-5 h-5" />
                </div>
                <h3 className="text-sm font-bold text-[#0F1F4B]">6. College-wide Result Analysis</h3>
                <p className="text-xs text-slate-500 mt-1 mb-4">Executive summary with KPIs, branch bar chart, and semester SGPA trend.</p>
              </div>
              <div className="flex gap-2 mt-4">
                <button onClick={() => triggerDownload('College Report', 'college', { academic_year_id: academicYearId, semester_id: semesterId }, 'pdf')} className="btn-navy text-xs flex-1">
                  <Download className="w-3.5 h-3.5" /> PDF
                </button>
                <button onClick={() => triggerDownload('College Report', 'college', { academic_year_id: academicYearId, semester_id: semesterId }, 'xlsx')} className="btn-secondary text-xs flex-1">
                  <FileSpreadsheet className="w-3.5 h-3.5" /> Excel
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
