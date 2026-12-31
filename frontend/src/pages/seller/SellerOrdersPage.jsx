import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function SellerOrdersPage() {
  const [subOrders, setSubOrders] = useState([]);
  const [returns, setReturns] = useState([]);
  const [tracking, setTracking] = useState({});
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [oRes, rRes] = await Promise.all([api.get("/seller/sub-orders/"), api.get("/seller/returns/")]);
      setSubOrders(oRes.data.results || oRes.data || []);
      setReturns(rRes.data.results || rRes.data || []);
    } catch {
      setError("Unable to load seller orders.");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const transition = async (id, status) => {
    setError("");
    try {
      const payload = { status };
      if (status === "SHIPPED") {
        const info = tracking[id] || {};
        payload.carrier_name = info.carrier_name || "Delhivery";
        payload.tracking_number = info.tracking_number || "";
      }
      await api.post(`/seller/sub-orders/${id}/transition/`, payload);
      load();
    } catch (err) {
      setError(err.response?.data?.detail || "Transition failed.");
    }
  };

  const reviewReturn = async (id, status) => {
    await api.post(`/seller/returns/${id}/review/`, { status });
    load();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Seller Suborders & Shipping</h1>
      {error && <div className="p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">SubOrder</th>
              <th className="px-4 py-3">Total</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {subOrders.map((s) => (
              <tr key={s.id} className="border-b border-slate-100">
                <td className="px-4 py-3 font-medium">{s.sub_order_number}</td>
                <td className="px-4 py-3">₹{Number(s.subtotal).toLocaleString("en-IN")}</td>
                <td className="px-4 py-3">{s.status}</td>
                <td className="px-4 py-3 flex flex-wrap gap-2 items-center">
                  {s.status === "PLACED" && (
                    <button onClick={() => transition(s.id, "CONFIRMED")} className="px-2.5 py-1 bg-brand-600 text-white rounded text-xs">
                      Confirm
                    </button>
                  )}
                  {s.status === "CONFIRMED" && (
                    <button onClick={() => transition(s.id, "PACKED")} className="px-2.5 py-1 bg-brand-600 text-white rounded text-xs">
                      Pack
                    </button>
                  )}
                  {s.status === "PACKED" && (
                    <>
                      <input
                        type="text"
                        placeholder="Tracking #"
                        value={tracking[s.id]?.tracking_number || ""}
                        onChange={(e) =>
                          setTracking({ ...tracking, [s.id]: { ...tracking[s.id], tracking_number: e.target.value } })
                        }
                        className="border border-slate-300 rounded px-2 py-1 text-xs"
                      />
                      <button onClick={() => transition(s.id, "SHIPPED")} className="px-2.5 py-1 bg-slate-900 text-white rounded text-xs">
                        Ship
                      </button>
                    </>
                  )}
                  {(s.status === "SHIPPED" || s.status === "OUT_FOR_DELIVERY") && (
                    <button onClick={() => transition(s.id, "DELIVERED")} className="px-2.5 py-1 bg-emerald-600 text-white rounded text-xs">
                      Mark Delivered
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 className="text-xl font-bold">Return Requests</h2>
      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">SubOrder</th>
              <th className="px-4 py-3">Reason</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {returns.map((r) => (
              <tr key={r.id} className="border-b border-slate-100">
                <td className="px-4 py-3">{r.sub_order_number}</td>
                <td className="px-4 py-3">{r.reason}</td>
                <td className="px-4 py-3">{r.status}</td>
                <td className="px-4 py-3 flex gap-2">
                  {r.status === "REQUESTED" && (
                    <>
                      <button onClick={() => reviewReturn(r.id, "APPROVED")} className="px-2.5 py-1 bg-emerald-600 text-white rounded text-xs">
                        Approve
                      </button>
                      <button onClick={() => reviewReturn(r.id, "REJECTED")} className="px-2.5 py-1 bg-red-600 text-white rounded text-xs">
                        Reject
                      </button>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
