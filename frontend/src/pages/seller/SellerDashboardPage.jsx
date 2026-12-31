import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Package, ShoppingCart, TrendingUp } from "lucide-react";
import api from "../../api/client";

export default function SellerDashboardPage() {
  const [profile, setProfile] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    store_name: "",
    description: "",
    gstin: "",
    pan: "",
    bank_account_number: "",
    ifsc_code: "",
  });

  const load = async () => {
    setLoading(true);
    try {
      const profRes = await api.get("/seller/onboarding/");
      setProfile(profRes.data);
      if (profRes.data.kyc_status === "APPROVED") {
        const dashRes = await api.get("/seller/dashboard/");
        setStats(dashRes.data);
      }
    } catch (err) {
      if (err.response?.status !== 404) {
        setError("Unable to load seller dashboard.");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleOnboard = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const { data } = await api.post("/seller/onboarding/", form);
      setProfile(data);
    } catch (err) {
      const data = err.response?.data;
      setError(typeof data === "object" ? Object.values(data).flat().join(" ") : "Onboarding failed.");
    }
  };

  if (loading) return <div className="text-slate-500">Loading seller dashboard...</div>;

  if (!profile) {
    return (
      <div className="max-w-2xl bg-white p-6 rounded-xl border border-slate-200 space-y-4">
        <h1 className="text-2xl font-bold">Seller KYC Onboarding</h1>
        <p className="text-sm text-slate-600">Submit your store and tax details for admin verification.</p>
        {error && <div className="p-3 rounded bg-red-50 text-red-700 text-sm">{error}</div>}
        <form onSubmit={handleOnboard} className="space-y-4">
          <input
            type="text"
            required
            placeholder="Store Name"
            value={form.store_name}
            onChange={(e) => setForm({ ...form, store_name: e.target.value })}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <textarea
            placeholder="Store Description"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              placeholder="GSTIN"
              value={form.gstin}
              onChange={(e) => setForm({ ...form, gstin: e.target.value })}
              className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="PAN"
              value={form.pan}
              onChange={(e) => setForm({ ...form, pan: e.target.value })}
              className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Bank Account Number"
              value={form.bank_account_number}
              onChange={(e) => setForm({ ...form, bank_account_number: e.target.value })}
              className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="IFSC Code"
              value={form.ifsc_code}
              onChange={(e) => setForm({ ...form, ifsc_code: e.target.value })}
              className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <button type="submit" className="bg-brand-600 text-white font-semibold px-5 py-2.5 rounded-lg text-sm">
            Submit for Verification
          </button>
        </form>
      </div>
    );
  }

  if (profile.kyc_status !== "APPROVED") {
    return (
      <div className="bg-white p-6 rounded-xl border border-slate-200 max-w-xl">
        <h1 className="text-xl font-bold mb-2">{profile.store_name}</h1>
        <p className="text-sm text-slate-600">
          KYC Verification Status: <span className="font-semibold text-amber-600">{profile.kyc_status}</span>
        </p>
        {profile.rejection_reason && (
          <p className="text-sm text-red-600 mt-2">Reason: {profile.rejection_reason}</p>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">{stats?.store_name}</h1>
          <p className="text-sm text-emerald-600 flex items-center gap-1 font-medium">
            <CheckCircle2 className="w-4 h-4" /> Verified Seller
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500 flex items-center gap-1"><TrendingUp className="w-4 h-4" /> Gross Sales</div>
          <div className="text-2xl font-bold mt-1">₹{Number(stats?.gross_sales || 0).toLocaleString("en-IN")}</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500 flex items-center gap-1"><ShoppingCart className="w-4 h-4" /> Pending Suborders</div>
          <div className="text-2xl font-bold mt-1">{stats?.pending_orders || 0}</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500 flex items-center gap-1"><Package className="w-4 h-4" /> Delivered</div>
          <div className="text-2xl font-bold mt-1">{stats?.delivered_orders || 0}</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-slate-200">
          <div className="text-xs text-slate-500 flex items-center gap-1"><AlertTriangle className="w-4 h-4 text-amber-500" /> Low Stock SKUs</div>
          <div className="text-2xl font-bold mt-1">{stats?.low_stock_variants || 0}</div>
        </div>
      </div>
    </div>
  );
}
