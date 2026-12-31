import React from "react";
import { Link, Outlet } from "react-router-dom";
import { LayoutDashboard, Package, ShoppingCart, Wallet, ArrowLeft } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function SellerLayout() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen flex bg-slate-100">
      <aside className="w-64 bg-slate-900 text-slate-200 flex flex-col p-4">
        <div className="text-lg font-bold text-white mb-6">Seller Hub</div>
        <nav className="space-y-1 flex-1 text-sm">
          <Link to="/seller" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            <LayoutDashboard className="w-4 h-4" /> Dashboard
          </Link>
          <Link to="/seller/products" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            <Package className="w-4 h-4" /> Products
          </Link>
          <Link to="/seller/orders" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            <ShoppingCart className="w-4 h-4" /> Suborders
          </Link>
          <Link to="/seller/settlements" className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-slate-800">
            <Wallet className="w-4 h-4" /> Settlements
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
