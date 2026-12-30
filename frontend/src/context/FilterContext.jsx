import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';
import { useAuth } from './AuthContext';

const FilterContext = createContext(null);

export function FilterProvider({ children }) {
  const { user } = useAuth();
  const [masters, setMasters] = useState({
    colleges: [],
    branches: [],
    academic_years: [],
    semesters: [],
    grading_schemes: [],
  });
  const [academicYearId, setAcademicYearId] = useState('');
  const [semesterId, setSemesterId] = useState('');
  const [branchId, setBranchId] = useState('');
  const [globalSearch, setGlobalSearch] = useState('');

  const loadMasters = useCallback(async () => {
    if (!user) return;
    try {
      const data = await api.masters();
      setMasters(data);
    } catch {
      // silently ignore before auth
    }
  }, [user]);

  useEffect(() => {
    loadMasters();
  }, [loadMasters]);

  return (
    <FilterContext.Provider
      value={{
        masters,
        loadMasters,
        academicYearId,
        setAcademicYearId,
        semesterId,
        setSemesterId,
        branchId,
        setBranchId,
        globalSearch,
        setGlobalSearch,
      }}
    >
      {children}
    </FilterContext.Provider>
  );
}

export function useFilters() {
  const ctx = useContext(FilterContext);
  if (!ctx) throw new Error('useFilters must be used inside FilterProvider');
  return ctx;
}
