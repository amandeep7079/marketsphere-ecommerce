import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function AdminSellersPage() {
  const [sellers, setSellers] = useState([]);
  const [customers, setCustomers] = useState([]);

  const load = async () => {
    const [sRes, cRes] = await Promise.all([api.get("/admin/sellers/"), api.get("/admin/customers/")]);
    setSellers(sRes.data.results || sRes.data || []);
    setCustomers(cRes.data.results || cRes.data || []);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const verifySeller = async (id, kyc_status) => {
    await api.patch(`/admin/sellers/${id}/verify/`, { kyc_status });
    load();
  };

  const toggleCustomer = async (id) => {
    await api.patch(`/admin/customers/${id}/toggle-active/`);
    load();
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold mb-4">Seller KYC Management</h1>
        <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
              <tr>
                <th className="px-4 py-3">Store</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">GSTIN</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody>
              {sellers.map((s) => (
                <tr key={s.id} className="border-b border-slate-100">
                  <td className="px-4 py-3 font-medium">{s.store_name}</td>
                  <td className="px-4 py-3 text-slate-600">{s.user_email}</td>
                  <td className="px-4 py-3">{s.gstin || "-"}</td>
                  <td className="px-4 py-3">{s.kyc_status}</td>
                  <td className="px-4 py-3 flex gap-2">
                    <button onClick={() => verifySeller(s.id, "APPROVED")} className="px-2.5 py-1 bg-emerald-600 text-white rounded text-xs">
                      Approve
                    </button>
                    <button onClick={() => verifySeller(s.id, "REJECTED")} className="px-2.5 py-1 bg-red-600 text-white rounded text-xs">
                      Reject
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">Customer Management</h2>
        <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Verified</th>
                <th className="px-4 py-3">Action</th>
              </tr>
            </thead>
            <tbody>
              {customers.map((c) => (
                <tr key={c.id} className="border-b border-slate-100">
                  <td className="px-4 py-3 font-medium">{c.full_name}</td>
                  <td className="px-4 py-3 text-slate-600">{c.email}</td>
                  <td className="px-4 py-3">{c.is_verified ? "Yes" : "No"}</td>
                  <td className="px-4 py-3">
                    <button onClick={() => toggleCustomer(c.id)} className="text-xs font-semibold text-brand-600 hover:underline">
                      Toggle Active
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
