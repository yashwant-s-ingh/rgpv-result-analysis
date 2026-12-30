import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowUpDown, Eye, Plus, Search, Trash2, X } from 'lucide-react';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';
import { EmptyState, ErrorBanner, LoadingState, PageHeader, StatusBadge } from '../components/UI';

export default function StudentsPage() {
  const { masters, globalSearch } = useFilters();
  const navigate = useNavigate();

  const [students, setStudents] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState(globalSearch || '');
  const [branchFilter, setBranchFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [sortBy, setSortBy] = useState('enrollment_number');
  const [sortAsc, setSortAsc] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    enrollment_number: '',
    full_name: '',
    email: '',
    branch_id: '',
    admission_batch: '2022-26',
    current_semester: 1,
    create_login: false,
    password: '',
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.students({
        search,
        branch_id: branchFilter,
        status_filter: statusFilter,
        page_size: 200,
      });
      setStudents(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [search, branchFilter, statusFilter]);

  useEffect(() => {
    load();
  }, [load]);

  const handleSort = (col) => {
    if (sortBy === col) setSortAsc((v) => !v);
    else {
      setSortBy(col);
      setSortAsc(true);
    }
  };

  const sorted = [...students].sort((a, b) => {
    const va = a[sortBy];
    const vb = b[sortBy];
    if (typeof va === 'number' && typeof vb === 'number') return sortAsc ? va - vb : vb - va;
    return sortAsc ? String(va).localeCompare(String(vb)) : String(vb).localeCompare(String(va));
  });

  const handleCreate = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await api.createStudent({
        ...form,
        branch_id: Number(form.branch_id || masters.branches[0]?.id),
        current_semester: Number(form.current_semester),
      });
      setModalOpen(false);
      setForm({ enrollment_number: '', full_name: '', email: '', branch_id: '', admission_batch: '2022-26', current_semester: 1, create_login: false, password: '' });
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (st) => {
    if (!window.confirm(`Delete student ${st.enrollment_number} (${st.full_name}) and their results?`)) return;
    try {
      await api.deleteStudent(st.id);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div>
      <PageHeader
        title="Student Records"
        subtitle={`${total} registered student profiles`}
        actions={
          <button onClick={() => setModalOpen(true)} className="btn-primary">
            <Plus className="w-4 h-4" />
            Add Student
          </button>
        }
      />
      <ErrorBanner message={error} onRetry={load} />

      <div className="card p-4 mb-5 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by name or enrollment number..."
            className="input-field pl-10"
          />
        </div>
        <select value={branchFilter} onChange={(e) => setBranchFilter(e.target.value)} className="input-field w-auto">
          <option value="">All Branches</option>
          {masters.branches.map((b) => (
            <option key={b.id} value={b.id}>{b.code} — {b.name}</option>
          ))}
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="input-field w-auto">
          <option value="">All Statuses</option>
          <option value="PASS">Pass</option>
          <option value="ATKT">ATKT</option>
          <option value="FAIL">Fail</option>
          <option value="BACKLOG">Has Pending Backlog</option>
        </select>
      </div>

      {loading ? (
        <LoadingState label="Loading students..." />
      ) : sorted.length === 0 ? (
        <EmptyState title="No students match your filters" />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-50/80 text-left text-xs font-semibold uppercase text-slate-500 border-b border-slate-100">
                  {[
                    ['enrollment_number', 'Enrollment No'],
                    ['full_name', 'Student Name'],
                    ['branch_code', 'Branch'],
                    ['current_semester', 'Sem'],
                    ['latest_sgpa', 'SGPA'],
                    ['cgpa', 'CGPA'],
                    ['marks_percentage', 'Marks %'],
                    ['pending_backlogs', 'Backlogs'],
                    ['overall_status', 'Status'],
                  ].map(([key, label]) => (
                    <th key={key} onClick={() => handleSort(key)} className="py-3 px-4 cursor-pointer hover:text-[#0F1F4B] select-none whitespace-nowrap">
                      <span className="inline-flex items-center gap-1">
                        {label} <ArrowUpDown className="w-3 h-3 opacity-60" />
                      </span>
                    </th>
                  ))}
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {sorted.map((st) => (
                  <tr key={st.id} className="hover:bg-indigo-50/25 transition">
                    <td className="py-3 px-4 font-mono text-xs font-semibold text-indigo-700">{st.enrollment_number}</td>
                    <td className="py-3 px-4 font-medium text-slate-800">{st.full_name}</td>
                    <td className="py-3 px-4"><span className="px-2 py-0.5 rounded-lg bg-slate-100 text-xs font-semibold text-slate-700">{st.branch_code}</span></td>
                    <td className="py-3 px-4 text-slate-600">Sem {st.current_semester}</td>
                    <td className="py-3 px-4 font-semibold tabular-nums">{st.latest_sgpa.toFixed(2)}</td>
                    <td className="py-3 px-4 font-semibold text-[#0F1F4B] tabular-nums">{st.cgpa.toFixed(2)}</td>
                    <td className="py-3 px-4 text-slate-600 tabular-nums">{st.marks_percentage.toFixed(1)}%</td>
                    <td className="py-3 px-4">
                      {st.pending_backlogs > 0 ? (
                        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">{st.pending_backlogs}</span>
                      ) : (
                        <span className="text-xs text-slate-400">0</span>
                      )}
                    </td>
                    <td className="py-3 px-4"><StatusBadge status={st.overall_status} /></td>
                    <td className="py-3 px-4 text-right whitespace-nowrap">
                      <button
                        onClick={() => navigate(`/results?student_id=${st.id}`)}
                        className="p-1.5 rounded-lg text-indigo-600 hover:bg-indigo-50 mr-1"
                        title="View Result Analysis"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(st)}
                        className="p-1.5 rounded-lg text-rose-500 hover:bg-rose-50"
                        title="Delete Student"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Add Student Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-[1px] flex items-center justify-center p-4">
          <div className="card w-full max-w-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-[#0F1F4B]">Add New Student</h2>
              <button onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-slate-600"><X className="w-5 h-5" /></button>
            </div>
            <form onSubmit={handleCreate} className="space-y-3.5">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label-text">Enrollment Number</label>
                  <input required className="input-field" value={form.enrollment_number} onChange={(e) => setForm({ ...form, enrollment_number: e.target.value })} placeholder="0103CS221100" />
                </div>
                <div>
                  <label className="label-text">Full Name</label>
                  <input required className="input-field" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Student Name" />
                </div>
              </div>
              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="label-text">Branch</label>
                  <select required className="input-field" value={form.branch_id} onChange={(e) => setForm({ ...form, branch_id: e.target.value })}>
                    <option value="">Select</option>
                    {masters.branches.map((b) => <option key={b.id} value={b.id}>{b.code}</option>)}
                  </select>
                </div>
                <div>
                  <label className="label-text">Batch</label>
                  <input className="input-field" value={form.admission_batch} onChange={(e) => setForm({ ...form, admission_batch: e.target.value })} />
                </div>
                <div>
                  <label className="label-text">Semester</label>
                  <input type="number" min={1} max={8} className="input-field" value={form.current_semester} onChange={(e) => setForm({ ...form, current_semester: e.target.value })} />
                </div>
              </div>
              <div>
                <label className="label-text">Email (Optional)</label>
                <input type="email" className="input-field" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="student@college.edu" />
              </div>
              <label className="flex items-center gap-2 text-xs text-slate-600 pt-1">
                <input type="checkbox" checked={form.create_login} onChange={(e) => setForm({ ...form, create_login: e.target.checked })} />
                Create student login account automatically
              </label>
              {form.create_login && (
                <div>
                  <label className="label-text">Initial Password</label>
                  <input type="password" className="input-field" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Defaults to Student@123" />
                </div>
              )}
              <div className="flex justify-end gap-2 pt-3">
                <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button>
                <button type="submit" className="btn-primary">Save Student</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
