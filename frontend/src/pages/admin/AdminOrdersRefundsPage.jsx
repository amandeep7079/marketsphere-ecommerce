import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function AdminOrdersRefundsPage() {
  const [orders, setOrders] = useState([]);
  const [refunds, setRefunds] = useState([]);
  const [tracking, setTracking] = useState({});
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
    try {
      const payload = { status };
      if (status === "SHIPPED") {
        payload.carrier_name = "Standard Express";
        payload.tracking_number = tracking[subId] || `TRK-${Date.now().toString().slice(-6)}`;
      }
      await api.post(`/admin/sub-orders/${subId}/transition/`, payload);
      load();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update order status.");
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold mb-4">Order & Shipping Management</h1>
        {error && <div className="mb-4 p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}
        <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
              <tr>
                <th className="px-4 py-3">Order #</th>
                <th className="px-4 py-3">Payment</th>
                <th className="px-4 py-3">Total</th>
                <th className="px-4 py-3">Fulfillment & Actions</th>
              </tr>
            </thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.id} className="border-b border-slate-100 align-top">
                  <td className="px-4 py-3 font-medium">{o.order_number}</td>
                  <td className="px-4 py-3">{o.payment_method} ({o.payment_status})</td>
                  <td className="px-4 py-3">₹{Number(o.grand_total).toLocaleString("en-IN")}</td>
                  <td className="px-4 py-3 space-y-2">
                    {(o.sub_orders || []).map((s) => (
                      <div key={s.id} className="flex flex-wrap items-center gap-2 text-xs">
                        <span className="font-semibold">{s.sub_order_number}:</span>
                        <span className="px-2 py-0.5 rounded bg-slate-100 font-semibold">{s.status}</span>
                        {s.status === "PLACED" && (
                          <button onClick={() => transitionSubOrder(s.id, "CONFIRMED")} className="px-2 py-1 bg-brand-600 text-white rounded">
                            Confirm
                          </button>
                        )}
                        {s.status === "CONFIRMED" && (
                          <button onClick={() => transitionSubOrder(s.id, "PACKED")} className="px-2 py-1 bg-brand-600 text-white rounded">
                            Pack
                          </button>
                        )}
                        {s.status === "PACKED" && (
                          <>
                            <input
                              type="text"
                              placeholder="Tracking #"
                              value={tracking[s.id] || ""}
                              onChange={(e) => setTracking({ ...tracking, [s.id]: e.target.value })}
                              className="border border-slate-300 rounded px-2 py-1 text-xs"
                            />
                            <button onClick={() => transitionSubOrder(s.id, "SHIPPED")} className="px-2 py-1 bg-slate-900 text-white rounded">
                              Ship
                            </button>
                          </>
                        )}
                        {(s.status === "SHIPPED" || s.status === "OUT_FOR_DELIVERY") && (
                          <button onClick={() => transitionSubOrder(s.id, "DELIVERED")} className="px-2 py-1 bg-emerald-600 text-white rounded">
                            Deliver
                          </button>
                        )}
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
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
              {refunds.map((r) => (
                <tr key={r.id} className="border-b border-slate-100">
                  <td className="px-4 py-3">{r.sub_order_number}</td>
                  <td className="px-4 py-3">₹{Number(r.amount).toLocaleString("en-IN")}</td>
                  <td className="px-4 py-3">{r.status}</td>
                  <td className="px-4 py-3">{r.reason || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
