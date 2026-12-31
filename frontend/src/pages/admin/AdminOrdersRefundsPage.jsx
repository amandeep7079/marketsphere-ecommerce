import React, { useEffect, useState } from "react";
import api from "../../api/client";

const STATUS_TABS = [
  { key: "PENDING", label: "Pending Approval" },
  { key: "ALL", label: "All Orders" },
  { key: "CONFIRMED", label: "Approved" },
  { key: "PACKED", label: "Packed" },
  { key: "SHIPPED", label: "Shipped" },
  { key: "DELIVERED", label: "Delivered" },
  { key: "CANCELLED", label: "Cancelled" },
];

export default function AdminOrdersRefundsPage() {
  const [orders, setOrders] = useState([]);
  const [refunds, setRefunds] = useState([]);
  const [statusFilter, setStatusFilter] = useState("PENDING");
  const [tracking, setTracking] = useState({});
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [oRes, rRes] = await Promise.all([api.get("/admin/orders/"), api.get("/admin/refunds/")]);
      setOrders(oRes.data.results || oRes.data || []);
      setRefunds(rRes.data.results || rRes.data || []);
    } catch {
      setError("Unable to load orders.");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const transitionSubOrder = async (subId, status) => {
    setError("");
    setMsg("");
    try {
      const payload = { status };
      if (status === "SHIPPED") {
        payload.carrier_name = "Standard Express";
        payload.tracking_number = tracking[subId] || `TRK-${Date.now().toString().slice(-6)}`;
      }
      await api.post(`/admin/sub-orders/${subId}/transition/`, payload);
      setMsg(`Order status updated to ${status}.`);
      load();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update order status.");
    }
  };

  const isPendingStatus = (st) => st === "PLACED" || st === "PENDING_PAYMENT";

  const filteredOrders = orders.filter((o) => {
    if (statusFilter === "ALL") return true;
    if (statusFilter === "PENDING") return (o.sub_orders || []).some((s) => isPendingStatus(s.status));
    return (o.sub_orders || []).some((s) => s.status === statusFilter);
  });

  const pendingCount = orders.filter((o) => (o.sub_orders || []).some((s) => isPendingStatus(s.status))).length;

  return (
    <div className="space-y-8">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <h1 className="text-2xl font-bold">Order Approval & Shipping Management</h1>
          <span className="text-xs text-slate-500">{filteredOrders.length} order(s)</span>
        </div>

        <div className="flex flex-wrap gap-2 mb-4">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setStatusFilter(tab.key)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                statusFilter === tab.key
                  ? "bg-brand-600 text-white"
                  : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-50"
              }`}
            >
              {tab.label}
              {tab.key === "PENDING" && pendingCount > 0 && (
                <span className="ml-1.5 bg-amber-400 text-slate-950 px-1.5 py-0.5 rounded-full text-[10px] font-bold">
                  {pendingCount}
                </span>
              )}
            </button>
          ))}
        </div>

        {msg && <div className="mb-4 p-3 rounded-lg bg-emerald-50 text-emerald-700 text-sm">{msg}</div>}
        {error && <div className="mb-4 p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}

        <div className="space-y-4">
          {filteredOrders.length === 0 ? (
            <div className="bg-white p-8 rounded-xl border border-slate-200 text-center text-sm text-slate-500">
              No orders found in this status.
            </div>
          ) : (
            filteredOrders.map((o) => (
              <div key={o.id} className="bg-white p-5 rounded-xl border border-slate-200 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-3">
                  <div>
                    <div className="font-bold text-slate-900 text-base">{o.order_number}</div>
                    <div className="text-xs text-slate-600 mt-0.5">
                      Customer: <strong>{o.customer_name}</strong> ({o.customer_email})
                    </div>
                    {o.shipping_address_snapshot && (
                      <div className="text-xs text-slate-500 mt-0.5">
                        Ship to: {o.shipping_address_snapshot.recipient_name}, {o.shipping_address_snapshot.line1},{" "}
                        {o.shipping_address_snapshot.city}, {o.shipping_address_snapshot.state} -{" "}
                        {o.shipping_address_snapshot.postal_code} (Ph: {o.shipping_address_snapshot.phone})
                      </div>
                    )}
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold text-slate-900">
                      ₹{Number(o.grand_total).toLocaleString("en-IN")}
                    </div>
                    <div className="text-xs text-slate-500">
                      {o.payment_method} • <span className="font-semibold">{o.payment_status}</span>
                    </div>
                  </div>
                </div>

                <div className="space-y-3">
                  {(o.sub_orders || []).map((s) => (
                    <div key={s.id} className="bg-slate-50 p-3.5 rounded-lg flex flex-col md:flex-row md:items-center justify-between gap-3">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2 text-xs">
                          <span className="font-semibold text-slate-800">{s.sub_order_number}</span>
                          <span
                            className={`px-2 py-0.5 rounded font-bold ${
                              s.status === "PLACED"
                                ? "bg-amber-100 text-amber-800"
                                : s.status === "CONFIRMED"
                                ? "bg-blue-100 text-blue-800"
                                : s.status === "DELIVERED"
                                ? "bg-emerald-100 text-emerald-800"
                                : s.status === "CANCELLED"
                                ? "bg-red-100 text-red-700"
                                : "bg-slate-200 text-slate-800"
                            }`}
                          >
                            {s.status}
                          </span>
                        </div>
                        <ul className="text-xs text-slate-600 space-y-0.5">
                          {(s.items || []).map((it) => (
                            <li key={it.id}>
                              • {it.product_snapshot?.title} × {it.quantity} (₹{Number(it.line_total).toLocaleString("en-IN")})
                            </li>
                          ))}
                        </ul>
                      </div>

                      <div className="flex flex-wrap items-center gap-2 text-xs">
                        {(s.status === "PLACED" || s.status === "PENDING_PAYMENT") && (
                          <>
                            <button
                              type="button"
                              onClick={() => transitionSubOrder(s.id, "CONFIRMED")}
                              className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold rounded-lg"
                            >
                              Approve Order
                            </button>
                            <button
                              type="button"
                              onClick={() => transitionSubOrder(s.id, "CANCELLED")}
                              className="px-3 py-1.5 bg-red-600 hover:bg-red-700 text-white font-semibold rounded-lg"
                            >
                              Cancel
                            </button>
                          </>
                        )}
                        {s.status === "CONFIRMED" && (
                          <>
                            <button
                              type="button"
                              onClick={() => transitionSubOrder(s.id, "PACKED")}
                              className="px-3 py-1.5 bg-brand-600 hover:bg-brand-700 text-white font-semibold rounded-lg"
                            >
                              Mark Packed
                            </button>
                            <button
                              type="button"
                              onClick={() => transitionSubOrder(s.id, "CANCELLED")}
                              className="px-3 py-1.5 bg-red-600 hover:bg-red-700 text-white font-semibold rounded-lg"
                            >
                              Cancel
                            </button>
                          </>
                        )}
                        {s.status === "PACKED" && (
                          <>
                            <input
                              type="text"
                              placeholder="Tracking # (optional)"
                              value={tracking[s.id] || ""}
                              onChange={(e) => setTracking({ ...tracking, [s.id]: e.target.value })}
                              className="border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs bg-white"
                            />
                            <button
                              type="button"
                              onClick={() => transitionSubOrder(s.id, "SHIPPED")}
                              className="px-3 py-1.5 bg-slate-900 hover:bg-slate-800 text-white font-semibold rounded-lg"
                            >
                              Ship Order
                            </button>
                          </>
                        )}
                        {(s.status === "SHIPPED" || s.status === "OUT_FOR_DELIVERY") && (
                          <button
                            type="button"
                            onClick={() => transitionSubOrder(s.id, "DELIVERED")}
                            className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold rounded-lg"
                          >
                            Mark Delivered
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">Refunds</h2>
        <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
              <tr>
                <th className="px-4 py-3">SubOrder</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Reason</th>
              </tr>
            </thead>
            <tbody>
              {refunds.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-center text-slate-500">
                    No refunds recorded.
                  </td>
                </tr>
              ) : (
                refunds.map((r) => (
                  <tr key={r.id} className="border-b border-slate-100">
                    <td className="px-4 py-3">{r.sub_order_number}</td>
                    <td className="px-4 py-3">₹{Number(r.amount).toLocaleString("en-IN")}</td>
                    <td className="px-4 py-3">{r.status}</td>
                    <td className="px-4 py-3">{r.reason || "-"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
