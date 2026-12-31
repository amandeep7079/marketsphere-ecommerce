import React from "react";
import { Link, useNavigate } from "react-router-dom";
import { Heart, Star } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useWishlist } from "../context/WishlistContext";

export default function ProductCard({ product }) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { isWishlisted, toggleWishlist } = useWishlist();

  const price = Number(product.min_price || 0);
  const mrp = Number(product.mrp || 0);
  const discount = mrp > price && mrp > 0 ? Math.round(((mrp - price) / mrp) * 100) : 0;
  const wishlisted = product.id ? isWishlisted(product.id) : false;

  const handleWishlist = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!user) {
      navigate("/login");
      return;
    }
    if (product.id) {
      await toggleWishlist(product.id);
    }
  };

  return (
    <Link
      to={`/p/${product.slug}`}
      className="group bg-white rounded-xl border border-slate-200 overflow-hidden hover:shadow-md transition flex flex-col relative"
    >
      <div className="aspect-square bg-slate-100 relative overflow-hidden">
        {product.primary_image ? (
          <img
            src={product.primary_image}
            alt={product.title}
            className="w-full h-full object-cover group-hover:scale-105 transition duration-300"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-slate-400 text-xs">
            No Image
          </div>
        )}

        {product.id && (
          <button
            type="button"
            aria-label={wishlisted ? "Remove from wishlist" : "Add to wishlist"}
            onClick={handleWishlist}
            className={`absolute top-2 right-2 p-2 rounded-full shadow-sm transition ${wishlisted
                ? "bg-red-50 text-red-600 hover:bg-red-100"
                : "bg-white/90 text-slate-500 hover:text-red-600 hover:bg-white"
              }`}
          >
            <Heart className={`w-4 h-4 ${wishlisted ? "fill-current" : ""}`} />
          </button>
        )}

        {!product.in_stock && (
          <span className="absolute top-2 left-2 bg-slate-900/80 text-white text-[11px] font-semibold px-2 py-0.5 rounded">
            Out of Stock
          </span>
        )}
      </div>

      <div className="p-4 flex-1 flex flex-col">
        {product.brand && (
          <span className="text-[11px] uppercase tracking-wide text-slate-400 font-semibold">
            {product.brand}
          </span>
        )}
        <h3 className="text-sm font-semibold text-slate-900 line-clamp-2 mt-0.5 group-hover:text-brand-600">
          {product.title}
        </h3>

        <div className="mt-2 flex items-center gap-2">
          <span className="inline-flex items-center gap-1 bg-emerald-600 text-white text-xs font-semibold px-1.5 py-0.5 rounded">
            {Number(product.avg_rating || 0).toFixed(1)}
            <Star className="w-3 h-3 fill-current" />
          </span>
          <span className="text-xs text-slate-500">({product.review_count})</span>
        </div>

        <div className="mt-auto pt-3 flex items-baseline gap-2 flex-wrap">
          <span className="text-base font-bold text-slate-900">
            ₹{price.toLocaleString("en-IN")}
          </span>
          {discount > 0 && (
            <>
              <span className="text-xs text-slate-400 line-through">
                ₹{mrp.toLocaleString("en-IN")}
              </span>
              <span className="text-xs font-semibold text-emerald-600">{discount}% off</span>
            </>
          )}
        </div>
      </div>
    </Link>
  );
}
