import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CheckCircle2, FileText, Package, RefreshCw, Truck } from "lucide-react";
import api from "../../api/client";

const TRACK_STEPS = [
  { key: "PLACED", label: "Placed" },
  { key: "CONFIRMED", label: "Approved" },
  { key: "PACKED", label: "Packed" },
  { key: "SHIPPED", label: "Shipped" },
  { key: "DELIVERED", label: "Delivered" },
];

const STATUS_INDEX = {
  PENDING_PAYMENT: 0,
  PLACED: 0,
  CONFIRMED: 1,
  PACKED: 2,
  SHIPPED: 3,
  OUT_FOR_DELIVERY: 3,
  DELIVERED: 4,
};

export default function OrderConfirmationPage() {
  const { orderNumber } = useParams();
  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState("");

  const load = () => {
    api
      .get(`/orders/${orderNumber}/`)
      .then((res) => setOrder(res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
    const timer = setInterval(load, 10000);
    return () => clearInterval(timer);
  }, [orderNumber]);

  const handleCancel = async (subId) => {
    setMsg("");
    try {
      await api.post(`/sub-orders/${subId}/cancel/`);
      setMsg("Order cancelled and inventory restored.");
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "Unable to cancel order.");
    }
  };

  const handleReturn = async (subId) => {
    setMsg("");
    try {
      await api.post(`/sub-orders/${subId}/returns/`, { reason: "Customer requested return" });
      setMsg("Return request submitted.");
      load();
    } catch (err) {
      setMsg(err.response?.data?.detail || "Unable to request return.");
    }
  };

  const handleDownloadInvoice = async () => {
    const { data } = await api.get(`/orders/${orderNumber}/invoice/`);
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${data.invoice_number}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <div className="max-w-4xl mx-auto px-4 py-12 text-slate-500">Loading order...</div>;
  if (!order) return <div className="max-w-4xl mx-auto px-4 py-12 text-red-600">Order not found.</div>;

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 space-y-6">
      <div className="bg-white p-6 rounded-xl border border-slate-200 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <CheckCircle2 className="w-10 h-10 text-emerald-600 shrink-0" />
          <div>
            <h1 className="text-2xl font-bold">Order {order.order_number}</h1>
            <p className="text-sm text-slate-600">
              Payment Method: <strong>{order.payment_method}</strong> • Payment Status:{" "}
              <strong>{order.payment_status}</strong> • Total:{" "}
              <strong>₹{Number(order.grand_total).toLocaleString("en-IN")}</strong>
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={load}
            className="inline-flex items-center gap-1.5 border border-slate-300 px-3 py-2 rounded-lg text-xs font-semibold hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh Status
          </button>
          <button
            type="button"
            onClick={handleDownloadInvoice}
            className="inline-flex items-center gap-1.5 border border-slate-300 px-3 py-2 rounded-lg text-xs font-semibold hover:bg-slate-50"
          >
            <FileText className="w-4 h-4" /> Download Invoice
          </button>
        </div>
      </div>

      {msg && <div className="p-3 rounded-lg bg-blue-50 text-blue-700 text-sm">{msg}</div>}

      <div className="space-y-4">
        {order.sub_orders.map((sub) => {
          const stepIdx = STATUS_INDEX[sub.status] ?? -1;
          const shipment = sub.shipments?.[0];

          return (
            <div key={sub.id} className="bg-white p-5 rounded-xl border border-slate-200 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3 text-sm">
                <span className="font-semibold flex items-center gap-1.5">
                  <Package className="w-4 h-4 text-brand-600" /> {sub.sub_order_number}
                </span>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-slate-100 text-slate-800">
                    {sub.status === "PLACED" ? "PENDING APPROVAL" : sub.status}
                  </span>
                  {(sub.status === "PLACED" || sub.status === "CONFIRMED") && (
                    <button
                      type="button"
                      onClick={() => handleCancel(sub.id)}
                      className="text-xs font-semibold text-red-600 hover:underline"
                    >
                      Cancel
                    </button>
                  )}
                  {sub.status === "DELIVERED" && (
                    <button
                      type="button"
                      onClick={() => handleReturn(sub.id)}
                      className="text-xs font-semibold text-brand-600 hover:underline"
                    >
                      Request Return
                    </button>
                  )}
                </div>
              </div>

              {/* Order Tracking Timeline */}
              {stepIdx >= 0 && (
                <div className="grid grid-cols-5 gap-2 text-center pt-1">
                  {TRACK_STEPS.map((st, idx) => {
                    const done = idx <= stepIdx;
                    return (
                      <div key={st.key} className="space-y-1">
                        <div className={`h-2 rounded-full ${done ? "bg-emerald-500" : "bg-slate-200"}`} />
                        <div className={`text-[11px] font-semibold ${done ? "text-emerald-700" : "text-slate-400"}`}>
                          {st.label}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Shipment Tracking Info */}
              {shipment && (
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-xs text-blue-900 flex items-center gap-2">
                  <Truck className="w-4 h-4 text-brand-600 shrink-0" />
                  <span>
                    Shipped via <strong>{shipment.carrier_name}</strong> • Tracking #:{" "}
                    <strong className="font-mono">{shipment.tracking_number}</strong>
                  </span>
                </div>
              )}

              <ul className="space-y-2 text-sm">
                {sub.items.map((item) => (
                  <li key={item.id} className="flex justify-between">
                    <span>
                      {item.product_snapshot?.title} × {item.quantity}
                    </span>
                    <span className="font-medium">₹{Number(item.line_total).toLocaleString("en-IN")}</span>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>

      <Link to="/account/orders" className="inline-block text-sm font-semibold text-brand-600 hover:underline">
        ← Back to My Orders
      </Link>
    </div>
  );
}
