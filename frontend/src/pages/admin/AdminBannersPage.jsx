import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function AdminBannersPage() {
  const [banners, setBanners] = useState([]);
  const [form, setForm] = useState({ title: "", subtitle: "", cta_text: "Shop Now", cta_link: "/products" });

  const load = () => {
    api.get("/admin/cms/banners/").then((res) => setBanners(res.data.results || res.data || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    await api.post("/admin/cms/banners/", { ...form, is_active: true });
    setForm({ title: "", subtitle: "", cta_text: "Shop Now", cta_link: "/products" });
    load();
  };

  const remove = async (id) => {
    await api.delete(`/admin/cms/banners/${id}/`);
    load();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Homepage Banner Management</h1>

      <form onSubmit={handleCreate} className="bg-white p-5 rounded-xl border border-slate-200 grid grid-cols-1 sm:grid-cols-4 gap-3">
        <input
          type="text"
          required
          placeholder="Banner Title"
          value={form.title}
          onChange={(e) => setForm({ ...form, title: e.target.value })}
          className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
        />
        <input
          type="text"
          placeholder="Subtitle"
          value={form.subtitle}
          onChange={(e) => setForm({ ...form, subtitle: e.target.value })}
          className="border border-slate-300 rounded-lg px-3 py-2 text-sm sm:col-span-2"
        />
        <button type="submit" className="bg-brand-600 text-white font-semibold rounded-lg px-4 py-2 text-sm">
          Add Banner
        </button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Subtitle</th>
              <th className="px-4 py-3">Action</th>
            </tr>
          </thead>
          <tbody>
            {banners.map((b) => (
              <tr key={b.id} className="border-b border-slate-100">
                <td className="px-4 py-3 font-medium">{b.title}</td>
                <td className="px-4 py-3 text-slate-600">{b.subtitle}</td>
                <td className="px-4 py-3">
                  <button onClick={() => remove(b.id)} className="text-xs font-semibold text-red-600 hover:underline">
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
