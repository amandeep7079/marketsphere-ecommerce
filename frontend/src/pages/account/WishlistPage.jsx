import React, { useEffect } from "react";
import { Link } from "react-router-dom";
import { Heart, Trash2 } from "lucide-react";
import { useWishlist } from "../../context/WishlistContext";

export default function WishlistPage() {
  const { wishlistItems, removeFromWishlist, refreshWishlist } = useWishlist();

  useEffect(() => {
    refreshWishlist();
  }, []);

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 space-y-6">
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <Heart className="w-6 h-6 text-red-500 fill-current" /> My Wishlist ({wishlistItems.length})
      </h1>

      {wishlistItems.length === 0 ? (
        <div className="bg-white p-12 rounded-xl border border-slate-200 text-center">
          <p className="text-slate-600 mb-4">Your wishlist is empty. Tap the heart icon on any product to save it here.</p>
          <Link to="/products" className="text-brand-600 font-semibold hover:underline">
            Explore Products →
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
          {wishlistItems.map((p) => (
            <div key={p.id} className="bg-white rounded-xl border border-slate-200 overflow-hidden flex flex-col">
              <Link to={`/p/${p.slug}`} className="aspect-square bg-slate-100 overflow-hidden">
                {p.primary_image ? (
                  <img src={p.primary_image} alt={p.title} className="w-full h-full object-cover" />
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-xs text-slate-400">No Image</div>
                )}
              </Link>
              <div className="p-4 flex-1 flex flex-col">
                <Link to={`/p/${p.slug}`} className="font-semibold text-slate-900 hover:text-brand-600 line-clamp-2">
                  {p.title}
                </Link>
                <p className="text-sm font-bold mt-2">₹{Number(p.min_price || 0).toLocaleString("en-IN")}</p>
                <div className="mt-auto pt-4 flex items-center justify-between">
                  <Link to={`/p/${p.slug}`} className="text-xs font-semibold text-brand-600 hover:underline">
                    View Product
                  </Link>
                  <button
                    type="button"
                    onClick={() => removeFromWishlist(p.id)}
                    className="text-red-500 hover:text-red-700 p-1"
                    aria-label="Remove from wishlist"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
