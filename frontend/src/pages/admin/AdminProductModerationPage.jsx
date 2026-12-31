import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function AdminProductModerationPage() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    title: "",
    category: "",
    brand: "",
    description: "",
    sku: "",
    mrp: "",
    selling_price: "",
    stock_on_hand: "20",
    image_url: "",
  });

  const load = async () => {
    try {
      const [prodRes, catRes] = await Promise.all([api.get("/admin/products/"), api.get("/categories/")]);
      setProducts(prodRes.data.results || prodRes.data || []);
      const flat = [];
      (catRes.data || []).forEach((c) => {
        flat.push(c);
        (c.children || []).forEach((sub) => flat.push({ ...sub, name: `${c.name} > ${sub.name}` }));
      });
      setCategories(flat);
    } catch {
      setError("Unable to load products.");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await api.post("/admin/products/", {
        title: form.title,
        category: form.category,
        brand: form.brand,
        description: form.description,
        variants: [
          {
            sku: form.sku,
            mrp: form.mrp,
            selling_price: form.selling_price,
            stock_on_hand: Number(form.stock_on_hand || 0),
          },
        ],
        images: form.image_url ? [{ image_url: form.image_url, is_primary: true }] : [],
      });
      setForm({
        title: "",
        category: "",
        brand: "",
        description: "",
        sku: "",
        mrp: "",
        selling_price: "",
        stock_on_hand: "20",
        image_url: "",
      });
      load();
    } catch (err) {
      const data = err.response?.data;
      setError(typeof data === "object" ? JSON.stringify(data) : "Failed to create product.");
    }
  };

  const toggleActive = async (p) => {
    await api.patch(`/admin/products/${p.id}/`, { is_active: !p.is_active });
    load();
  };

  const deleteProduct = async (id) => {
    await api.delete(`/admin/products/${id}/`);
    load();
  };

  const moderate = async (id, approval_status) => {
    await api.patch(`/admin/products/${id}/moderate/`, { approval_status });
    load();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Product Management</h1>
      {error && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}

      <form onSubmit={handleCreate} className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
        <h2 className="font-semibold text-lg">Add New Product</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <input
            type="text"
            required
            placeholder="Product Title"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <select
            required
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
          >
            <option value="">Select Category</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <input
            type="text"
            placeholder="Brand"
            value={form.brand}
            onChange={(e) => setForm({ ...form, brand: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="text"
            required
            placeholder="SKU (unique)"
            value={form.sku}
            onChange={(e) => setForm({ ...form, sku: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="number"
            required
            placeholder="MRP (₹)"
            value={form.mrp}
            onChange={(e) => setForm({ ...form, mrp: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="number"
            required
            placeholder="Selling Price (₹)"
            value={form.selling_price}
            onChange={(e) => setForm({ ...form, selling_price: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="number"
            required
            placeholder="Initial Stock"
            value={form.stock_on_hand}
            onChange={(e) => setForm({ ...form, stock_on_hand: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="url"
            placeholder="Image URL (https://...)"
            value={form.image_url}
            onChange={(e) => setForm({ ...form, image_url: e.target.value })}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm md:col-span-2"
          />
        </div>
        <textarea
          required
          rows={2}
          placeholder="Product description..."
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
        />
        <button type="submit" className="bg-brand-600 hover:bg-brand-700 text-white font-semibold px-5 py-2 rounded-lg text-sm">
          Publish Product
        </button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Category</th>
              <th className="px-4 py-3">Price</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {products.map((p) => (
              <tr key={p.id} className="border-b border-slate-100">
                <td className="px-4 py-3 font-medium">{p.title}</td>
                <td className="px-4 py-3 text-slate-600">{p.category_name}</td>
                <td className="px-4 py-3">₹{p.variants?.[0]?.selling_price || "-"}</td>
                <td className="px-4 py-3">
                  {p.approval_status} • {p.is_active ? "Active" : "Hidden"}
                </td>
                <td className="px-4 py-3 flex flex-wrap gap-2">
                  {p.approval_status !== "APPROVED" && (
                    <button onClick={() => moderate(p.id, "APPROVED")} className="px-2.5 py-1 bg-emerald-600 text-white rounded text-xs">
                      Approve
                    </button>
                  )}
                  <button onClick={() => toggleActive(p)} className="px-2.5 py-1 bg-slate-800 text-white rounded text-xs">
                    {p.is_active ? "Hide" : "Show"}
                  </button>
                  <button onClick={() => deleteProduct(p.id)} className="px-2.5 py-1 bg-red-600 text-white rounded text-xs">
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
