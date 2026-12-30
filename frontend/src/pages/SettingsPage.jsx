import React, { useCallback, useEffect, useState } from 'react';
import {
  Building2,
  CheckCircle2,
  Lock,
  Plus,
  Shield,
  Sliders,
  Trash2,
  User,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';
import { ErrorBanner, PageHeader, StatusBadge } from '../components/UI';

export default function SettingsPage() {
  const { user, isAdmin, refreshUser } = useAuth();
  const { masters, loadMasters } = useFilters();

  const [tab, setTab] = useState('profile');
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');

  const [profileForm, setProfileForm] = useState({ full_name: user?.full_name || '', email: user?.email || '' });
  const [pwdForm, setPwdForm] = useState({ current_password: '', new_password: '' });
  const [collegeForm, setCollegeForm] = useState({ code: '', name: '', city: '' });
  const [branchForm, setBranchForm] = useState({ code: '', name: '', degree: 'B.Tech' });
  const [ayForm, setAyForm] = useState({ label: '2025-26', start_year: 2025, end_year: 2026, is_active: true });

  const [usersList, setUsersList] = useState([]);
  const [newUserForm, setNewUserForm] = useState({ full_name: '', username: '', email: '', password: '', role: 'admin', enrollment_number: '' });

  const loadUsers = useCallback(async () => {
    if (!isAdmin) return;
    try {
      const list = await api.users();
      setUsersList(list || []);
    } catch {
      // ignore
    }
  }, [isAdmin]);

  useEffect(() => {
    if (tab === 'users' && isAdmin) loadUsers();
  }, [tab, isAdmin, loadUsers]);

  const flash = (text) => {
    setError('');
    setMsg(text);
    setTimeout(() => setMsg(''), 4000);
  };

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setMsg(''); setError('');
    try {
      await api.updateProfile(profileForm);
      await refreshUser();
      flash('Profile updated successfully.');
    } catch (err) {
      setError(err.message);
    }
  };

  const handlePassword = async (e) => {
    e.preventDefault();
    setMsg(''); setError('');
    try {
      await api.changePassword(pwdForm);
      setPwdForm({ current_password: '', new_password: '' });
      flash('Password updated successfully.');
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddCollege = async (e) => {
    e.preventDefault();
    setMsg(''); setError('');
    try {
      await api.createCollege(collegeForm);
      setCollegeForm({ code: '', name: '', city: '' });
      loadMasters();
      flash('College added.');
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddBranch = async (e) => {
    e.preventDefault();
    setMsg(''); setError('');
    try {
      await api.createBranch(branchForm);
      setBranchForm({ code: '', name: '', degree: 'B.Tech' });
      loadMasters();
      flash('Branch added.');
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddAY = async (e) => {
    e.preventDefault();
    setMsg(''); setError('');
    try {
      await api.createAcademicYear({ ...ayForm, start_year: Number(ayForm.start_year), end_year: Number(ayForm.end_year) });
      loadMasters();
      flash('Academic year added.');
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setMsg(''); setError('');
    try {
      await api.createUser(newUserForm);
      setNewUserForm({ full_name: '', username: '', email: '', password: '', role: 'admin', enrollment_number: '' });
      loadUsers();
      flash('User account created.');
    } catch (err) {
      setError(err.message);
    }
  };

  const handleToggleUser = async (u) => {
    setError('');
    try {
      await api.updateUser(u.id, { is_active: !u.is_active });
      loadUsers();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteUser = async (u) => {
    if (!window.confirm(`Delete user '${u.username}' permanently?`)) return;
    setError('');
    try {
      await api.deleteUser(u.id);
      loadUsers();
      flash(`User '${u.username}' deleted.`);
    } catch (err) {
      setError(err.message);
    }
  };

  const tabs = [
    { key: 'profile', label: 'Account & Security', icon: User },
    ...(isAdmin
      ? [
          { key: 'institution', label: 'Institution & Structure', icon: Building2 },
          { key: 'users', label: 'User Management', icon: Users },
          { key: 'schemes', label: 'Grading Schemes', icon: Sliders },
        ]
      : [{ key: 'schemes', label: 'Grading Schemes', icon: Sliders }]),
  ];

  return (
    <div>
      <PageHeader
        title="Settings"
        subtitle="Manage your profile, security, institutional structure, registered accounts, and grading rules."
      />
      <ErrorBanner message={error} />
      {msg && (
        <div className="mb-5 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" /> {msg}
        </div>
      )}

      {/* Clean Tab Bar */}
      <div className="flex flex-wrap gap-1.5 p-1.5 bg-white rounded-2xl border border-slate-200/80 shadow-sm mb-6 w-fit">
        {tabs.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition ${
              tab === key ? 'bg-[#0B1120] text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            <Icon className="w-3.5 h-3.5" /> {label}
          </button>
        ))}
      </div>

      {/* PROFILE TAB */}
      {tab === 'profile' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="card p-6">
            <div className="flex items-center gap-2 mb-4">
              <User className="w-4 h-4 text-indigo-600" />
              <h3 className="text-sm font-bold text-[#0F1F4B]">Profile Information</h3>
            </div>
            <form onSubmit={handleProfileSave} className="space-y-3.5">
              <div>
                <label className="label-text">Full Name</label>
                <input required className="input-field" value={profileForm.full_name} onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })} />
              </div>
              <div>
                <label className="label-text">Email Address</label>
                <input type="email" required className="input-field" value={profileForm.email} onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })} />
              </div>
              <div className="text-xs text-slate-500 pt-1">
                Username: <strong className="font-mono text-slate-700">{user?.username}</strong> · Role: <strong className="uppercase text-indigo-700">{user?.role}</strong>
              </div>
              <button type="submit" className="btn-primary text-xs">Save Profile</button>
            </form>
          </div>

          <div className="card p-6">
            <div className="flex items-center gap-2 mb-4">
              <Lock className="w-4 h-4 text-indigo-600" />
              <h3 className="text-sm font-bold text-[#0F1F4B]">Change Password</h3>
            </div>
            <form onSubmit={handlePassword} className="space-y-3.5">
              <div>
                <label className="label-text">Current Password</label>
                <input type="password" required className="input-field" value={pwdForm.current_password} onChange={(e) => setPwdForm({ ...pwdForm, current_password: e.target.value })} />
              </div>
              <div>
                <label className="label-text">New Password (min 6 characters)</label>
                <input type="password" required minLength={6} className="input-field" value={pwdForm.new_password} onChange={(e) => setPwdForm({ ...pwdForm, new_password: e.target.value })} />
              </div>
              <button type="submit" className="btn-navy text-xs">Update Password</button>
            </form>
          </div>
        </div>
      )}

      {/* INSTITUTION TAB */}
      {tab === 'institution' && isAdmin && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {/* Colleges */}
          <div className="card p-5 space-y-4">
            <h3 className="text-sm font-bold text-[#0F1F4B]">Colleges ({masters.colleges.length})</h3>
            <form onSubmit={handleAddCollege} className="space-y-2">
              <input required placeholder="Code (e.g. 0103)" className="input-field py-2 text-xs" value={collegeForm.code} onChange={(e) => setCollegeForm({ ...collegeForm, code: e.target.value })} />
              <input required placeholder="College Name" className="input-field py-2 text-xs" value={collegeForm.name} onChange={(e) => setCollegeForm({ ...collegeForm, name: e.target.value })} />
              <input placeholder="City" className="input-field py-2 text-xs" value={collegeForm.city} onChange={(e) => setCollegeForm({ ...collegeForm, city: e.target.value })} />
              <button type="submit" className="btn-primary w-full text-xs py-2"><Plus className="w-3.5 h-3.5" /> Add College</button>
            </form>
            <div className="divide-y divide-slate-100 text-xs pt-2">
              {masters.colleges.map((c) => (
                <div key={c.id} className="py-2 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-semibold text-slate-800 truncate">{c.code} — {c.name}</p>
                    {c.city && <p className="text-[11px] text-slate-400">{c.city}</p>}
                  </div>
                  <button onClick={() => api.deleteCollege(c.id).then(loadMasters).catch((e) => setError(e.message))} className="text-slate-400 hover:text-rose-600 p-1">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Branches */}
          <div className="card p-5 space-y-4">
            <h3 className="text-sm font-bold text-[#0F1F4B]">Branches ({masters.branches.length})</h3>
            <form onSubmit={handleAddBranch} className="space-y-2">
              <input required placeholder="Code (e.g. AI)" className="input-field py-2 text-xs" value={branchForm.code} onChange={(e) => setBranchForm({ ...branchForm, code: e.target.value })} />
              <input required placeholder="Branch Name" className="input-field py-2 text-xs" value={branchForm.name} onChange={(e) => setBranchForm({ ...branchForm, name: e.target.value })} />
              <button type="submit" className="btn-primary w-full text-xs py-2"><Plus className="w-3.5 h-3.5" /> Add Branch</button>
            </form>
            <div className="divide-y divide-slate-100 text-xs pt-2">
              {masters.branches.map((b) => (
                <div key={b.id} className="py-2 flex items-center justify-between gap-2">
                  <span className="font-medium text-slate-800 truncate"><strong>{b.code}</strong> — {b.name}</span>
                  <button onClick={() => api.deleteBranch(b.id).then(loadMasters).catch((e) => setError(e.message))} className="text-slate-400 hover:text-rose-600 p-1">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Academic Years */}
          <div className="card p-5 space-y-4">
            <h3 className="text-sm font-bold text-[#0F1F4B]">Academic Years ({masters.academic_years.length})</h3>
            <form onSubmit={handleAddAY} className="space-y-2">
              <input required placeholder="2025-26" className="input-field py-2 text-xs" value={ayForm.label} onChange={(e) => setAyForm({ ...ayForm, label: e.target.value })} />
              <div className="grid grid-cols-2 gap-2">
                <input required type="number" className="input-field py-2 text-xs" value={ayForm.start_year} onChange={(e) => setAyForm({ ...ayForm, start_year: e.target.value })} />
                <input required type="number" className="input-field py-2 text-xs" value={ayForm.end_year} onChange={(e) => setAyForm({ ...ayForm, end_year: e.target.value })} />
              </div>
              <button type="submit" className="btn-primary w-full text-xs py-2"><Plus className="w-3.5 h-3.5" /> Add Academic Year</button>
            </form>
            <div className="divide-y divide-slate-100 text-xs pt-2">
              {masters.academic_years.map((ay) => (
                <div key={ay.id} className="py-2 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-800">{ay.label}</span>
                    {ay.is_active ? (
                      <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-[10px] font-semibold">ACTIVE</span>
                    ) : (
                      <button onClick={() => api.activateAcademicYear(ay.id).then(loadMasters)} className="text-[10px] text-indigo-600 hover:underline font-semibold">Set active</button>
                    )}
                  </div>
                  <button onClick={() => api.deleteAcademicYear(ay.id).then(loadMasters).catch((e) => setError(e.message))} className="text-slate-400 hover:text-rose-600 p-1">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* USER MANAGEMENT TAB */}
      {tab === 'users' && isAdmin && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          <div className="card p-5">
            <div className="flex items-center gap-2 mb-4">
              <Shield className="w-4 h-4 text-indigo-600" />
              <h3 className="text-sm font-bold text-[#0F1F4B]">Create Account</h3>
            </div>
            <form onSubmit={handleCreateUser} className="space-y-3">
              <input required placeholder="Full Name" className="input-field py-2 text-xs" value={newUserForm.full_name} onChange={(e) => setNewUserForm({ ...newUserForm, full_name: e.target.value })} />
              <input required minLength={3} placeholder="Username" className="input-field py-2 text-xs" value={newUserForm.username} onChange={(e) => setNewUserForm({ ...newUserForm, username: e.target.value })} />
              <input required type="email" placeholder="Email" className="input-field py-2 text-xs" value={newUserForm.email} onChange={(e) => setNewUserForm({ ...newUserForm, email: e.target.value })} />
              <input required type="password" minLength={8} placeholder="Password (min 8 chars)" className="input-field py-2 text-xs" value={newUserForm.password} onChange={(e) => setNewUserForm({ ...newUserForm, password: e.target.value })} />
              <select className="input-field py-2 text-xs" value={newUserForm.role} onChange={(e) => setNewUserForm({ ...newUserForm, role: e.target.value })}>
                <option value="admin">Administrator</option>
                <option value="student">Student</option>
              </select>
              {newUserForm.role === 'student' && (
                <input placeholder="Link Enrollment No (optional)" className="input-field py-2 text-xs" value={newUserForm.enrollment_number} onChange={(e) => setNewUserForm({ ...newUserForm, enrollment_number: e.target.value })} />
              )}
              <button type="submit" className="btn-navy w-full text-xs py-2.5"><Plus className="w-3.5 h-3.5" /> Create User</button>
            </form>
          </div>

          <div className="card overflow-hidden lg:col-span-2">
            <div className="px-5 py-4 border-b border-slate-100">
              <h3 className="text-sm font-bold text-[#0F1F4B]">Registered User Accounts ({usersList.length})</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="bg-slate-50 text-left uppercase text-slate-500 border-b border-slate-100">
                    <th className="py-2.5 px-4">Name</th>
                    <th className="py-2.5 px-4">Username / Email</th>
                    <th className="py-2.5 px-4">Role</th>
                    <th className="py-2.5 px-4">Status</th>
                    <th className="py-2.5 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {usersList.map((u) => (
                    <tr key={u.id}>
                      <td className="py-2.5 px-4 font-semibold text-slate-800">{u.full_name}</td>
                      <td className="py-2.5 px-4">
                        <p className="font-mono text-indigo-700">{u.username}</p>
                        <p className="text-[11px] text-slate-400">{u.email}</p>
                      </td>
                      <td className="py-2.5 px-4 uppercase font-semibold text-[11px]">{u.role}</td>
                      <td className="py-2.5 px-4">
                        <StatusBadge status={u.is_active ? 'COMPLETED' : 'FAILED'} />
                      </td>
                      <td className="py-2.5 px-4 text-right whitespace-nowrap">
                        {u.id !== user?.id && (
                          <>
                            <button onClick={() => handleToggleUser(u)} className="text-indigo-600 hover:underline font-semibold mr-3">
                              {u.is_active ? 'Disable' : 'Enable'}
                            </button>
                            <button onClick={() => handleDeleteUser(u)} className="text-rose-500 hover:text-rose-700">
                              <Trash2 className="w-3.5 h-3.5 inline" />
                            </button>
                          </>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* GRADING SCHEMES TAB */}
      {tab === 'schemes' && (
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-2">
            <Sliders className="w-4 h-4 text-indigo-600" />
            <h3 className="text-sm font-bold text-[#0F1F4B]">Configurable RGPV Grading Schemes</h3>
          </div>
          <p className="text-xs text-slate-500 mb-5">
            All SGPA, CGPA, and grade calculations read directly from these database rules. Modify thresholds via API (<code className="font-mono text-indigo-700">PUT /api/masters/grading-schemes/{'{id}'}</code>) to match your institution's official ordinances.
          </p>
          <div className="space-y-4">
            {masters.grading_schemes.map((gs) => (
              <div key={gs.id} className="rounded-2xl border border-slate-200 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <div>
                    <span className="font-mono text-xs font-bold text-indigo-700 mr-2">{gs.code}</span>
                    <span className="text-sm font-bold text-[#0F1F4B]">{gs.name}</span>
                    {gs.is_default && <span className="ml-2 px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-[10px] font-semibold">DEFAULT</span>}
                  </div>
                  <span className="text-[11px] text-slate-500">
                    Min Total: {gs.pass_min_total_pct}% · Min External: {gs.pass_min_external_pct}% · CGPA: {gs.cgpa_method}
                  </span>
                </div>
                {gs.description && <p className="text-xs text-slate-500 mb-3">{gs.description}</p>}
                <div className="flex flex-wrap gap-2">
                  {(gs.grade_scale_json || []).map((item) => (
                    <div key={item.grade} className="px-2.5 py-1.5 rounded-lg bg-slate-50 border border-slate-100 text-[11px]">
                      <strong className="text-[#0F1F4B]">{item.grade}</strong>: {item.min_pct}–{item.max_pct}% ({item.points} pts)
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
