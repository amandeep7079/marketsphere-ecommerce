import React from "react";
import { Link, Outlet } from "react-router-dom";
import { ShieldCheck, Users, PackageCheck, FileText, ArrowLeft } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function AdminLayout() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen flex bg-slate-100">
      <aside className="w-64 bg-slate-950 text-slate-200 flex flex-col p-4">
        <div className="text-lg font-bold text-white mb-6 flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-accent-500" /> Admin Console
        </div>
        <nav className="space-y-1 flex-1 text-sm">
          <Link to="/admin" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            Dashboard
          </Link>
          <Link to="/admin/sellers" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            <Users className="w-4 h-4" /> Seller KYC
          </Link>
          <Link to="/admin/categories" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            <PackageCheck className="w-4 h-4" /> Categories
          </Link>
          <Link to="/admin/products" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            <PackageCheck className="w-4 h-4" /> Products
          </Link>
          <Link to="/admin/orders" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            Orders & Refunds
          </Link>
          <Link to="/admin/coupons" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            Coupons
          </Link>
          <Link to="/admin/banners" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            Homepage Banners
          </Link>
          <Link to="/admin/site-settings" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            Header & Footer
          </Link>
          <Link to="/admin/commissions" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            Commissions
          </Link>
          <Link to="/admin/audit-logs" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            <FileText className="w-4 h-4" /> Audit Logs
          </Link>
        </nav>
        <div className="pt-4 border-t border-slate-800 space-y-2 text-xs">
          <div className="text-slate-400 truncate">{user?.email}</div>
          <div className="flex items-center justify-between">
            <Link to="/" className="text-brand-50 hover:underline flex items-center gap-1">
              <ArrowLeft className="w-3 h-3" /> Storefront
            </Link>
            <button onClick={logout} className="text-red-400 hover:underline">Logout</button>
          </div>
        </div>
      </aside>
      <main className="flex-1 p-6">
        <Outlet />
      </main>
    </div>
  );
}
