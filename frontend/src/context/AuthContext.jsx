import React, { createContext, useContext, useEffect, useState } from "react";
import api from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchMe = async () => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get("/users/me/");
      setUser(data);
    } catch {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMe();
  }, []);

  const login = async (email, password) => {
    const { data } = await api.post("/auth/login/", { email, password });
    localStorage.setItem("access_token", data.access);
    localStorage.setItem("refresh_token", data.refresh);
    await fetchMe();
  };

  const register = async (payload) => {
    const { data } = await api.post("/auth/register/", payload);
    localStorage.setItem("access_token", data.tokens.access);
    localStorage.setItem("refresh_token", data.tokens.refresh);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    const refresh = localStorage.getItem("refresh_token");
    try {
      if (refresh) await api.post("/auth/logout/", { refresh });
    } finally {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
      setUser(null);
    }
  };

  const forgotPassword = async (email) => {
    const { data } = await api.post("/auth/forgot-password/", { email });
    return data;
  };

  const resetPassword = async (payload) => {
    const { data } = await api.post("/auth/reset-password/", payload);
    return data;
  };

  const verifyEmail = async (uid, token) => {
    const { data } = await api.post("/auth/verify-email/", { uid, token });
    if (localStorage.getItem("access_token")) {
      await fetchMe();
    }
    return data;
  };

  const resendVerification = async (email) => {
    const { data } = await api.post("/auth/resend-verification/", email ? { email } : {});
    return data;
  };

  const updateProfile = async (payload) => {
    const { data } = await api.patch("/users/me/", payload);
    setUser(data);
    return data;
  };

  const changePassword = async (payload) => {
    const { data } = await api.post("/users/me/change-password/", payload);
    return data;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        register,
        logout,
        forgotPassword,
        resetPassword,
        verifyEmail,
        resendVerification,
        updateProfile,
        changePassword,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
