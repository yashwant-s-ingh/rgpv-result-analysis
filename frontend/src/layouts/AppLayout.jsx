import React, { useEffect, useRef, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  BarChart3,
  Bell,
  BookOpen,
  Calendar,
  CheckCheck,
  ChevronDown,
  FileBarChart2,
  GitCompare,
  GraduationCap,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  Settings,
  Trophy,
  UploadCloud,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useFilters } from '../context/FilterContext';
import { api } from '../services/api';

const ADMIN_GROUPS = [
  {
    label: 'Overview',
    items: [
      { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    ],
  },
  {
    label: 'Records & Data',
    items: [
      { to: '/students', label: 'Students', icon: Users },
      { to: '/upload', label: 'Upload Results', icon: UploadCloud },
      { to: '/results', label: 'Result Analysis', icon: BarChart3 },
    ],
  },
  {
    label: 'Intelligence',
    items: [
      { to: '/subjects', label: 'Subject Analysis', icon: BookOpen },
      { to: '/semesters', label: 'Semester Comparison', icon: GitCompare },
      { to: '/backlogs', label: 'Backlog Analysis', icon: AlertTriangle, badgeKey: 'backlogs' },
      { to: '/toppers', label: 'Topper Analysis', icon: Trophy },
    ],
  },
  {
    label: 'Administration',
    items: [
      { to: '/reports', label: 'Reports', icon: FileBarChart2 },
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

const STUDENT_GROUPS = [
  {
    label: 'Overview',
    items: [{ to: '/', label: 'Dashboard', icon: LayoutDashboard }],
  },
  {
    label: 'My Academics',
    items: [
      { to: '/results', label: 'Result Analysis', icon: BarChart3 },
      { to: '/subjects', label: 'Subject Analysis', icon: BookOpen },
      { to: '/semesters', label: 'Semester Comparison', icon: GitCompare },
      { to: '/backlogs', label: 'Backlog Analysis', icon: AlertTriangle, badgeKey: 'backlogs' },
    ],
  },
  {
    label: 'Account',
    items: [
      { to: '/reports', label: 'Reports', icon: FileBarChart2 },
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

const ROUTE_TITLES = {
  '/': 'Dashboard',
  '/students': 'Students',
  '/upload': 'Upload Results',
  '/results': 'Result Analysis',
  '/subjects': 'Subject Analysis',
  '/semesters': 'Semester Comparison',
  '/backlogs': 'Backlog Analysis',
  '/toppers': 'Topper Analysis',
  '/reports': 'Reports',
  '/settings': 'Settings',
};

export default function AppLayout() {
  const { user, isAdmin, logout } = useAuth();
  const { masters, academicYearId, setAcademicYearId, semesterId, setSemesterId, globalSearch, setGlobalSearch } = useFilters();
  const navigate = useNavigate();
  const location = useLocation();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [pendingBacklogsCount, setPendingBacklogsCount] = useState(0);

  const notifRef = useRef(null);
  const profileRef = useRef(null);

  const navGroups = isAdmin ? ADMIN_GROUPS : STUDENT_GROUPS;
  const pageTitle = ROUTE_TITLES[location.pathname] || 'Dashboard';

  useEffect(() => {
    api.notifications().then(setNotifications).catch(() => {});
    api.backlogAnalytics().then((res) => {
      setPendingBacklogsCount(res?.summary?.pending_backlogs || 0);
    }).catch(() => {});
  }, [user, location.pathname]);

  useEffect(() => {
    const onDocClick = (e) => {
      if (notifRef.current && !notifRef.current.contains(e.target)) setNotifOpen(false);
      if (profileRef.current && !profileRef.current.contains(e.target)) setProfileOpen(false);
    };
    document.addEventListener('mousedown', onDocClick);
    return () => document.removeEventListener('mousedown', onDocClick);
  }, []);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const initials = (user?.full_name || 'U')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    if (isAdmin) navigate('/students');
    else navigate('/results');
  };

  const handleMarkRead = async (id) => {
    try {
      await api.markRead(id);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch {
      // ignore
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await api.markAllRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch {
      // ignore
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const renderSidebar = (isMobile = false) => {
    const isNarrow = collapsed && !isMobile;
    return (
      <div
        className={`flex flex-col h-full bg-[#0B1120] text-slate-300 border-r border-white/[0.06] select-none transition-all duration-200 ${
          isNarrow ? 'w-[76px]' : 'w-[264px]'
        }`}
      >
        {/* Brand Header */}
        <div className={`h-16 flex items-center border-b border-white/[0.06] shrink-0 ${isNarrow ? 'justify-center px-2' : 'justify-between px-4'}`}>
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 to-blue-600 flex items-center justify-center shadow-lg shadow-indigo-500/25 shrink-0 ring-1 ring-white/15">
              <GraduationCap className="w-5 h-5 text-white" />
            </div>
            {!isNarrow && (
              <div className="min-w-0 leading-tight">
                <p className="text-[13.5px] font-bold text-white tracking-tight truncate">RGPV Analytics</p>
                <p className="text-[10.5px] text-slate-400 truncate">Academic Intelligence</p>
              </div>
            )}
          </div>

          {isMobile ? (
            <button onClick={() => setMobileOpen(false)} className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/10">
              <X className="w-4 h-4" />
            </button>
          ) : (
            !isNarrow && (
              <button
                onClick={() => setCollapsed(true)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.07] transition"
                title="Collapse sidebar"
              >
                <PanelLeftClose className="w-4 h-4" />
              </button>
            )
          )}
        </div>

        {/* Expand button when collapsed */}
        {isNarrow && (
          <div className="px-2 pt-3 flex justify-center">
            <button
              onClick={() => setCollapsed(false)}
              className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.07] transition"
              title="Expand sidebar"
            >
              <PanelLeftOpen className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* Grouped Navigation */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
          {navGroups.map((group) => (
            <div key={group.label}>
              {!isNarrow && (
                <p className="px-3 mb-2 text-[10px] font-semibold uppercase tracking-[0.12em] text-slate-500">
                  {group.label}
                </p>
              )}
              <div className="space-y-0.5">
                {group.items.map(({ to, label, icon: Icon, badgeKey }) => {
                  const badgeVal = badgeKey === 'backlogs' ? pendingBacklogsCount : 0;
                  return (
                    <NavLink
                      key={to}
                      to={to}
                      end={to === '/'}
                      onClick={() => setMobileOpen(false)}
                      title={isNarrow ? label : undefined}
                      className={({ isActive }) =>
                        `group relative flex items-center gap-3 rounded-xl text-[13px] font-medium transition-all duration-150 ${
                          isNarrow ? 'justify-center p-2.5' : 'px-3 py-2.5'
                        } ${
                          isActive
                            ? 'bg-indigo-500/15 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.06)] ring-1 ring-indigo-400/25'
                            : 'text-slate-400 hover:bg-white/[0.05] hover:text-slate-100'
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          {isActive && (
                            <span className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 rounded-r-full bg-indigo-400" />
                          )}
                          <Icon className={`w-[17px] h-[17px] shrink-0 transition ${isActive ? 'text-indigo-400' : 'text-slate-400 group-hover:text-slate-200'}`} />
                          {!isNarrow && <span className="flex-1 truncate">{label}</span>}
                          {!isNarrow && badgeVal > 0 && (
                            <span className="px-1.5 py-0.5 rounded-md bg-amber-500/20 text-amber-300 text-[10px] font-bold tabular-nums ring-1 ring-amber-400/25">
                              {badgeVal}
                            </span>
                          )}
                        </>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        {/* Bottom User Profile & Logout */}
        <div className="p-3 border-t border-white/[0.06] bg-white/[0.015] shrink-0">
          {isNarrow ? (
            <button
              onClick={handleLogout}
              title="Sign Out"
              className="w-full flex items-center justify-center p-2.5 rounded-xl text-rose-400 hover:bg-rose-500/15 transition"
            >
              <LogOut className="w-4 h-4" />
            </button>
          ) : (
            <div className="flex items-center gap-2.5 rounded-xl p-2 bg-white/[0.03] ring-1 ring-white/[0.06]">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 text-white flex items-center justify-center text-xs font-bold shrink-0">
                {initials}
              </div>
              <div className="flex-1 min-w-0 leading-tight">
                <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
                <p className="text-[10.5px] text-slate-400 uppercase tracking-wide truncate">{user?.role}</p>
              </div>
              <button
                onClick={handleLogout}
                title="Sign Out"
                className="p-1.5 rounded-lg text-slate-400 hover:text-rose-300 hover:bg-rose-500/15 transition"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="min-h-screen flex bg-[#F4F6FB]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex shrink-0 sticky top-0 h-screen">{renderSidebar(false)}</aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-950/60 backdrop-blur-[2px]" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10 h-full">{renderSidebar(true)}</div>
        </div>
      )}

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Refined Top Bar */}
        <header className="sticky top-0 z-30 h-16 bg-white/90 backdrop-blur-md border-b border-slate-200/80 px-4 lg:px-7 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-xl text-slate-600 hover:bg-slate-100"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            <div className="hidden md:flex items-center gap-2 text-xs text-slate-400 min-w-0">
              <span className="font-medium text-slate-500">Workspace</span>
              <span>/</span>
              <span className="font-semibold text-[#0F1F4B] truncate">{pageTitle}</span>
            </div>

            <form onSubmit={handleSearchSubmit} className="relative hidden sm:block ml-2 w-60 xl:w-72">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={globalSearch}
                onChange={(e) => setGlobalSearch(e.target.value)}
                placeholder="Search enrollment or student..."
                className="w-full pl-9 pr-3 py-1.5 rounded-lg bg-slate-100/80 border border-slate-200/70 text-xs text-slate-800 placeholder-slate-400 focus:bg-white focus:border-indigo-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/15 transition"
              />
            </form>
          </div>

          <div className="flex items-center gap-2">
            {/* Academic Year Pill */}
            <div className="hidden xl:flex items-center gap-1.5 pl-2.5 pr-1 py-1 rounded-lg border border-slate-200/90 bg-white text-xs text-slate-600">
              <Calendar className="w-3.5 h-3.5 text-slate-400" />
              <select
                value={academicYearId}
                onChange={(e) => setAcademicYearId(e.target.value)}
                className="bg-transparent text-xs font-medium text-slate-700 focus:outline-none pr-1 cursor-pointer"
                aria-label="Academic Year"
              >
                <option value="">All Years</option>
                {masters.academic_years.map((ay) => (
                  <option key={ay.id} value={ay.id}>{ay.label}</option>
                ))}
              </select>
            </div>

            {/* Semester Pill */}
            <div className="hidden xl:flex items-center gap-1.5 pl-2.5 pr-1 py-1 rounded-lg border border-slate-200/90 bg-white text-xs text-slate-600">
              <Layers className="w-3.5 h-3.5 text-slate-400" />
              <select
                value={semesterId}
                onChange={(e) => setSemesterId(e.target.value)}
                className="bg-transparent text-xs font-medium text-slate-700 focus:outline-none pr-1 cursor-pointer"
                aria-label="Semester"
              >
                <option value="">All Semesters</option>
                {masters.semesters.map((sem) => (
                  <option key={sem.id} value={sem.id}>{sem.name}</option>
                ))}
              </select>
            </div>

            <div className="h-5 w-px bg-slate-200 mx-1 hidden sm:block" />

            {/* Notifications Dropdown */}
            <div className="relative" ref={notifRef}>
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative p-2 rounded-lg text-slate-600 hover:bg-slate-100 transition"
                aria-label="Notifications"
              >
                <Bell className="w-[18px] h-[18px]" />
                {unreadCount > 0 && (
                  <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-indigo-600 ring-2 ring-white" />
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 bg-white rounded-2xl shadow-soft border border-slate-200/90 overflow-hidden z-40">
                  <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between">
                    <span className="text-xs font-bold text-[#0F1F4B]">Notifications {unreadCount > 0 && `(${unreadCount})`}</span>
                    {unreadCount > 0 && (
                      <button onClick={handleMarkAllRead} className="inline-flex items-center gap-1 text-[11px] font-semibold text-indigo-600 hover:text-indigo-800">
                        <CheckCheck className="w-3.5 h-3.5" /> Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-slate-100">
                    {notifications.length === 0 ? (
                      <p className="p-6 text-xs text-slate-400 text-center">You're all caught up.</p>
                    ) : (
                      notifications.map((n) => (
                        <div
                          key={n.id}
                          onClick={() => handleMarkRead(n.id)}
                          className={`p-3.5 cursor-pointer hover:bg-slate-50 transition ${!n.is_read ? 'bg-indigo-50/40' : ''}`}
                        >
                          <p className="text-xs font-semibold text-slate-800">{n.title}</p>
                          <p className="text-[11.5px] text-slate-500 mt-0.5 leading-relaxed">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Profile Dropdown */}
            <div className="relative" ref={profileRef}>
              <button
                onClick={() => setProfileOpen((v) => !v)}
                className="flex items-center gap-2 pl-1.5 pr-2 py-1 rounded-xl hover:bg-slate-100 transition"
              >
                <div className="w-8 h-8 rounded-lg bg-[#0B1120] text-white flex items-center justify-center text-xs font-bold">
                  {initials}
                </div>
                <div className="hidden sm:block text-left leading-tight">
                  <p className="text-xs font-semibold text-slate-800 max-w-[120px] truncate">{user?.full_name}</p>
                  <p className="text-[10px] font-semibold uppercase tracking-wide text-indigo-600">{user?.role}</p>
                </div>
                <ChevronDown className="w-3.5 h-3.5 text-slate-400 hidden sm:block" />
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-56 bg-white rounded-2xl shadow-soft border border-slate-200/90 overflow-hidden z-40 py-1.5">
                  <div className="px-4 py-2.5 border-b border-slate-100">
                    <p className="text-xs font-bold text-[#0F1F4B] truncate">{user?.full_name}</p>
                    <p className="text-[11px] text-slate-500 truncate">{user?.email}</p>
                  </div>
                  <button
                    onClick={() => { setProfileOpen(false); navigate('/settings'); }}
                    className="w-full px-4 py-2 text-left text-xs font-medium text-slate-700 hover:bg-slate-50 flex items-center gap-2.5"
                  >
                    <Settings className="w-3.5 h-3.5 text-slate-400" /> Account Settings
                  </button>
                  <button
                    onClick={handleLogout}
                    className="w-full px-4 py-2 text-left text-xs font-medium text-rose-600 hover:bg-rose-50 flex items-center gap-2.5"
                  >
                    <LogOut className="w-3.5 h-3.5" /> Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 p-4 lg:p-7 max-w-[1520px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
