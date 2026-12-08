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
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('careerpilot_token'));
  const [user, setUser] = useState<AuthUser | null>(() => {
    const raw = localStorage.getItem('careerpilot_user');
    return raw ? JSON.parse(raw) : null;
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!token) {
      localStorage.removeItem('careerpilot_token');
      localStorage.removeItem('careerpilot_user');
    }
  }, [token]);

  useEffect(() => {
    const onUnauthorized = () => {
      setToken(null);
      setUser(null);
    };
    window.addEventListener('careerpilot:unauthorized', onUnauthorized);
    return () => window.removeEventListener('careerpilot:unauthorized', onUnauthorized);
  }, []);

  const persistAuth = (data: { access_token: string; user_id: number; email: string; full_name: string }) => {
    localStorage.setItem('careerpilot_token', data.access_token);
    const u = { user_id: data.user_id, email: data.email, full_name: data.full_name };
    localStorage.setItem('careerpilot_user', JSON.stringify(u));
    setToken(data.access_token);
    setUser(u);
  };

  const login = async (email: string, password: string) => {
    setLoading(true);
    try {
      const data = await apiRequest<{ access_token: string; user_id: number; email: string; full_name: string }>(
        '/auth/login',
        { method: 'POST', body: JSON.stringify({ email, password }) },
      );
      persistAuth(data);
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
      persistAuth(data);
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
