import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiRequest } from '../lib/api';
import type { AuthStatus, OperatingMode } from '../types';

interface AuthContextValue {
  auth: AuthStatus | null;
  loading: boolean;
  mode: OperatingMode;
  setMode: (mode: OperatingMode) => void;
  refreshAuth: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [auth, setAuth] = useState<AuthStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [mode, setMode] = useState<OperatingMode>('real');

  const refreshAuth = useCallback(async () => {
    try {
      const data = await apiRequest<AuthStatus>('/api/auth/status');
      setAuth(data);
    } catch {
      setAuth({
        authenticated: false,
        user: null,
        google_oauth_configured: false,
        gemini_configured: false,
        gemini_model: 'gemini-2.5-flash',
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAuth();
  }, [refreshAuth]);

  const logout = useCallback(async () => {
    await apiRequest('/api/auth/logout', { method: 'POST' });
    setMode('real');
    await refreshAuth();
  }, [refreshAuth]);

  return (
    <AuthContext.Provider value={{ auth, loading, mode, setMode, refreshAuth, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
