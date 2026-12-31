import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Building2,
  Eye,
  EyeOff,
  Lock,
  Mail,
  ShieldCheck,
  User,
} from 'lucide-react';
import rgpvLogo from '../assets/rgpv-logo.jpg';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

export default function LoginPage() {
  const { login, register, setupAdmin } = useAuth();
  const navigate = useNavigate();

  const [checkingSetup, setCheckingSetup] = useState(true);
  const [needsAdminSetup, setNeedsAdminSetup] = useState(false);
  const [ephemeralStorageWarning, setEphemeralStorageWarning] = useState(false);
  const [mode, setMode] = useState('login');
  const [showPwd, setShowPwd] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');

  const [setupForm, setSetupForm] = useState({
    college_code: '',
    college_name: '',
    college_city: '',
    academic_year_label: '2025-26',
    full_name: '',
    username: '',
    email: '',
    password: '',
    confirm_password: '',
  });

  const [regForm, setRegForm] = useState({
    full_name: '',
    username: '',
    email: '',
    password: '',
    confirm_password: '',
    enrollment_number: '',
    branch_code: 'CS',
    admission_batch: '2024-28',
  });

  useEffect(() => {
    api.setupStatus()
      .then((res) => {
        setNeedsAdminSetup(Boolean(res.needs_admin_setup));
        setEphemeralStorageWarning(Boolean(res.ephemeral_storage_warning));
        if (res.needs_admin_setup) setMode('setup');
      })
      .catch(() => {
        setNeedsAdminSetup(false);
      })
      .finally(() => setCheckingSetup(false));
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (mode === 'setup') {
        if (setupForm.password !== setupForm.confirm_password) {
          throw new Error('Passwords do not match.');
        }
        const { confirm_password, ...payload } = setupForm;
        await setupAdmin(payload);
        navigate('/');
      } else if (mode === 'login') {
        await login(identifier, password);
        navigate('/');
      } else {
        if (regForm.password !== regForm.confirm_password) {
          throw new Error('Passwords do not match.');
        }
        const { confirm_password, ...payload } = regForm;
        await register(payload);
        navigate('/');
      }
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex bg-[#F4F6FB]">
      {/* Left Brand Panel */}
      <div className="hidden lg:flex lg:w-[46%] bg-[#0B1120] text-white p-12 flex-col justify-between relative overflow-hidden">
        <div className="absolute -right-32 -top-32 w-[460px] h-[460px] rounded-full bg-indigo-600/20 blur-3xl" />
        <div className="absolute -left-24 bottom-0 w-80 h-80 rounded-full bg-blue-600/15 blur-3xl" />

        <div className="relative z-10 flex items-center gap-3.5">
          <div className="w-14 h-14 rounded-2xl bg-white p-1.5 flex items-center justify-center shadow-xl shadow-black/30 ring-2 ring-white/20 shrink-0">
            <img src={rgpvLogo} alt="RGPV Logo" className="w-full h-full object-contain" />
          </div>
          <div className="leading-tight">
            <p className="text-lg font-bold tracking-tight">RGPV Analytics</p>
            <p className="text-xs text-slate-400">Result Intelligence Platform</p>
          </div>
        </div>

        <div className="relative z-10 max-w-md">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-semibold bg-white/[0.07] text-indigo-200 ring-1 ring-white/10 mb-5">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
            Secure Role-Based Platform
          </span>
          <h1 className="text-4xl font-extrabold leading-[1.15] tracking-tight">
            Academic intelligence built for real RGPV result data.
          </h1>
          <p className="mt-4 text-sm text-slate-300/90 leading-relaxed">
            Import university CSV &amp; Excel sheets with flexible column mapping, compute configurable
            SGPA/CGPA accurately, deduplicate supplementary backlogs, and generate executive PDF &amp; Excel reports.
          </p>

          <div className="mt-9 space-y-3 text-xs text-slate-300">
            {[
              'Real bcrypt + JWT authentication with Admin & Student isolation',
              'Zero hardcoded grading assumptions — configure schemes per batch',
              'PostgreSQL-ready normalized schema with safe re-upload upserts',
            ].map((line) => (
              <div key={line} className="flex items-start gap-2.5">
                <div className="w-1.5 h-1.5 rounded-full bg-indigo-400 mt-1.5 shrink-0" />
                <span>{line}</span>
              </div>
            ))}
          </div>
        </div>

        <p className="relative z-10 text-xs text-slate-500">
          Rajiv Gandhi Proudyogiki Vishwavidyalaya Affiliated Colleges
        </p>
      </div>

      {/* Right Auth / Setup Card */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-[460px] bg-white rounded-3xl shadow-soft border border-slate-200/70 p-8 sm:p-9">
          <div className="lg:hidden flex items-center gap-3 mb-6">
            <div className="w-12 h-12 rounded-xl bg-white p-1 flex items-center justify-center shadow-sm border border-slate-200/80 shrink-0">
              <img src={rgpvLogo} alt="RGPV Logo" className="w-full h-full object-contain" />
            </div>
            <div>
              <p className="text-base font-bold text-[#0F1F4B]">RGPV Analytics</p>
              <p className="text-xs text-slate-500">Result Intelligence Platform</p>
            </div>
          </div>

          {checkingSetup ? (
            <div className="py-14 text-center text-sm text-slate-500">Checking system status...</div>
          ) : (
            <>
              {/* Always-visible Mode Switcher */}
              <div className={`mt-1 mb-5 grid gap-1 p-1 rounded-xl bg-slate-100 text-xs font-semibold ${needsAdminSetup ? 'grid-cols-3' : 'grid-cols-2'}`}>
                <button
                  type="button"
                  onClick={() => { setMode('login'); setError(''); }}
                  className={`py-2 rounded-lg transition ${mode === 'login' ? 'bg-white text-[#0F1F4B] shadow-sm' : 'text-slate-500 hover:text-slate-700'}`}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => { setMode('register'); setError(''); }}
                  className={`py-2 rounded-lg transition ${mode === 'register' ? 'bg-white text-[#0F1F4B] shadow-sm' : 'text-slate-500 hover:text-slate-700'}`}
                >
                  Student Sign Up
                </button>
                {needsAdminSetup && (
                  <button
                    type="button"
                    onClick={() => { setMode('setup'); setError(''); }}
                    className={`py-2 rounded-lg transition ${mode === 'setup' ? 'bg-white text-indigo-700 shadow-sm' : 'text-indigo-600/80 hover:text-indigo-700'}`}
                  >
                    Admin Setup
                  </button>
                )}
              </div>

              {mode === 'setup' ? (
                <>
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 text-[11px] font-semibold mb-3">
                    <Building2 className="w-3.5 h-3.5" /> First-Time Deployment Setup
                  </span>
                  <h2 className="text-2xl font-bold text-[#0F1F4B] tracking-tight">
                    Create Administrator Account
                  </h2>
                  <p className="text-sm text-slate-500 mt-1">
                    Register your college and primary administrator once. This unlocks <strong>Student Sign Up</strong> and permanently locks this setup tab.
                  </p>
                </>
              ) : (
                <>
                  <h2 className="text-2xl font-bold text-[#0F1F4B] tracking-tight">
                    {mode === 'login' ? 'Welcome back' : 'Register new student'}
                  </h2>
                  <p className="text-sm text-slate-500 mt-1">
                    {mode === 'login'
                      ? 'Sign in with your Admin or Student email/username and password.'
                      : 'Create your student account linked to your RGPV enrollment number.'}
                  </p>
                  {needsAdminSetup && mode === 'register' && (
                    <div className="mt-3 rounded-xl bg-amber-50 border border-amber-200 px-3.5 py-2.5 text-xs text-amber-800">
                      First time deploying? Complete the{' '}
                      <button
                        type="button"
                        onClick={() => { setMode('setup'); setError(''); }}
                        className="font-bold underline hover:text-amber-950"
                      >
                        Admin Setup
                      </button>{' '}
                      tab once to register your college before students can sign up.
                    </div>
                  )}
                </>
              )}

              {ephemeralStorageWarning && (
                <div className="mb-4 rounded-xl bg-amber-50 border border-amber-200 px-3.5 py-2.5 text-xs text-amber-900">
                  <strong>Temporary database active:</strong> No persistent PostgreSQL{' '}
                  <code className="font-mono">DATABASE_URL</code> is configured on Vercel. Accounts are stored in
                  ephemeral <code className="font-mono">/tmp</code> SQLite and may disappear across cold starts or
                  server regions, causing login to report invalid credentials. Connect a PostgreSQL database (e.g. Neon
                  or Supabase) and set <code className="font-mono">DATABASE_URL</code> in Vercel Project Settings.
                </div>
              )}

              {error && (
                <div className="mt-4 rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs font-medium text-rose-700">
                  {error}
                </div>
              )}

              <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
                {mode === 'setup' && (
                  <>
                    <div className="grid grid-cols-3 gap-3">
                      <div>
                        <label className="label-text">College Code</label>
                        <input
                          required
                          className="input-field"
                          value={setupForm.college_code}
                          onChange={(e) => setSetupForm({ ...setupForm, college_code: e.target.value })}
                          placeholder="e.g. 0103"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="label-text">Institution Name</label>
                        <input
                          required
                          className="input-field"
                          value={setupForm.college_name}
                          onChange={(e) => setSetupForm({ ...setupForm, college_name: e.target.value })}
                          placeholder="Your College Name"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="label-text">City</label>
                        <input
                          className="input-field"
                          value={setupForm.college_city}
                          onChange={(e) => setSetupForm({ ...setupForm, college_city: e.target.value })}
                          placeholder="e.g. Bhopal"
                        />
                      </div>
                      <div>
                        <label className="label-text">Academic Year</label>
                        <input
                          required
                          className="input-field"
                          value={setupForm.academic_year_label}
                          onChange={(e) => setSetupForm({ ...setupForm, academic_year_label: e.target.value })}
                          placeholder="2025-26"
                        />
                      </div>
                    </div>
                    <div className="h-px bg-slate-100 my-1" />
                    <div>
                      <label className="label-text">Admin Full Name</label>
                      <input
                        required
                        className="input-field"
                        value={setupForm.full_name}
                        onChange={(e) => setSetupForm({ ...setupForm, full_name: e.target.value })}
                        placeholder="Full name"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="label-text">Username</label>
                        <input
                          required
                          minLength={3}
                          className="input-field"
                          value={setupForm.username}
                          onChange={(e) => setSetupForm({ ...setupForm, username: e.target.value })}
                          placeholder="admin.name"
                        />
                      </div>
                      <div>
                        <label className="label-text">Email</label>
                        <input
                          type="email"
                          required
                          className="input-field"
                          value={setupForm.email}
                          onChange={(e) => setSetupForm({ ...setupForm, email: e.target.value })}
                          placeholder="you@college.edu"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="label-text">Password</label>
                        <input
                          type="password"
                          required
                          minLength={8}
                          className="input-field"
                          value={setupForm.password}
                          onChange={(e) => setSetupForm({ ...setupForm, password: e.target.value })}
                          placeholder="Min 8 characters"
                        />
                      </div>
                      <div>
                        <label className="label-text">Confirm Password</label>
                        <input
                          type="password"
                          required
                          minLength={8}
                          className="input-field"
                          value={setupForm.confirm_password}
                          onChange={(e) => setSetupForm({ ...setupForm, confirm_password: e.target.value })}
                          placeholder="Repeat password"
                        />
                      </div>
                    </div>
                  </>
                )}

                {mode === 'login' && (
                  <>
                    <div>
                      <label className="label-text">Email or Username</label>
                      <div className="relative">
                        <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                        <input
                          type="text"
                          required
                          autoComplete="username"
                          value={identifier}
                          onChange={(e) => setIdentifier(e.target.value)}
                          placeholder="you@college.edu"
                          className="input-field pl-10"
                        />
                      </div>
                    </div>
                    <div>
                      <label className="label-text">Password</label>
                      <div className="relative">
                        <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                        <input
                          type={showPwd ? 'text' : 'password'}
                          required
                          autoComplete="current-password"
                          value={password}
                          onChange={(e) => setPassword(e.target.value)}
                          placeholder="Enter your password"
                          className="input-field pl-10 pr-10"
                        />
                        <button
                          type="button"
                          onClick={() => setShowPwd((v) => !v)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                          aria-label="Toggle password visibility"
                        >
                          {showPwd ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                        </button>
                      </div>
                    </div>
                  </>
                )}

                {mode === 'register' && (
                  <>
                    <div>
                      <label className="label-text">Full Name</label>
                      <div className="relative">
                        <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                        <input
                          type="text"
                          required
                          value={regForm.full_name}
                          onChange={(e) => setRegForm({ ...regForm, full_name: e.target.value })}
                          placeholder="Your full name"
                          className="input-field pl-10"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="label-text">Username</label>
                        <input
                          type="text"
                          required
                          minLength={3}
                          value={regForm.username}
                          onChange={(e) => setRegForm({ ...regForm, username: e.target.value })}
                          placeholder="username"
                          className="input-field"
                        />
                      </div>
                      <div>
                        <label className="label-text">Enrollment Number</label>
                        <input
                          type="text"
                          required
                          minLength={4}
                          value={regForm.enrollment_number}
                          onChange={(e) => setRegForm({ ...regForm, enrollment_number: e.target.value })}
                          placeholder="e.g. 0103CS221001"
                          className="input-field"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="label-text">Branch Code</label>
                        <select
                          value={regForm.branch_code}
                          onChange={(e) => setRegForm({ ...regForm, branch_code: e.target.value })}
                          className="input-field"
                        >
                          <option value="CS">CS</option>
                          <option value="IT">IT</option>
                          <option value="EC">EC</option>
                          <option value="ME">ME</option>
                          <option value="CE">CE</option>
                        </select>
                      </div>
                      <div>
                        <label className="label-text">Admission Batch</label>
                        <input
                          type="text"
                          required
                          value={regForm.admission_batch}
                          onChange={(e) => setRegForm({ ...regForm, admission_batch: e.target.value })}
                          placeholder="2024-28"
                          className="input-field"
                        />
                      </div>
                    </div>
                    <div>
                      <label className="label-text">Email</label>
                      <input
                        type="email"
                        required
                        value={regForm.email}
                        onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                        placeholder="student@college.edu"
                        className="input-field"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="label-text">Password</label>
                        <input
                          type="password"
                          required
                          minLength={6}
                          value={regForm.password}
                          onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                          placeholder="Min 6 chars"
                          className="input-field"
                        />
                      </div>
                      <div>
                        <label className="label-text">Confirm</label>
                        <input
                          type="password"
                          required
                          minLength={6}
                          value={regForm.confirm_password}
                          onChange={(e) => setRegForm({ ...regForm, confirm_password: e.target.value })}
                          placeholder="Repeat"
                          className="input-field"
                        />
                      </div>
                    </div>
                  </>
                )}

                <button type="submit" disabled={loading} className="btn-navy w-full py-3 mt-2 rounded-xl">
                  {loading
                    ? 'Please wait...'
                    : mode === 'setup'
                    ? 'Complete Setup & Sign In'
                    : mode === 'login'
                    ? 'Sign In'
                    : 'Create Student Account'}
                </button>
              </form>

              {!needsAdminSetup && mode === 'login' && (
                <p className="mt-5 text-center text-xs text-slate-500">
                  New student?{' '}
                  <button type="button" onClick={() => { setMode('register'); setError(''); }} className="font-semibold text-indigo-600 hover:underline">
                    Create your account
                  </button>
                </p>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
