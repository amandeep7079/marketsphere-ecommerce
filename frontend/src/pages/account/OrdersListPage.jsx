import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Package } from "lucide-react";
import api from "../../api/client";

export default function OrdersListPage() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/orders/")
      .then((res) => setOrders(res.data.results || res.data || []))
      .catch(() => setOrders([]))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="max-w-5xl mx-auto px-4 py-12 text-slate-500">Loading orders...</div>;

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 space-y-6">
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <Package className="w-6 h-6 text-brand-600" /> My Orders
      </h1>

      {orders.length === 0 ? (
        <div className="bg-white p-12 rounded-xl border border-slate-200 text-center">
          <p className="text-slate-600 mb-4">You have not placed any orders yet.</p>
          <Link to="/products" className="text-brand-600 font-semibold hover:underline">
            Start Shopping →
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((o) => (
            <Link
              key={o.id}
              to={`/account/orders/${o.order_number}`}
              className="block bg-white p-5 rounded-xl border border-slate-200 hover:border-brand-600 transition"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-bold text-slate-900">{o.order_number}</div>
                  <div className="text-xs text-slate-500">
                    {o.sub_orders?.length || 0} seller shipment(s) • {o.payment_method} ({o.payment_status})
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-bold">₹{Number(o.grand_total).toLocaleString("en-IN")}</div>
                  <span className="text-xs text-brand-600 font-semibold">View Details & Track →</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
