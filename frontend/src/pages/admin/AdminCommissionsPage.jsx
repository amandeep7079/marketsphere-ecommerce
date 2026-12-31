import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function AdminCommissionsPage() {
  const [rules, setRules] = useState([]);
  const [rate, setRate] = useState("10.00");

  const load = () => {
    api.get("/admin/commissions/").then((res) => setRules(res.data.results || res.data || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    await api.post("/admin/commissions/", {
      rate_percent: rate,
      effective_from: new Date().toISOString(),
      is_active: true,
    });
    load();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Commission Configuration</h1>
      <form onSubmit={handleCreate} className="bg-white p-5 rounded-xl border border-slate-200 flex gap-3 items-center">
        <input
          type="number"
          step="0.01"
          min="0"
          max="100"
          value={rate}
          onChange={(e) => setRate(e.target.value)}
          className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
        />
        <button type="submit" className="bg-brand-600 text-white font-semibold px-4 py-2 rounded-lg text-sm">
          Add Global Commission (%)
        </button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">Scope</th>
              <th className="px-4 py-3">Rate (%)</th>
              <th className="px-4 py-3">Active</th>
            </tr>
          </thead>
          <tbody>
            {rules.map((r) => (
              <tr key={r.id} className="border-b border-slate-100">
                <td className="px-4 py-3">{r.seller_name || r.category_name || "Global Default"}</td>
                <td className="px-4 py-3 font-semibold">{r.rate_percent}%</td>
                <td className="px-4 py-3">{r.is_active ? "Active" : "Inactive"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
