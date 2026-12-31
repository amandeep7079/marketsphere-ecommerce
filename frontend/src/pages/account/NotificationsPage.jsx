import React, { useEffect, useState } from "react";
import { Bell } from "lucide-react";
import api from "../../api/client";

export default function NotificationsPage() {
  const [items, setItems] = useState([]);

  const load = () => {
    api.get("/notifications/").then((res) => setItems(res.data.results || res.data || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id) => {
    await api.patch(`/notifications/${id}/read/`);
    load();
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <Bell className="w-6 h-6 text-brand-600" /> Notifications
      </h1>
      {items.length === 0 ? (
        <div className="bg-white p-8 rounded-xl border border-slate-200 text-center text-slate-500 text-sm">
          No notifications yet.
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div
              key={n.id}
              className={`p-4 rounded-xl border ${n.is_read ? "bg-white border-slate-200" : "bg-brand-50 border-brand-600"}`}
            >
              <div className="flex items-center justify-between">
                <h2 className="font-semibold text-sm">{n.title}</h2>
                {!n.is_read && (
                  <button onClick={() => markRead(n.id)} className="text-xs font-semibold text-brand-600 hover:underline">
                    Mark read
                  </button>
                )}
              </div>
              <p className="text-xs text-slate-600 mt-1">{n.body}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
