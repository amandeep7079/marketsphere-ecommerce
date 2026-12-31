import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function AdminDashboardPage() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/admin/dashboard/")
      .then((res) => setStats(res.data))
      .catch(() => setError("Unable to load marketplace analytics."));
  }, []);

  if (error) return <div className="p-4 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>;
  if (!stats) return <div className="text-slate-500">Loading analytics...</div>;

  const cards = [
    { label: "Gross Merchandise Value", value: `₹${Number(stats.gmv).toLocaleString("en-IN")}` },
    { label: "Commission Revenue", value: `₹${Number(stats.commission_revenue).toLocaleString("en-IN")}` },
    { label: "Total Orders", value: stats.total_orders },
    { label: "Customers", value: stats.total_customers },
    { label: "Approved Sellers", value: stats.approved_sellers },
    { label: "Pending Seller KYC", value: stats.pending_sellers },
    { label: "Pending Product Approvals", value: stats.pending_products },
    { label: "Total Refunds", value: `₹${Number(stats.total_refunds).toLocaleString("en-IN")}` },
  ];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Marketplace Analytics</h1>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((c) => (
          <div key={c.label} className="bg-white p-5 rounded-xl border border-slate-200">
            <div className="text-xs text-slate-500">{c.label}</div>
            <div className="text-2xl font-bold mt-1">{c.value}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
