import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function AdminCategoriesPage() {
  const [categories, setCategories] = useState([]);
  const [name, setName] = useState("");
  const [parent, setParent] = useState("");
  const [error, setError] = useState("");

  const load = () => {
    api
      .get("/admin/categories/")
      .then((res) => setCategories(res.data.results || res.data || []))
      .catch(() => setError("Unable to load categories."));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/admin/categories/", { name, parent: parent || null });
      setName("");
      setParent("");
      load();
    } catch {
      setError("Failed to create category.");
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Category & Subcategory Management</h1>
      {error && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}

      <form onSubmit={handleCreate} className="bg-white p-5 rounded-xl border border-slate-200 flex flex-wrap gap-3">
        <input
          type="text"
          required
          placeholder="Category name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="border border-slate-300 rounded-lg px-3 py-2 text-sm flex-1 min-w-[200px]"
        />
        <select
          value={parent}
          onChange={(e) => setParent(e.target.value)}
          className="border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
        >
          <option value="">Top-Level Category</option>
          {categories.filter((c) => !c.parent).map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
        <button type="submit" className="bg-brand-600 text-white font-semibold px-4 py-2 rounded-lg text-sm">
          Add Category
        </button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Slug</th>
              <th className="px-4 py-3">Parent</th>
            </tr>
          </thead>
          <tbody>
            {categories.map((c) => (
              <tr key={c.id} className="border-b border-slate-100">
                <td className="px-4 py-3 font-medium">{c.name}</td>
                <td className="px-4 py-3 text-slate-500">{c.slug}</td>
                <td className="px-4 py-3 text-slate-500">{c.parent ? "Subcategory" : "Root"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
