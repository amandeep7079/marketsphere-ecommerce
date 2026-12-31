import React, { useEffect, useState } from "react";
import { CheckCircle2, AlertCircle } from "lucide-react";
import { useAuth } from "../../context/AuthContext";

export default function ProfilePage() {
  const { user, updateProfile, resendVerification, changePassword } = useAuth();

  const [form, setForm] = useState({
    full_name: "",
    phone: "",
    date_of_birth: "",
    gender: "",
    preferred_language: "en",
    marketing_opt_in: false,
  });
  const [profileMsg, setProfileMsg] = useState("");
  const [profileErr, setProfileErr] = useState("");
  const [saving, setSaving] = useState(false);

  const [pwForm, setPwForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [pwMsg, setPwMsg] = useState("");
  const [pwErr, setPwErr] = useState("");
  const [verifyMsg, setVerifyMsg] = useState("");

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name || "",
        phone: user.phone || "",
        date_of_birth: user.customer_profile?.date_of_birth || "",
        gender: user.customer_profile?.gender || "",
        preferred_language: user.customer_profile?.preferred_language || "en",
        marketing_opt_in: Boolean(user.customer_profile?.marketing_opt_in),
      });
    }
  }, [user]);

  const handleProfileSubmit = async (e) => {
    e.preventDefault();
    setProfileMsg("");
    setProfileErr("");
    setSaving(true);
    try {
      await updateProfile({
        full_name: form.full_name,
        phone: form.phone || null,
        ...(user.role === "CUSTOMER" && {
          customer_profile: {
            date_of_birth: form.date_of_birth || null,
            gender: form.gender,
            preferred_language: form.preferred_language,
            marketing_opt_in: form.marketing_opt_in,
          },
        }),
      });
      setProfileMsg("Profile updated successfully.");
    } catch (err) {
      const data = err.response?.data;
      setProfileErr(typeof data === "object" ? Object.values(data).flat().join(" ") : "Update failed.");
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    setPwMsg("");
    setPwErr("");
    if (pwForm.new_password !== pwForm.confirm_password) {
      setPwErr("New passwords do not match.");
      return;
    }
    try {
      await changePassword(pwForm);
      setPwMsg("Password updated successfully.");
      setPwForm({ current_password: "", new_password: "", confirm_password: "" });
    } catch (err) {
      const data = err.response?.data;
      setPwErr(typeof data === "object" ? Object.values(data).flat().join(" ") : "Failed to update password.");
    }
  };

  const handleResend = async () => {
    const res = await resendVerification(user.email);
    setVerifyMsg(res.detail || "Verification email sent.");
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
      <div className="bg-white p-6 rounded-xl border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">{user?.full_name}</h1>
          <p className="text-sm text-slate-500">{user?.email}</p>
        </div>
        {user?.is_verified ? (
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold bg-emerald-50 text-emerald-700 px-3 py-1.5 rounded-full">
            <CheckCircle2 className="w-4 h-4" /> Email Verified
          </span>
        ) : (
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold bg-amber-50 text-amber-700 px-3 py-1.5 rounded-full">
              <AlertCircle className="w-4 h-4" /> Email Unverified
            </span>
            <button
              type="button"
              onClick={handleResend}
              className="text-xs font-semibold text-brand-600 hover:underline"
            >
              Resend link
            </button>
          </div>
        )}
      </div>

      {verifyMsg && <div className="p-3 rounded-lg bg-blue-50 text-blue-700 text-sm">{verifyMsg}</div>}

      <form onSubmit={handleProfileSubmit} className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
        <h2 className="text-lg font-semibold">Profile Details</h2>
        {profileMsg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{profileMsg}</div>}
        {profileErr && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{profileErr}</div>}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium mb-1">Full Name</label>
            <input
              type="text"
              required
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Phone</label>
            <input
              type="tel"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          {user?.role === "CUSTOMER" && (
            <>
              <div>
                <label className="block text-sm font-medium mb-1">Date of Birth</label>
                <input
                  type="date"
                  value={form.date_of_birth}
                  onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Gender</label>
                <select
                  value={form.gender}
                  onChange={(e) => setForm({ ...form, gender: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
                >
                  <option value="">Prefer not to say</option>
                  <option value="FEMALE">Female</option>
                  <option value="MALE">Male</option>
                  <option value="OTHER">Other</option>
                </select>
              </div>
            </>
          )}
        </div>

        {user?.role === "CUSTOMER" && (
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={form.marketing_opt_in}
              onChange={(e) => setForm({ ...form, marketing_opt_in: e.target.checked })}
              className="rounded border-slate-300"
            />
            Receive personalized offers and deal alerts
          </label>
        )}

        <button
          type="submit"
          disabled={saving}
          className="bg-brand-600 hover:bg-brand-700 text-white font-semibold px-5 py-2 rounded-lg text-sm transition disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save Changes"}
        </button>
      </form>

      <form onSubmit={handlePasswordSubmit} className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
        <h2 className="text-lg font-semibold">Change Password</h2>
        {pwMsg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{pwMsg}</div>}
        {pwErr && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{pwErr}</div>}

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <input
            type="password"
            required
            placeholder="Current password"
            value={pwForm.current_password}
            onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="password"
            required
            minLength={8}
            placeholder="New password"
            value={pwForm.new_password}
            onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="password"
            required
            minLength={8}
            placeholder="Confirm new password"
            value={pwForm.confirm_password}
            onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
        </div>
        <button
          type="submit"
          className="bg-slate-900 hover:bg-slate-800 text-white font-semibold px-5 py-2 rounded-lg text-sm transition"
        >
          Update Password
        </button>
      </form>
    </div>
  );
}
