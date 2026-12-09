import React, { createContext, useContext, useState } from "react";
import { apiFetch } from "../api/client";

export interface UserInfo {
  id: string;
  email: string;
  full_name: string;
  roles: string[];
}

interface AuthResponse {
  user: UserInfo;
  tokens: {
    access: string;
    refresh: string;
  };
}

interface AuthContextValue {
  user: UserInfo | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, fullName: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  updateUserName: (fullName: string) => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserInfo | null>(() => {
    const saved = localStorage.getItem("tripsphere_user");
    return saved ? (JSON.parse(saved) as UserInfo) : null;
  });

  const saveSession = (data: AuthResponse) => {
    localStorage.setItem("tripsphere_access_token", data.tokens.access);
    localStorage.setItem("tripsphere_refresh_token", data.tokens.refresh);
    localStorage.setItem("tripsphere_user", JSON.stringify(data.user));
    setUser(data.user);
  };

  const clearSession = () => {
    localStorage.removeItem("tripsphere_access_token");
    localStorage.removeItem("tripsphere_refresh_token");
    localStorage.removeItem("tripsphere_user");
    setUser(null);
  };

  const login = async (email: string, password: string) => {
    const data = await apiFetch<AuthResponse>("/api/v1/auth/login/", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    saveSession(data);
  };

  const register = async (email: string, fullName: string, password: string) => {
    const data = await apiFetch<AuthResponse>("/api/v1/auth/register/", {
      method: "POST",
      body: JSON.stringify({ email, full_name: fullName, password }),
    });
    saveSession(data);
  };

  const logout = async () => {
    const refresh = localStorage.getItem("tripsphere_refresh_token");
    try {
      if (refresh) {
        await apiFetch("/api/v1/auth/logout/", {
          method: "POST",
          body: JSON.stringify({ refresh }),
        });
      }
    } finally {
      clearSession();
    }
  };

  const updateUserName = (fullName: string) => {
    if (!user) return;
    const updated = { ...user, full_name: fullName };
    localStorage.setItem("tripsphere_user", JSON.stringify(updated));
    setUser(updated);
  };

  return (
    <AuthContext.Provider value={{ user, login, register, logout, updateUserName }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}