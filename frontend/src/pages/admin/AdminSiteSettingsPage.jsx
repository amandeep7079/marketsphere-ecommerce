import React, { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import api from "../../api/client";

export default function AdminSiteSettingsPage() {
  const [form, setForm] = useState(null);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api
      .get("/admin/cms/site-settings/")
      .then((res) => setForm(res.data))
      .catch(() => setError("Unable to load site settings."));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setMsg("");
    setError("");
    setSaving(true);
    try {
      const { data } = await api.patch("/admin/cms/site-settings/", form);
      setForm(data);
      setMsg("Header & Footer settings saved! Refresh storefront to see updates.");
    } catch {
      setError("Failed to save site settings.");
    } finally {
      setSaving(false);
    }
  };

  if (!form) return <div className="text-slate-500">Loading Header & Footer settings...</div>;

  const updateHeaderLink = (idx, key, val) => {
    const next = [...(form.header_links || [])];
    next[idx] = { ...next[idx], [key]: val };
    setForm({ ...form, header_links: next });
  };

  const addHeaderLink = () => {
    setForm({ ...form, header_links: [...(form.header_links || []), { label: "New Link", url: "/products" }] });
  };

  const removeHeaderLink = (idx) => {
    setForm({ ...form, header_links: (form.header_links || []).filter((_, i) => i !== idx) });
  };

  return (
    <div className="max-w-4xl space-y-6">
      <h1 className="text-2xl font-bold">Header & Footer Management</h1>
      {msg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}
      {error && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}

      <form onSubmit={handleSave} className="space-y-6">
        <section className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
          <h2 className="font-semibold text-lg">Brand & Top Announcement Bar</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Site Name</label>
              <input
                type="text"
                required
                value={form.site_name}
                onChange={(e) => setForm({ ...form, site_name: e.target.value })}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Tagline</label>
              <input
                type="text"
                value={form.tagline}
                onChange={(e) => setForm({ ...form, tagline: e.target.value })}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Announcement Text</label>
            <input
              type="text"
              value={form.announcement_text}
              onChange={(e) => setForm({ ...form, announcement_text: e.target.value })}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={form.announcement_active}
              onChange={(e) => setForm({ ...form, announcement_active: e.target.checked })}
            />
            Show Top Announcement Bar
          </label>
        </section>

        <section className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-lg">Header Navigation Links</h2>
            <button
              type="button"
              onClick={addHeaderLink}
              className="inline-flex items-center gap-1 text-xs font-semibold bg-slate-900 text-white px-3 py-1.5 rounded-lg"
            >
              <Plus className="w-3.5 h-3.5" /> Add Link
            </button>
          </div>
          <div className="space-y-2">
            {(form.header_links || []).map((lnk, idx) => (
              <div key={idx} className="flex gap-2 items-center">
                <input
                  type="text"
                  placeholder="Label"
                  value={lnk.label}
                  onChange={(e) => updateHeaderLink(idx, "label", e.target.value)}
                  className="border border-slate-300 rounded-lg px-3 py-1.5 text-sm flex-1"
                />
                <input
                  type="text"
                  placeholder="/c/electronics"
                  value={lnk.url}
                  onChange={(e) => updateHeaderLink(idx, "url", e.target.value)}
                  className="border border-slate-300 rounded-lg px-3 py-1.5 text-sm flex-1"
                />
                <button
                  type="button"
                  onClick={() => removeHeaderLink(idx)}
                  className="p-2 text-red-600 hover:bg-red-50 rounded-lg"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </section>

        <section className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
          <h2 className="font-semibold text-lg">Footer Content & Contact</h2>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Footer About Text</label>
            <textarea
              rows={2}
              value={form.footer_about}
              onChange={(e) => setForm({ ...form, footer_about: e.target.value })}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Support Email</label>
              <input
                type="email"
                value={form.support_email}
                onChange={(e) => setForm({ ...form, support_email: e.target.value })}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Support Phone</label>
              <input
                type="text"
                value={form.support_phone}
                onChange={(e) => setForm({ ...form, support_phone: e.target.value })}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Copyright Text</label>
            <input
              type="text"
              value={form.copyright_text}
              onChange={(e) => setForm({ ...form, copyright_text: e.target.value })}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
          </div>
        </section>

        <button
          type="submit"
          disabled={saving}
          className="bg-brand-600 hover:bg-brand-700 text-white font-semibold px-6 py-2.5 rounded-lg text-sm disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save Header & Footer"}
        </button>
      </form>
    </div>
  );
}
