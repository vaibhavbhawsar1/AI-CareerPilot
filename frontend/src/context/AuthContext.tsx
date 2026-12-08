import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

interface AuthUser {
  user_id: number;
  email: string;
  full_name: string;
}

interface AuthContextValue {
  user: AuthUser | null;
  token: string | null;
  loading: boolean;
  sessionReady: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function clearAllAuthStorage() {
  sessionStorage.removeItem('careerpilot_token');
  sessionStorage.removeItem('careerpilot_user');
  sessionStorage.removeItem('careerpilot_boot_id');
  localStorage.removeItem('careerpilot_token');
  localStorage.removeItem('careerpilot_user');
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => {
    localStorage.removeItem('careerpilot_token');
    localStorage.removeItem('careerpilot_user');
    return sessionStorage.getItem('careerpilot_token');
  });
  const [user, setUser] = useState<AuthUser | null>(() => {
    const raw = sessionStorage.getItem('careerpilot_user');
    return raw ? JSON.parse(raw) : null;
  });
  const [loading, setLoading] = useState(false);
  const [sessionReady, setSessionReady] = useState<boolean>(() => !sessionStorage.getItem('careerpilot_token'));
  const [serverBootId, setServerBootId] = useState<string>('');

  useEffect(() => {
    let active = true;
    apiRequest<{ boot_id?: string }>('/health')
      .then((health) => {
        if (!active) return;
        const liveBoot = health.boot_id || '';
        setServerBootId(liveBoot);
        const savedBoot = sessionStorage.getItem('careerpilot_boot_id') || '';
        if (sessionStorage.getItem('careerpilot_token') && liveBoot && savedBoot !== liveBoot) {
          clearAllAuthStorage();
          setToken(null);
          setUser(null);
        }
      })
      .catch(() => {})
      .finally(() => {
        if (active) setSessionReady(true);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!token) {
      clearAllAuthStorage();
    }
  }, [token]);

  useEffect(() => {
    const onUnauthorized = () => {
      clearAllAuthStorage();
      setToken(null);
      setUser(null);
    };
    window.addEventListener('careerpilot:unauthorized', onUnauthorized);
    return () => window.removeEventListener('careerpilot:unauthorized', onUnauthorized);
  }, []);

  const persistAuth = (data: { access_token: string; user_id: number; email: string; full_name: string }) => {
    clearAllAuthStorage();
    sessionStorage.setItem('careerpilot_token', data.access_token);
    const u = { user_id: data.user_id, email: data.email, full_name: data.full_name };
    sessionStorage.setItem('careerpilot_user', JSON.stringify(u));
    if (serverBootId) {
      sessionStorage.setItem('careerpilot_boot_id', serverBootId);
    }
    setToken(data.access_token);
    setUser(u);
    setSessionReady(true);
  };

  const login = async (email: string, password: string) => {
    setLoading(true);
    try {
      const data = await apiRequest<{ access_token: string; user_id: number; email: string; full_name: string }>(
        '/auth/login',
        { method: 'POST', body: JSON.stringify({ email, password }) },
      );
      let liveBoot = serverBootId;
      if (!liveBoot) {
        const health = await apiRequest<{ boot_id?: string }>('/health').catch(() => ({ boot_id: '' }));
        liveBoot = health.boot_id || '';
        if (liveBoot) setServerBootId(liveBoot);
      }
      persistAuth(data);
      if (liveBoot) {
        sessionStorage.setItem('careerpilot_boot_id', liveBoot);
      }
    } finally {
      setLoading(false);
    }
  };

  const register = async (fullName: string, email: string, password: string) => {
    setLoading(true);
    try {
      const data = await apiRequest<{ access_token: string; user_id: number; email: string; full_name: string }>(
        '/auth/register',
        { method: 'POST', body: JSON.stringify({ full_name: fullName, email, password }) },
      );
      let liveBoot = serverBootId;
      if (!liveBoot) {
        const health = await apiRequest<{ boot_id?: string }>('/health').catch(() => ({ boot_id: '' }));
        liveBoot = health.boot_id || '';
        if (liveBoot) setServerBootId(liveBoot);
      }
      persistAuth(data);
      if (liveBoot) {
        sessionStorage.setItem('careerpilot_boot_id', liveBoot);
      }
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    clearAllAuthStorage();
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, sessionReady, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
