import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Package, RefreshCw } from "lucide-react";
import api from "../../api/client";

const STATUS_LABELS = {
  PENDING_PAYMENT: { text: "Pending Payment", cls: "bg-amber-100 text-amber-800" },
  PLACED: { text: "Pending Approval", cls: "bg-amber-100 text-amber-800" },
  CONFIRMED: { text: "Approved", cls: "bg-blue-100 text-blue-800" },
  PACKED: { text: "Packed", cls: "bg-indigo-100 text-indigo-800" },
  SHIPPED: { text: "Shipped", cls: "bg-purple-100 text-purple-800" },
  OUT_FOR_DELIVERY: { text: "Out for Delivery", cls: "bg-purple-100 text-purple-800" },
  DELIVERED: { text: "Delivered", cls: "bg-emerald-100 text-emerald-800" },
  CANCELLED: { text: "Cancelled", cls: "bg-red-100 text-red-700" },
  RETURN_REQUESTED: { text: "Return Requested", cls: "bg-orange-100 text-orange-800" },
  RETURNED: { text: "Returned", cls: "bg-slate-200 text-slate-700" },
};

export default function OrdersListPage() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    api
      .get("/orders/")
      .then((res) => setOrders(res.data.results || res.data || []))
      .catch(() => setOrders([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  if (loading && orders.length === 0) {
    return <div className="max-w-5xl mx-auto px-4 py-12 text-slate-500">Loading orders...</div>;
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Package className="w-6 h-6 text-brand-600" /> My Orders
        </h1>
        <button
          type="button"
          onClick={load}
          className="inline-flex items-center gap-1.5 text-xs font-semibold border border-slate-300 bg-white px-3 py-1.5 rounded-lg hover:bg-slate-50"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </button>
      </div>

      {orders.length === 0 ? (
        <div className="bg-white p-12 rounded-xl border border-slate-200 text-center">
          <p className="text-slate-600 mb-4">You have not placed any orders yet.</p>
          <Link to="/products" className="text-brand-600 font-semibold hover:underline">
            Start Shopping →
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((o) => {
            const firstSub = o.sub_orders?.[0];
            const badge = STATUS_LABELS[firstSub?.status] || {
              text: firstSub?.status || "Placed",
              cls: "bg-slate-100 text-slate-700",
            };
            const allItems = (o.sub_orders || []).flatMap((s) => s.items || []);

            return (
              <Link
                key={o.id}
                to={`/account/orders/${o.order_number}`}
                className="block bg-white p-5 rounded-xl border border-slate-200 hover:border-brand-600 transition"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span className="font-bold text-slate-900">{o.order_number}</span>
                      <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full ${badge.cls}`}>
                        {badge.text}
                      </span>
                    </div>
                    <div className="text-xs text-slate-600">
                      {allItems.map((it) => `${it.product_snapshot?.title} × ${it.quantity}`).join(", ")}
                    </div>
                    <div className="text-xs text-slate-400">
                      Payment: {o.payment_method} ({o.payment_status})
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="font-bold text-lg">₹{Number(o.grand_total).toLocaleString("en-IN")}</div>
                    <span className="text-xs text-brand-600 font-semibold">Track & Details →</span>
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
