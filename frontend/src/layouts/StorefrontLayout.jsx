import React, { useEffect, useState } from "react";
import { Link, Outlet, useNavigate } from "react-router-dom";
import { ShoppingBag, Search, User, Store, ShieldCheck, ShoppingCart, Heart, Package } from "lucide-react";
import api from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";

export default function StorefrontLayout() {
  const { user, logout } = useAuth();
  const { itemCount } = useCart();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState([]);

  useEffect(() => {
    const q = query.trim();
    if (q.length < 2) {
      setSuggestions([]);
      return;
    }
    const timer = setTimeout(() => {
      api
        .get("/products/suggestions/", { params: { q } })
        .then((res) => setSuggestions(res.data || []))
        .catch(() => setSuggestions([]));
    }, 250);
    return () => clearTimeout(timer);
  }, [query]);

  const handleSearch = (e) => {
    e.preventDefault();
    setSuggestions([]);
    navigate(query.trim() ? `/products?search=${encodeURIComponent(query.trim())}` : "/products");
  };

  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-brand-700 text-white shadow-sm sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center gap-4">
          <Link to="/" className="text-xl font-bold tracking-tight flex items-center gap-2 shrink-0">
            <ShoppingBag className="w-6 h-6 text-accent-500" />
            <span>MarketSphere</span>
          </Link>

          <form onSubmit={handleSearch} className="flex-1 max-w-2xl relative hidden sm:block">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search products, brands, or SKUs..."
              className="w-full pl-4 pr-10 py-2 rounded-lg text-slate-900 text-sm focus:outline-none focus:ring-2 focus:ring-accent-500"
            />
            <button type="submit" aria-label="Search" className="absolute right-3 top-2.5 text-slate-500 hover:text-slate-800">
              <Search className="w-4 h-4" />
            </button>

            {suggestions.length > 0 && (
              <div className="absolute left-0 right-0 mt-1 bg-white text-slate-900 rounded-lg shadow-lg border border-slate-200 overflow-hidden z-40">
                {suggestions.map((s) => (
                  <Link
                    key={s.id}
                    to={`/p/${s.slug}`}
                    onClick={() => setSuggestions([])}
                    className="block px-4 py-2 text-sm hover:bg-slate-50 border-b border-slate-100 last:border-0"
                  >
                    <span className="font-medium">{s.title}</span>
                    {s.brand && <span className="text-xs text-slate-400 ml-2">{s.brand}</span>}
                  </Link>
                ))}
              </div>
            )}
          </form>

          <nav className="ml-auto flex items-center gap-4 text-sm font-medium">
            <Link to="/products" className="hover:text-accent-500">
              Products
            </Link>
            {user?.role === "CUSTOMER" && (
              <>
                <Link to="/account/wishlist" className="hidden md:flex items-center gap-1 hover:text-accent-500">
                  <Heart className="w-4 h-4" /> Wishlist
                </Link>
                <Link to="/account/orders" className="hidden md:flex items-center gap-1 hover:text-accent-500">
                  <Package className="w-4 h-4" /> Orders
                </Link>
                <Link to="/cart" className="relative flex items-center gap-1 hover:text-accent-500">
                  <ShoppingCart className="w-4 h-4" />
                  <span>Cart</span>
                  {itemCount > 0 && (
                    <span className="bg-accent-500 text-slate-950 text-[10px] font-bold px-1.5 py-0.5 rounded-full">
                      {itemCount}
                    </span>
                  )}
                </Link>
              </>
            )}
            {user?.role === "ADMIN" && (
              <Link to="/admin" className="flex items-center gap-1 hover:text-accent-500">
                <ShieldCheck className="w-4 h-4" /> Admin
              </Link>
            )}
            {user ? (
              <div className="flex items-center gap-3">
                <Link to="/account/profile" className="hidden lg:inline text-brand-50 hover:text-white underline-offset-2 hover:underline">
                  Hi, {user.full_name}
                </Link>
                <button
                  onClick={logout}
                  className="bg-white/10 hover:bg-white/20 px-3 py-1.5 rounded-md transition"
                >
                  Logout
                </button>
              </div>
            ) : (
              <Link
                to="/login"
                className="bg-white text-brand-700 px-4 py-1.5 rounded-md font-semibold hover:bg-brand-50 flex items-center gap-1"
              >
                <User className="w-4 h-4" /> Login
              </Link>
            )}
          </nav>
        </div>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="bg-slate-900 text-slate-400 text-xs py-6 mt-12">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row justify-between gap-2">
          <span>MarketSphere Online Store</span>
          <span>Secure Payments • Easy Returns • Fast Delivery</span>
        </div>
      </footer>
    </div>
  );
}
