import React, { createContext, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    const init = async () => {
      if (!getToken()) {
        if (mounted) setLoading(false);
        return;
      }
      try {
        const me = await api.me();
        if (mounted) setUser(me);
      } catch {
        setToken(null);
        if (mounted) setUser(null);
      } finally {
        if (mounted) setLoading(false);
      }
    };
    init();

    const handleUnauthorized = () => setUser(null);
    window.addEventListener('rgpv:unauthorized', handleUnauthorized);
    return () => {
      mounted = false;
      window.removeEventListener('rgpv:unauthorized', handleUnauthorized);
    };
  }, []);

  const login = async (username_or_email, password) => {
    const res = await api.login({ username_or_email, password });
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const setupAdmin = async (payload) => {
    const res = await api.setupAdmin(payload);
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload) => {
    const res = await api.register(payload);
    setToken(res.access_token);
    setUser(res.user);
    return res.user;
  };

  const logout = () => {
    setToken(null);
    setUser(null);
  };

  const value = {
    user,
    loading,
    isAdmin: user?.role === 'admin',
    isStudent: user?.role === 'student',
    login,
    register,
    setupAdmin,
    logout,
    refreshUser: async () => {
      const me = await api.me();
      setUser(me);
    },
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
