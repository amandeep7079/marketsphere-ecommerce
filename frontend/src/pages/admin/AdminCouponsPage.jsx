import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function AdminCouponsPage() {
  const [coupons, setCoupons] = useState([]);
  const [form, setForm] = useState({
    code: "",
    discount_type: "PERCENT",
    discount_value: "10",
    max_discount: "500",
    min_order_amount: "500",
  });
  const [error, setError] = useState("");

  const load = () => {
    api.get("/admin/coupons/").then((res) => setCoupons(res.data.results || res.data || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const now = new Date();
      const later = new Date(now.getTime() + 90 * 24 * 60 * 60 * 1000);
      await api.post("/admin/coupons/", {
        ...form,
        code: form.code.trim().toUpperCase(),
        valid_from: now.toISOString(),
        valid_to: later.toISOString(),
        is_active: true,
      });
      setForm({ code: "", discount_type: "PERCENT", discount_value: "10", max_discount: "500", min_order_amount: "500" });
      load();
    } catch {
      setError("Could not create coupon (ensure code is unique).");
    }
  };

  const toggle = async (c) => {
    await api.patch(`/admin/coupons/${c.id}/`, { is_active: !c.is_active });
    load();
  };

  const remove = async (id) => {
    await api.delete(`/admin/coupons/${id}/`);
    load();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Coupon Management</h1>
      {error && <div className="p-3 rounded bg-red-50 text-red-700 text-sm">{error}</div>}

      <form onSubmit={handleCreate} className="bg-white p-5 rounded-xl border border-slate-200 grid grid-cols-1 sm:grid-cols-5 gap-3">
        <input
          type="text"
          required
          placeholder="Code (e.g. SAVE20)"
          value={form.code}
          onChange={(e) => setForm({ ...form, code: e.target.value })}
          className="border border-slate-300 rounded-lg px-3 py-2 text-sm uppercase"
        />
        <select
          value={form.discount_type}
          onChange={(e) => setForm({ ...form, discount_type: e.target.value })}
          className="border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
        >
          <option value="PERCENT">Percent (%)</option>
          <option value="FLAT">Flat (₹)</option>
        </select>
        <input
          type="number"
          required
          placeholder="Value"
          value={form.discount_value}
          onChange={(e) => setForm({ ...form, discount_value: e.target.value })}
          className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
        />
        <input
          type="number"
          placeholder="Min Order (₹)"
          value={form.min_order_amount}
          onChange={(e) => setForm({ ...form, min_order_amount: e.target.value })}
          className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
        />
        <button type="submit" className="bg-brand-600 text-white font-semibold rounded-lg px-4 py-2 text-sm">
          Create Coupon
        </button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">Code</th>
              <th className="px-4 py-3">Discount</th>
              <th className="px-4 py-3">Min Order</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {coupons.map((c) => (
              <tr key={c.id} className="border-b border-slate-100">
                <td className="px-4 py-3 font-bold">{c.code}</td>
                <td className="px-4 py-3">
                  {c.discount_value} {c.discount_type === "PERCENT" ? "%" : "₹"}
                </td>
                <td className="px-4 py-3">₹{c.min_order_amount}</td>
                <td className="px-4 py-3">{c.is_active ? "Active" : "Disabled"}</td>
                <td className="px-4 py-3 flex gap-2">
                  <button onClick={() => toggle(c)} className="text-xs font-semibold text-brand-600 hover:underline">
                    {c.is_active ? "Disable" : "Enable"}
                  </button>
                  <button onClick={() => remove(c.id)} className="text-xs font-semibold text-red-600 hover:underline">
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
