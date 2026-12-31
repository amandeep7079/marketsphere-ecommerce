import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

export default function VerifyEmailPage() {
  const { verifyEmail } = useAuth();
  const [searchParams] = useSearchParams();
  const [status, setStatus] = useState("verifying");
  const [message, setMessage] = useState("Verifying your email...");

  useEffect(() => {
    const uid = searchParams.get("uid");
    const token = searchParams.get("token");
    if (!uid || !token) {
      setStatus("error");
      setMessage("Invalid verification link.");
      return;
    }

    verifyEmail(uid, token)
      .then((res) => {
        setStatus("success");
        setMessage(res.detail || "Your email has been verified.");
      })
      .catch((err) => {
        setStatus("error");
        const data = err.response?.data;
        setMessage(typeof data === "object" ? Object.values(data).flat().join(" ") : "Verification failed.");
      });
  }, [searchParams]);

  return (
    <div className="max-w-md mx-auto mt-12 bg-white p-8 rounded-xl shadow-sm border border-slate-200 text-center">
      <h1 className="text-2xl font-bold mb-3">Email Verification</h1>
      <p
        className={`text-sm mb-6 ${
          status === "success" ? "text-emerald-700" : status === "error" ? "text-red-700" : "text-slate-600"
        }`}
      >
        {message}
      </p>
      <Link
        to="/account/profile"
        className="inline-block bg-brand-600 hover:bg-brand-700 text-white font-semibold px-5 py-2.5 rounded-lg text-sm"
      >
        Go to Profile
      </Link>
    </div>
  );
}
