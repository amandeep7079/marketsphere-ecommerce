import React, { useEffect, useState } from "react";
import api from "../../api/client";

export default function SellerSettlementsPage() {
  const [data, setData] = useState({ current_balance: "0.00", settlements: [], ledger: [] });

  useEffect(() => {
    api.get("/seller/settlements/").then((res) => setData(res.data)).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Commission & Settlement Reports</h1>

      <div className="bg-white p-6 rounded-xl border border-slate-200">
        <div className="text-xs text-slate-500">Current Ledger Balance</div>
        <div className="text-3xl font-bold mt-1">₹{Number(data.current_balance).toLocaleString("en-IN")}</div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <h2 className="font-semibold px-4 py-3 border-b border-slate-200">Transaction Ledger</h2>
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-2">SubOrder</th>
              <th className="px-4 py-2">Type</th>
              <th className="px-4 py-2">Amount</th>
              <th className="px-4 py-2">Balance After</th>
            </tr>
          </thead>
          <tbody>
            {data.ledger.map((l) => (
              <tr key={l.id} className="border-b border-slate-100">
                <td className="px-4 py-2">{l.sub_order_number || "-"}</td>
                <td className="px-4 py-2">{l.entry_type}</td>
                <td className="px-4 py-2">₹{Number(l.amount).toLocaleString("en-IN")}</td>
                <td className="px-4 py-2">₹{Number(l.balance_after).toLocaleString("en-IN")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
