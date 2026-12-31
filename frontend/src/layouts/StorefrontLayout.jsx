import React, { useEffect, useState } from "react";
import { Link, Outlet, useNavigate } from "react-router-dom";
import {
  ShoppingBag,
  Search,
  User,
  ShieldCheck,
  ShoppingCart,
  Heart,
  Package,
  Mail,
  Phone,
  Sparkles,
  Menu,
  X,
} from "lucide-react";
import api from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";

const DEFAULT_SETTINGS = {
  site_name: "MarketSphere",
  tagline: "Smart Online Shopping",
  announcement_text: "Free delivery on orders above ₹499 • Use code WELCOME10 for 10% off!",
  announcement_active: true,
  header_links: [
    { label: "All Products", url: "/products" },
    { label: "Electronics", url: "/c/electronics" },
    { label: "Smartphones", url: "/c/smartphones" },
    { label: "Laptops", url: "/c/laptops" },
    { label: "Fashion", url: "/c/fashion" },
    { label: "Footwear", url: "/c/footwear" },
    { label: "Home & Kitchen", url: "/c/home-kitchen" },
  ],
  footer_about:
    "MarketSphere brings curated electronics, fashion, and home essentials with fast delivery, easy returns, and secure Razorpay & COD payments.",
  footer_columns: [
    {
      title: "Shop",
      links: [
        { label: "All Products", url: "/products" },
        { label: "Electronics", url: "/c/electronics" },
        { label: "Fashion", url: "/c/fashion" },
        { label: "Home & Kitchen", url: "/c/home-kitchen" },
      ],
    },
    {
      title: "Customer Care",
      links: [
        { label: "My Account", url: "/account/profile" },
        { label: "My Orders", url: "/account/orders" },
        { label: "Wishlist", url: "/account/wishlist" },
        { label: "Shopping Cart", url: "/cart" },
      ],
    },
  ],
  support_email: "support@marketsphere.local",
  support_phone: "+91 98765 43210",
  copyright_text: "© 2026 MarketSphere Online Store. All rights reserved.",
};

export default function StorefrontLayout() {
  const { user, logout } = useAuth();
  const { itemCount } = useCart();
  const navigate = useNavigate();

  const [site, setSite] = useState(DEFAULT_SETTINGS);
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    api
      .get("/cms/site-settings/")
      .then((res) => {
        if (res.data) setSite({ ...DEFAULT_SETTINGS, ...res.data });
      })
      .catch(() => {});
  }, []);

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
    <div className="min-h-screen flex flex-col bg-slate-50">
      {/* Top Announcement Bar */}
      {site.announcement_active && site.announcement_text && (
        <div className="bg-slate-950 text-amber-300 text-xs font-medium py-1.5 px-4 text-center flex items-center justify-center gap-2">
          <Sparkles className="w-3.5 h-3.5 text-amber-400 shrink-0" />
          <span>{site.announcement_text}</span>
        </div>
      )}

      {/* Main Header */}
      <header className="bg-gradient-to-r from-brand-900 via-brand-700 to-brand-800 text-white shadow-md sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center gap-4">
          <Link to="/" className="flex items-center gap-2.5 shrink-0 group">
            <div className="bg-accent-500 text-slate-950 p-2 rounded-xl shadow-sm group-hover:scale-105 transition">
              <ShoppingBag className="w-5 h-5" />
            </div>
            <div>
              <div className="text-lg md:text-xl font-extrabold tracking-tight leading-none">{site.site_name}</div>
              {site.tagline && (
                <div className="text-[10px] text-blue-200 font-medium tracking-wide hidden sm:block">
                  {site.tagline}
                </div>
              )}
            </div>
          </Link>

          <form onSubmit={handleSearch} className="flex-1 max-w-2xl relative hidden sm:block">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search for smartphones, laptops, sneakers, brands..."
              className="w-full pl-4 pr-11 py-2.5 rounded-xl bg-white text-slate-900 text-sm shadow-inner focus:outline-none focus:ring-2 focus:ring-accent-500"
            />
            <button
              type="submit"
              aria-label="Search"
              className="absolute right-2 top-1.5 bg-brand-600 hover:bg-brand-700 text-white p-1.5 rounded-lg transition"
            >
              <Search className="w-4 h-4" />
            </button>

            {suggestions.length > 0 && (
              <div className="absolute left-0 right-0 mt-1.5 bg-white text-slate-900 rounded-xl shadow-xl border border-slate-200 overflow-hidden z-40">
                {suggestions.map((s) => (
                  <Link
                    key={s.id}
                    to={`/p/${s.slug}`}
                    onClick={() => setSuggestions([])}
                    className="block px-4 py-2.5 text-sm hover:bg-slate-50 border-b border-slate-100 last:border-0"
                  >
                    <span className="font-medium">{s.title}</span>
                    {s.brand && <span className="text-xs text-slate-400 ml-2">{s.brand}</span>}
                  </Link>
                ))}
              </div>
            )}
          </form>

          <nav className="ml-auto flex items-center gap-3 md:gap-5 text-sm font-medium">
            {user?.role === "CUSTOMER" && (
              <>
                <Link to="/account/wishlist" className="hidden md:flex items-center gap-1.5 hover:text-accent-500 transition">
                  <Heart className="w-4 h-4" /> <span>Wishlist</span>
                </Link>
                <Link to="/account/orders" className="hidden md:flex items-center gap-1.5 hover:text-accent-500 transition">
                  <Package className="w-4 h-4" /> <span>Orders</span>
                </Link>
                <Link to="/cart" className="relative flex items-center gap-1.5 bg-white/10 hover:bg-white/20 px-3 py-1.5 rounded-lg transition">
                  <ShoppingCart className="w-4 h-4 text-accent-500" />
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
              <Link to="/admin" className="flex items-center gap-1 bg-amber-400 text-slate-950 px-3 py-1.5 rounded-lg font-semibold hover:bg-amber-300 transition">
                <ShieldCheck className="w-4 h-4" /> Admin
              </Link>
            )}
            {user ? (
              <div className="flex items-center gap-2.5">
                <Link to="/account/profile" className="hidden lg:inline text-blue-100 hover:text-white underline-offset-2 hover:underline">
                  Hi, {user.full_name}
                </Link>
                <button
                  onClick={logout}
                  className="bg-white/10 hover:bg-white/20 px-3 py-1.5 rounded-lg text-xs font-semibold transition"
                >
                  Logout
                </button>
              </div>
            ) : (
              <Link
                to="/login"
                className="bg-white text-brand-700 px-4 py-2 rounded-lg font-bold hover:bg-blue-50 flex items-center gap-1.5 shadow-sm transition"
              >
                <User className="w-4 h-4" /> Login
              </Link>
            )}

            <button
              type="button"
              aria-label="Toggle navigation menu"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="sm:hidden p-1.5 rounded-lg bg-white/10"
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </nav>
        </div>

        {/* Manageable Secondary Navigation Bar */}
        <div className={`bg-brand-900/60 border-t border-white/10 ${mobileMenuOpen ? "block" : "hidden sm:block"}`}>
          <div className="max-w-7xl mx-auto px-4 py-2 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs md:text-sm font-medium text-blue-100">
            {(site.header_links || []).map((item, idx) => (
              <Link
                key={`${item.url}-${idx}`}
                to={item.url}
                onClick={() => setMobileMenuOpen(false)}
                className="hover:text-accent-500 transition whitespace-nowrap"
              >
                {item.label}
              </Link>
            ))}
          </div>
        </div>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      {/* Attractive Multi-Column Manageable Footer */}
      <footer className="bg-slate-950 text-slate-300 mt-16 border-t border-slate-800">
        <div className="max-w-7xl mx-auto px-4 py-12 grid grid-cols-1 md:grid-cols-4 gap-8">
          <div className="space-y-3 md:col-span-2">
            <div className="flex items-center gap-2 text-white text-xl font-bold">
              <ShoppingBag className="w-6 h-6 text-accent-500" />
              <span>{site.site_name}</span>
            </div>
            <p className="text-sm text-slate-400 leading-relaxed max-w-md">{site.footer_about}</p>
            <div className="pt-2 space-y-1.5 text-xs text-slate-400">
              {site.support_email && (
                <div className="flex items-center gap-2">
                  <Mail className="w-3.5 h-3.5 text-accent-500" /> {site.support_email}
                </div>
              )}
              {site.support_phone && (
                <div className="flex items-center gap-2">
                  <Phone className="w-3.5 h-3.5 text-accent-500" /> {site.support_phone}
                </div>
              )}
            </div>
          </div>

          {(site.footer_columns || []).map((col, idx) => (
            <div key={idx} className="space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-white">{col.title}</h3>
              <ul className="space-y-2 text-sm">
                {(col.links || []).map((lnk, lIdx) => (
                  <li key={lIdx}>
                    <Link to={lnk.url} className="text-slate-400 hover:text-white transition">
                      {lnk.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="border-t border-slate-800/80 bg-black/30">
          <div className="max-w-7xl mx-auto px-4 py-4 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400">
            <span>{site.copyright_text}</span>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 font-semibold">UPI</span>
              <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 font-semibold">Cards</span>
              <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 font-semibold">Razorpay</span>
              <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-200 font-semibold">COD</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
