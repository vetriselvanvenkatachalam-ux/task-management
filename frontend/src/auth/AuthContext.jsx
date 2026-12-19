import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const onUnauthorized = () => setUser(null);
    window.addEventListener("taskflow:unauthorized", onUnauthorized);
    api.get("/api/v1/auth/me")
      .then(({ data }) => setUser(data))
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
    return () => window.removeEventListener("taskflow:unauthorized", onUnauthorized);
  }, []);

  async function login(email, password) {
    const { data } = await api.post("/api/v1/auth/login", { email, password });
    setUser(data);
    return data;
  }

  async function register(fullName, email, password) {
    await api.post("/api/v1/auth/register", { full_name: fullName, email, password });
    return login(email, password);
  }

  async function logout() {
    try { await api.post("/api/v1/auth/logout"); }
    finally { setUser(null); }
  }

  const value = useMemo(() => ({ user, loading, login, register, logout }), [user, loading]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
