import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { CheckCircle2, Heart, ShieldCheck, ShoppingCart, Star, Store, XCircle } from "lucide-react";
import api from "../../api/client";
import ProductCard from "../../components/ProductCard";
import { useAuth } from "../../context/AuthContext";
import { useCart } from "../../context/CartContext";

const RECENT_KEY = "marketsphere_recently_viewed";

export default function ProductDetailPage() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { addToCart } = useCart();

  const [product, setProduct] = useState(null);
  const [selectedVariant, setSelectedVariant] = useState(null);
  const [activeImage, setActiveImage] = useState(null);
  const [related, setRelated] = useState([]);
  const [recentlyViewed, setRecentlyViewed] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [reviewForm, setReviewForm] = useState({ rating: 5, title: "", comment: "" });
  const [reviewMsg, setReviewMsg] = useState("");
  const [wishlisted, setWishlisted] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [cartMsg, setCartMsg] = useState("");
  const [adding, setAdding] = useState(false);

  const loadReviews = () => {
    api.get(`/products/${slug}/reviews/`).then((res) => setReviews(res.data || [])).catch(() => {});
  };

  useEffect(() => {
    setLoading(true);
    setCartMsg("");
    api
      .get(`/products/${slug}/`)
      .then((res) => {
        const data = res.data;
        setProduct(data);
        setSelectedVariant(data.variants?.[0] || null);
        const primary = data.images?.find((i) => i.is_primary) || data.images?.[0];
        setActiveImage(primary?.image_url || null);

        // Save to recently viewed in localStorage
        try {
          const prev = JSON.parse(localStorage.getItem(RECENT_KEY) || "[]");
          const entry = {
            id: data.id,
            title: data.title,
            slug: data.slug,
            brand: data.brand,
            primary_image: primary?.image_url || null,
            min_price: data.variants?.[0]?.selling_price || "0",
            mrp: data.variants?.[0]?.mrp || "0",
            avg_rating: data.avg_rating,
            review_count: data.review_count,
            in_stock: (data.variants?.[0]?.available_stock || 0) > 0,
          };
          const updated = [entry, ...prev.filter((p) => p.slug !== data.slug)].slice(0, 6);
          localStorage.setItem(RECENT_KEY, JSON.stringify(updated));
          setRecentlyViewed(updated.filter((p) => p.slug !== data.slug).slice(0, 4));
        } catch {
          // ignore storage errors
        }
      })
      .catch(() => setError("Product not found."))
      .finally(() => setLoading(false));

    api.get(`/products/${slug}/related/`).then((res) => setRelated(res.data || [])).catch(() => {});
    loadReviews();
  }, [slug]);

  const handleWishlist = async () => {
    if (!user) {
      navigate("/login");
      return;
    }
    if (wishlisted) {
      await api.delete(`/wishlist/${product.id}/`);
      setWishlisted(false);
    } else {
      await api.post("/wishlist/", { product_id: product.id });
      setWishlisted(true);
    }
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    setReviewMsg("");
    try {
      await api.post(`/products/${slug}/reviews/`, reviewForm);
      setReviewForm({ rating: 5, title: "", comment: "" });
      setReviewMsg("Review submitted!");
      loadReviews();
    } catch (err) {
      setReviewMsg(err.response?.data?.detail || "Could not submit review.");
    }
  };

  if (loading) {
    return <div className="max-w-7xl mx-auto px-4 py-12 text-slate-500">Loading product...</div>;
  }

  if (error || !product) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-12 text-center">
        <p className="text-slate-700 font-medium mb-3">{error || "Product not found."}</p>
        <Link to="/products" className="text-brand-600 font-semibold hover:underline">
          Back to Products
        </Link>
      </div>
    );
  }

  const price = Number(selectedVariant?.selling_price || 0);
  const mrp = Number(selectedVariant?.mrp || 0);
  const discount = selectedVariant?.discount_percent || 0;
  const stock = selectedVariant?.available_stock || 0;

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-10">
      <div>
        <nav className="text-xs text-slate-500 mb-4 flex items-center gap-1.5">
          <Link to="/" className="hover:underline">Home</Link>
          <span>/</span>
          <Link to={`/c/${product.category?.slug}`} className="hover:underline">
            {product.category?.name}
          </Link>
          <span>/</span>
          <span className="text-slate-800 truncate">{product.title}</span>
        </nav>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 md:p-8 grid grid-cols-1 md:grid-cols-2 gap-8">
          <div>
            <div className="aspect-square bg-slate-100 rounded-xl overflow-hidden border border-slate-200">
              {activeImage ? (
                <img src={activeImage} alt={product.title} className="w-full h-full object-cover" />
              ) : (
                <div className="w-full h-full flex items-center justify-center text-slate-400">
                  No Image Available
                </div>
              )}
            </div>
            {product.images?.length > 1 && (
              <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
                {product.images.map((img) => (
                  <button
                    key={img.id}
                    type="button"
                    onClick={() => setActiveImage(img.image_url)}
                    className={`w-16 h-16 rounded-lg overflow-hidden border-2 shrink-0 ${
                      activeImage === img.image_url ? "border-brand-600" : "border-slate-200"
                    }`}
                  >
                    <img src={img.image_url} alt={img.alt_text || product.title} className="w-full h-full object-cover" />
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="space-y-5">
            <div>
              {product.brand && (
                <span className="text-xs font-semibold uppercase tracking-wide text-brand-600">
                  {product.brand}
                </span>
              )}
              <h1 className="text-2xl md:text-3xl font-bold text-slate-900 mt-1">{product.title}</h1>
              <div className="mt-2 flex items-center gap-3 text-sm">
                <span className="inline-flex items-center gap-1 bg-emerald-600 text-white text-xs font-semibold px-2 py-0.5 rounded">
                  {Number(product.avg_rating || 0).toFixed(1)}
                  <Star className="w-3 h-3 fill-current" />
                </span>
                <span className="text-slate-500">{product.review_count} ratings</span>
              </div>
            </div>

            <div className="border-y border-slate-200 py-4">
              <div className="flex items-baseline gap-3">
                <span className="text-3xl font-bold text-slate-900">
                  ₹{price.toLocaleString("en-IN")}
                </span>
                {discount > 0 && (
                  <>
                    <span className="text-base text-slate-400 line-through">
                      ₹{mrp.toLocaleString("en-IN")}
                    </span>
                    <span className="text-sm font-semibold text-emerald-600">{discount}% off</span>
                  </>
                )}
              </div>
              <p className="text-xs text-slate-500 mt-1">Inclusive of {product.tax_rate}% GST</p>
            </div>

            {product.variants?.length > 0 && (
              <div>
                <h2 className="text-sm font-semibold text-slate-700 mb-2">Select Variant</h2>
                <div className="flex flex-wrap gap-2">
                  {product.variants.map((v) => {
                    const label = Object.values(v.attributes || {}).join(" / ") || v.sku;
                    const active = selectedVariant?.id === v.id;
                    return (
                      <button
                        key={v.id}
                        type="button"
                        onClick={() => {
                          setSelectedVariant(v);
                          const varImg = product.images?.find((img) => img.variant === v.id);
                          if (varImg) setActiveImage(varImg.image_url);
                        }}
                        className={`px-3 py-2 rounded-lg border text-sm font-medium transition ${
                          active
                            ? "border-brand-600 bg-brand-50 text-brand-700"
                            : "border-slate-300 bg-white text-slate-700 hover:border-slate-400"
                        }`}
                      >
                        {label}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            <div className="flex items-center gap-2 text-sm">
              {stock > 0 ? (
                <span className="inline-flex items-center gap-1.5 text-emerald-700 font-medium">
                  <CheckCircle2 className="w-4 h-4" /> In Stock ({stock} available)
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 text-red-600 font-medium">
                  <XCircle className="w-4 h-4" /> Currently Out of Stock
                </span>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                disabled={stock <= 0 || adding}
                onClick={async () => {
                  if (!user) {
                    navigate("/login");
                    return;
                  }
                  setAdding(true);
                  setCartMsg("");
                  try {
                    await addToCart(selectedVariant.id, 1);
                    setCartMsg("Added to cart!");
                  } catch (err) {
                    setCartMsg(err.response?.data?.detail || "Could not add to cart.");
                  } finally {
                    setAdding(false);
                  }
                }}
                className="inline-flex items-center gap-2 bg-accent-500 hover:bg-accent-600 text-slate-950 font-bold px-6 py-3 rounded-lg transition disabled:opacity-40"
              >
                <ShoppingCart className="w-4 h-4" />
                {adding ? "Adding..." : "Add to Cart"}
              </button>

              <button
                type="button"
                disabled={stock <= 0 || adding}
                onClick={async () => {
                  if (!user) {
                    navigate("/login");
                    return;
                  }
                  setAdding(true);
                  try {
                    await addToCart(selectedVariant.id, 1);
                    navigate("/checkout");
                  } catch (err) {
                    setCartMsg(err.response?.data?.detail || "Could not proceed to checkout.");
                  } finally {
                    setAdding(false);
                  }
                }}
                className="inline-flex items-center gap-2 bg-brand-600 hover:bg-brand-700 text-white font-bold px-6 py-3 rounded-lg transition disabled:opacity-40"
              >
                Buy Now
              </button>

              <button
                type="button"
                onClick={handleWishlist}
                className={`inline-flex items-center gap-1.5 px-4 py-3 rounded-lg border text-sm font-semibold transition ${
                  wishlisted ? "border-red-500 bg-red-50 text-red-600" : "border-slate-300 text-slate-700 hover:bg-slate-50"
                }`}
              >
                <Heart className={`w-4 h-4 ${wishlisted ? "fill-current" : ""}`} />
                {wishlisted ? "Wishlisted" : "Wishlist"}
              </button>

              {cartMsg && (
                <Link to="/cart" className="text-sm font-semibold text-brand-600 hover:underline">
                  {cartMsg} View Cart →
                </Link>
              )}
            </div>

            <div>
              <h2 className="text-sm font-semibold text-slate-900 mb-1">Description</h2>
              <p className="text-sm text-slate-600 leading-relaxed whitespace-pre-line">
                {product.description}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Ratings & Reviews */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 space-y-6">
        <h2 className="text-xl font-bold">Customer Reviews ({reviews.length})</h2>

        {user?.role === "CUSTOMER" && (
          <form onSubmit={handleReviewSubmit} className="bg-slate-50 p-4 rounded-xl space-y-3">
            <div className="flex flex-wrap gap-3">
              <select
                value={reviewForm.rating}
                onChange={(e) => setReviewForm({ ...reviewForm, rating: Number(e.target.value) })}
                className="border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
              >
                {[5, 4, 3, 2, 1].map((r) => (
                  <option key={r} value={r}>{r} Stars</option>
                ))}
              </select>
              <input
                type="text"
                placeholder="Review headline"
                value={reviewForm.title}
                onChange={(e) => setReviewForm({ ...reviewForm, title: e.target.value })}
                className="flex-1 border border-slate-300 rounded-lg px-3 py-2 text-sm"
              />
            </div>
            <textarea
              rows={2}
              placeholder="Share your experience..."
              value={reviewForm.comment}
              onChange={(e) => setReviewForm({ ...reviewForm, comment: e.target.value })}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm"
            />
            <div className="flex items-center gap-3">
              <button type="submit" className="bg-brand-600 text-white font-semibold px-4 py-2 rounded-lg text-sm">
                Submit Review
              </button>
              {reviewMsg && <span className="text-xs font-medium text-slate-700">{reviewMsg}</span>}
            </div>
          </form>
        )}

        {reviews.length === 0 ? (
          <p className="text-sm text-slate-500">No reviews yet. Be the first to review!</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {reviews.map((rev) => (
              <div key={rev.id} className="py-4 space-y-1">
                <div className="flex items-center gap-2">
                  <span className="bg-emerald-600 text-white text-xs font-semibold px-1.5 py-0.5 rounded">
                    {rev.rating} ★
                  </span>
                  <span className="font-semibold text-sm">{rev.title || "Customer Review"}</span>
                  {rev.is_verified_purchase && (
                    <span className="text-[11px] bg-emerald-50 text-emerald-700 px-2 py-0.5 rounded font-medium">
                      Verified Purchase
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-600">{rev.comment}</p>
                <p className="text-xs text-slate-400">by {rev.author_name}</p>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Related Products */}
      {related.length > 0 && (
        <section className="space-y-4">
          <h2 className="text-xl font-bold">Related Products</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {related.map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>
        </section>
      )}

      {/* Recently Viewed */}
      {recentlyViewed.length > 0 && (
        <section className="space-y-4">
          <h2 className="text-xl font-bold">Recently Viewed</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {recentlyViewed.map((p) => (
              <ProductCard key={p.slug} product={p} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
