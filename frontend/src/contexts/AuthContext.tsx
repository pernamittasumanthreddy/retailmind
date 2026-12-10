import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';
import type { Store, User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  activeStore: Store | null;
  stores: Store[];
  login: (email: string, password: string) => Promise<User>;
  register: (payload: Record<string, any>) => Promise<User>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  switchStore: (storeId: number) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [stores, setStores] = useState<Store[]>([]);
  const [loading, setLoading] = useState(true);

  const loadStores = useCallback(async () => {
    try {
      const res = await api.get('/stores/');
      const list = Array.isArray(res.data) ? res.data : res.data.results || [];
      setStores(list);
    } catch {
      setStores([]);
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    const token = localStorage.getItem('rm_access_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<User>('/auth/me/');
      setUser(res.data);
      if (res.data.active_store && !localStorage.getItem('rm_active_store_id')) {
        localStorage.setItem('rm_active_store_id', String(res.data.active_store));
      }
      await loadStores();
    } catch {
      localStorage.removeItem('rm_access_token');
      localStorage.removeItem('rm_refresh_token');
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [loadStores]);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = async (email: string, password: string): Promise<User> => {
    const res = await api.post('/auth/login/', { email, password });
    localStorage.setItem('rm_access_token', res.data.tokens.access);
    localStorage.setItem('rm_refresh_token', res.data.tokens.refresh);
    const loggedInUser: User = res.data.user;
    if (loggedInUser.active_store) {
      localStorage.setItem('rm_active_store_id', String(loggedInUser.active_store));
    }
    setUser(loggedInUser);
    await loadStores();
    return loggedInUser;
  };

  const register = async (payload: Record<string, any>): Promise<User> => {
    const res = await api.post('/auth/register/', payload);
    localStorage.setItem('rm_access_token', res.data.tokens.access);
    localStorage.setItem('rm_refresh_token', res.data.tokens.refresh);
    const createdUser: User = res.data.user;
    if (createdUser.active_store) {
      localStorage.setItem('rm_active_store_id', String(createdUser.active_store));
    }
    setUser(createdUser);
    await loadStores();
    return createdUser;
  };

  const logout = async () => {
    try {
      const refresh = localStorage.getItem('rm_refresh_token');
      await api.post('/auth/logout/', { refresh });
    } catch {
      // Ignore logout network failures
    } finally {
      localStorage.removeItem('rm_access_token');
      localStorage.removeItem('rm_refresh_token');
      localStorage.removeItem('rm_active_store_id');
      setUser(null);
      setStores([]);
    }
  };

  const switchStore = async (storeId: number) => {
    localStorage.setItem('rm_active_store_id', String(storeId));
    try {
      const res = await api.patch<User>('/auth/me/', { active_store: storeId });
      setUser(res.data);
    } catch {
      await refreshProfile();
    }
  };

  const storedId = Number(localStorage.getItem('rm_active_store_id'));
  const activeStore =
    stores.find((s) => s.id === storedId) ||
    user?.active_store_detail ||
    stores[0] ||
    null;

  return (
    <AuthContext.Provider
      value={{ user, loading, activeStore, stores, login, register, logout, refreshProfile, switchStore }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
