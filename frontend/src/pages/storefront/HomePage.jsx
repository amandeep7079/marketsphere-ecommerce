import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, Sparkles, TrendingUp, Award } from "lucide-react";
import api from "../../api/client";
import ProductCard from "../../components/ProductCard";

const FALLBACK_BANNERS = [
  {
    id: "b1",
    title: "Big Marketplace Tech & Lifestyle Sale",
    subtitle: "Up to 45% off on Flagship Smartphones, Laptops & Audio. Extra 10% off with WELCOME10.",
    image_url: "/banners/banner-1.jpg",
    cta_text: "Shop Now",
    cta_link: "/products",
  },
  {
    id: "b2",
    title: "Fresh Streetwear, Sneakers & Luxury Watches",
    subtitle: "Discover Nike Air Jordans, tailored cotton shirts, and Swiss-inspired timepieces.",
    image_url: "/banners/banner-2.jpg",
    cta_text: "Explore Fashion",
    cta_link: "/c/fashion",
  },
  {
    id: "b3",
    title: "Upgrade Your Workspace & Smart Home",
    subtitle: "Dual-screen laptops, Alexa smart speakers, and insulated daily essentials.",
    image_url: "/banners/banner-3.jpg",
    cta_text: "Browse Electronics",
    cta_link: "/c/electronics",
  },
];

export default function HomePage() {
  const [banners, setBanners] = useState(FALLBACK_BANNERS);
  const [slide, setSlide] = useState(0);
  const [categories, setCategories] = useState([]);
  const [featured, setFeatured] = useState([]);
  const [trending, setTrending] = useState([]);

  useEffect(() => {
    api
      .get("/cms/banners/")
      .then((res) => {
        if (res.data?.length) setBanners(res.data);
      })
      .catch(() => {});

    api.get("/categories/").then((res) => setCategories(res.data || [])).catch(() => {});
    api.get("/products/?ordering=-avg_rating&page_size=4").then((res) => setFeatured(res.data.results || [])).catch(() => {});
    api.get("/products/?ordering=-created_at&page_size=4").then((res) => setTrending(res.data.results || [])).catch(() => {});
  }, []);

  useEffect(() => {
    if (banners.length <= 1) return;
    const timer = setInterval(() => {
      setSlide((s) => (s + 1) % banners.length);
    }, 4500);
    return () => clearInterval(timer);
  }, [banners.length]);

  const activeIndex = slide % banners.length;
  const currentBanner = banners[activeIndex] || FALLBACK_BANNERS[0];

  return (
    <div className="max-w-7xl mx-auto px-4 py-6 space-y-10">
      {/* Category Quick Strip */}
      {categories.length > 0 && (
        <section className="bg-white rounded-xl border border-slate-200 px-4 py-3 flex items-center gap-6 overflow-x-auto text-sm font-medium">
          <Link to="/products" className="text-brand-600 font-semibold shrink-0 hover:underline">
            All Products
          </Link>
          {categories.map((c) => (
            <Link key={c.id} to={`/c/${c.slug}`} className="text-slate-700 hover:text-brand-600 shrink-0">
              {c.name}
            </Link>
          ))}
        </section>
      )}

      {/* Promotional Image Slider */}
      <section className="relative rounded-2xl overflow-hidden shadow-lg bg-slate-900 min-h-[280px] md:min-h-[380px] flex items-center">
        {currentBanner.image_url && (
          <img
            src={currentBanner.image_url}
            alt={currentBanner.title}
            className="absolute inset-0 w-full h-full object-cover object-center transition-opacity duration-500"
          />
        )}
        <div className="absolute inset-0 bg-gradient-to-r from-slate-950/90 via-slate-900/65 to-transparent" />

        <div className="relative z-10 p-8 md:p-14 max-w-xl text-white">
          <span className="inline-block text-xs font-bold uppercase tracking-wider bg-accent-500 text-slate-950 px-2.5 py-1 rounded mb-3">
            Featured Offer
          </span>
          <h1 className="text-3xl md:text-4xl font-bold mb-3 leading-tight">{currentBanner.title}</h1>
          <p className="text-slate-200 text-sm md:text-base mb-6">{currentBanner.subtitle}</p>
          <Link
            to={currentBanner.cta_link || "/products"}
            className="inline-block bg-accent-500 hover:bg-accent-600 text-slate-950 font-bold px-6 py-3 rounded-lg transition shadow"
          >
            {currentBanner.cta_text || "Shop Now"}
          </Link>
        </div>

        {banners.length > 1 && (
          <>
            <div className="absolute bottom-4 left-1/2 -translate-x-1/2 z-10 flex items-center gap-2">
              {banners.map((b, idx) => (
                <button
                  key={b.id || idx}
                  type="button"
                  aria-label={`Slide ${idx + 1}`}
                  onClick={() => setSlide(idx)}
                  className={`h-2 rounded-full transition-all ${
                    idx === activeIndex ? "w-6 bg-accent-500" : "w-2 bg-white/50 hover:bg-white/80"
                  }`}
                />
              ))}
            </div>

            <div className="absolute bottom-4 right-4 z-10 flex items-center gap-2 text-white">
              <button
                type="button"
                aria-label="Previous banner"
                onClick={() => setSlide((s) => (s - 1 + banners.length) % banners.length)}
                className="p-2 rounded-full bg-black/40 hover:bg-black/60 backdrop-blur-sm transition"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                type="button"
                aria-label="Next banner"
                onClick={() => setSlide((s) => (s + 1) % banners.length)}
                className="p-2 rounded-full bg-black/40 hover:bg-black/60 backdrop-blur-sm transition"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </>
        )}
      </section>

      {/* Featured / Top-Rated Products */}
      {featured.length > 0 && (
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold flex items-center gap-2">
              <Award className="w-5 h-5 text-accent-500" /> Best-Selling & Top Rated
            </h2>
            <Link to="/products?ordering=-avg_rating" className="text-sm font-semibold text-brand-600 hover:underline">
              View All →
            </Link>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {featured.map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>
        </section>
      )}

      {/* Trending / New Arrivals */}
      {trending.length > 0 && (
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-brand-600" /> Trending New Arrivals
            </h2>
            <Link to="/products" className="text-sm font-semibold text-brand-600 hover:underline">
              View All →
            </Link>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {trending.map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>
        </section>
      )}

      {/* Value Props */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white p-6 rounded-xl border border-slate-200">
          <h3 className="font-semibold text-lg mb-1">Fast & Free Delivery</h3>
          <p className="text-sm text-slate-600">
            Free shipping on orders above ₹499 with real-time order tracking.
          </p>
        </div>
        <div className="bg-white p-6 rounded-xl border border-slate-200">
          <h3 className="font-semibold text-lg mb-1">Secure Payments</h3>
          <p className="text-sm text-slate-600">
            Pay safely with UPI, Cards, Netbanking via Razorpay, or Cash on Delivery.
          </p>
        </div>
        <div className="bg-white p-6 rounded-xl border border-slate-200">
          <h3 className="font-semibold text-lg mb-1 flex items-center gap-1.5">
            <Sparkles className="w-4 h-4 text-brand-600" /> Easy Returns
          </h3>
          <p className="text-sm text-slate-600">
            Hassle-free cancellations and returns right from your Orders page.
          </p>
        </div>
      </section>
    </div>
  );
}
