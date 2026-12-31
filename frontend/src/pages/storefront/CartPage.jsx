import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Minus, Plus, ShoppingCart, Tag, Trash2, AlertTriangle } from "lucide-react";
import { useCart } from "../../context/CartContext";

export default function CartPage() {
  const navigate = useNavigate();
  const { cart, loading, updateQuantity, removeItem, applyCoupon, removeCoupon } = useCart();
  const [couponCode, setCouponCode] = useState("");
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);

  const handleQty = async (itemId, nextQty) => {
    setError("");
    setBusyId(itemId);
    try {
      await updateQuantity(itemId, nextQty);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update quantity.");
    } finally {
      setBusyId(null);
    }
  };

  const handleRemove = async (itemId) => {
    setError("");
    setBusyId(itemId);
    try {
      await removeItem(itemId);
    } catch {
      setError("Unable to remove item.");
    } finally {
      setBusyId(null);
    }
  };

  const handleApplyCoupon = async (e) => {
    e.preventDefault();
    setError("");
    if (!couponCode.trim()) return;
    try {
      await applyCoupon(couponCode.trim());
      setCouponCode("");
    } catch (err) {
      setError(err.response?.data?.detail || "Invalid coupon code.");
    }
  };

  if (loading && !cart) {
    return <div className="max-w-7xl mx-auto px-4 py-12 text-slate-500">Loading your cart...</div>;
  }

  if (!cart || cart.item_count === 0) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-16 text-center bg-white mt-8 rounded-2xl border border-slate-200">
        <ShoppingCart className="w-12 h-12 text-slate-300 mx-auto mb-3" />
        <h1 className="text-2xl font-bold mb-2">Your cart is empty</h1>
        <p className="text-sm text-slate-500 mb-6">Add products from our verified sellers to get started.</p>
        <Link
          to="/products"
          className="inline-block bg-brand-600 hover:bg-brand-700 text-white font-semibold px-6 py-2.5 rounded-lg text-sm"
        >
          Browse Products
        </Link>
      </div>
    );
  }

  const summary = cart.summary;

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold mb-6">Shopping Cart ({cart.item_count} items)</h1>

      {error && <div className="mb-4 p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}
      {cart.has_unavailable_items && (
        <div className="mb-4 p-3 rounded-lg bg-amber-50 text-amber-800 text-sm flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          Some items in your cart have stock or availability issues. Please adjust before checkout.
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 overflow-hidden divide-y divide-slate-100">
          {cart.seller_groups.flatMap((group) => group.items).map((item) => (
            <div key={item.id} className="p-5 flex gap-4">
              <Link
                to={`/p/${item.product_slug}`}
                className="w-20 h-20 rounded-lg bg-slate-100 overflow-hidden shrink-0 border border-slate-200"
              >
                {item.image_url ? (
                  <img src={item.image_url} alt={item.title} className="w-full h-full object-cover" />
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-xs text-slate-400">No Img</div>
                )}
              </Link>

              <div className="flex-1 min-w-0">
                <Link to={`/p/${item.product_slug}`} className="font-semibold text-slate-900 hover:text-brand-600 line-clamp-1">
                  {item.title}
                </Link>
                <p className="text-xs text-slate-500 mt-0.5">
                  SKU: {item.sku} {Object.values(item.attributes || {}).length > 0 && `• ${Object.values(item.attributes).join(" / ")}`}
                </p>

                {!item.is_available && (
                  <p className="text-xs text-red-600 font-medium mt-1">{item.availability_error}</p>
                )}

                <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900">
                      ₹{Number(item.unit_price).toLocaleString("en-IN")}
                    </span>
                    {Number(item.mrp) > Number(item.unit_price) && (
                      <span className="text-xs text-slate-400 line-through">
                        ₹{Number(item.mrp).toLocaleString("en-IN")}
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-3">
                    <div className="inline-flex items-center border border-slate-300 rounded-lg">
                      <button
                        type="button"
                        aria-label="Decrease quantity"
                        disabled={busyId === item.id}
                        onClick={() => handleQty(item.id, item.quantity - 1)}
                        className="p-1.5 hover:bg-slate-100 disabled:opacity-40"
                      >
                        <Minus className="w-3.5 h-3.5" />
                      </button>
                      <span className="px-3 text-sm font-semibold">{item.quantity}</span>
                      <button
                        type="button"
                        aria-label="Increase quantity"
                        disabled={busyId === item.id || item.quantity >= item.available_stock}
                        onClick={() => handleQty(item.id, item.quantity + 1)}
                        className="p-1.5 hover:bg-slate-100 disabled:opacity-40"
                      >
                        <Plus className="w-3.5 h-3.5" />
                      </button>
                    </div>

                    <button
                      type="button"
                      aria-label="Remove item"
                      disabled={busyId === item.id}
                      onClick={() => handleRemove(item.id)}
                      className="text-red-500 hover:text-red-700 p-1.5"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>

        <aside className="space-y-4">
          <div className="bg-white p-5 rounded-xl border border-slate-200 space-y-3">
            <h2 className="font-semibold text-sm flex items-center gap-1.5">
              <Tag className="w-4 h-4 text-brand-600" /> Apply Coupon
            </h2>
            {cart.coupon ? (
              <div className="flex items-center justify-between bg-emerald-50 border border-emerald-200 px-3 py-2 rounded-lg text-sm">
                <span className="font-semibold text-emerald-700">{cart.coupon.code} applied (-₹{cart.coupon.discount_amount})</span>
                <button type="button" onClick={removeCoupon} className="text-xs text-red-600 hover:underline">
                  Remove
                </button>
              </div>
            ) : (
              <form onSubmit={handleApplyCoupon} className="flex gap-2">
                <input
                  type="text"
                  placeholder="Enter coupon code"
                  value={couponCode}
                  onChange={(e) => setCouponCode(e.target.value)}
                  className="flex-1 border border-slate-300 rounded-lg px-3 py-2 text-sm uppercase"
                />
                <button
                  type="submit"
                  className="bg-slate-900 hover:bg-slate-800 text-white font-semibold px-4 py-2 rounded-lg text-sm"
                >
                  Apply
                </button>
              </form>
            )}
          </div>

          <div className="bg-white p-5 rounded-xl border border-slate-200 space-y-3 text-sm">
            <h2 className="font-semibold text-base border-b border-slate-200 pb-2">Price Details</h2>

            <div className="flex justify-between text-slate-600">
              <span>Subtotal</span>
              <span>₹{Number(summary.subtotal).toLocaleString("en-IN")}</span>
            </div>
            <div className="flex justify-between text-emerald-600">
              <span>Coupon Discount</span>
              <span>-₹{Number(summary.coupon_discount).toLocaleString("en-IN")}</span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>Shipping</span>
              <span>
                {Number(summary.shipping_total) === 0
                  ? "FREE"
                  : `₹${Number(summary.shipping_total).toLocaleString("en-IN")}`}
              </span>
            </div>
            <div className="flex justify-between text-slate-600">
              <span>Estimated Tax (GST)</span>
              <span>₹{Number(summary.tax_total).toLocaleString("en-IN")}</span>
            </div>

            <div className="border-t border-slate-200 pt-3 flex justify-between text-base font-bold text-slate-900">
              <span>Grand Total</span>
              <span>₹{Number(summary.grand_total).toLocaleString("en-IN")}</span>
            </div>

            {Number(summary.total_savings) > 0 && (
              <p className="text-xs text-emerald-700 font-medium bg-emerald-50 p-2 rounded-lg text-center">
                You save ₹{Number(summary.total_savings).toLocaleString("en-IN")} on this order!
              </p>
            )}

            <button
              type="button"
              disabled={cart.has_unavailable_items}
              onClick={() => navigate("/checkout")}
              className="w-full bg-accent-500 hover:bg-accent-600 text-slate-950 font-bold py-3 rounded-lg transition disabled:opacity-40"
            >
              Proceed to Checkout
            </button>
          </div>
        </aside>
      </div>
    </div>
  );
}
