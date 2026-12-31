import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CreditCard, MapPin, Plus, ShieldCheck, Truck } from "lucide-react";
import api from "../../api/client";
import { useCart } from "../../context/CartContext";

function generateIdempotencyKey() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `idem-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export default function CheckoutPage() {
  const navigate = useNavigate();
  const { cart, refreshCart, applyCoupon, removeCoupon } = useCart();

  const [addresses, setAddresses] = useState([]);
  const [selectedAddressId, setSelectedAddressId] = useState("");
  const [showNewAddress, setShowNewAddress] = useState(false);
  const [newAddress, setNewAddress] = useState({
    label: "Home",
    recipient_name: "",
    phone: "",
    line1: "",
    city: "",
    state: "",
    postal_code: "",
    is_default: true,
  });

  const [paymentMethod, setPaymentMethod] = useState("RAZORPAY");
  const [couponCode, setCouponCode] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const idempotencyKeyRef = useRef(generateIdempotencyKey());

  const loadAddresses = async () => {
    try {
      const { data } = await api.get("/users/me/addresses/");
      const list = data.results || data || [];
      setAddresses(list);
      const def = list.find((a) => a.is_default) || list[0];
      if (def) setSelectedAddressId(def.id);
    } catch {
      setError("Failed to load delivery addresses.");
    }
  };

  useEffect(() => {
    loadAddresses();
  }, []);

  const handleCreateAddress = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const { data } = await api.post("/users/me/addresses/", newAddress);
      setAddresses((prev) => [data, ...prev]);
      setSelectedAddressId(data.id);
      setShowNewAddress(false);
    } catch {
      setError("Could not save address. Please check all fields.");
    }
  };

  const handlePlaceOrder = async () => {
    setError("");
    if (!selectedAddressId) {
      setError("Please select or add a delivery address.");
      return;
    }
    setSubmitting(true);
    try {
      const { data } = await api.post(
        "/checkout/",
        { address_id: selectedAddressId, payment_method: paymentMethod },
        { headers: { "Idempotency-Key": idempotencyKeyRef.current } }
      );

      if (paymentMethod === "COD") {
        await refreshCart();
        navigate(`/account/orders/${data.order.order_number}`);
        return;
      }

      const rzpOrderId = data.payment.razorpay_order_id;
      if (typeof window !== "undefined" && window.Razorpay) {
        const rzp = new window.Razorpay({
          key: data.payment.razorpay_key_id,
          amount: Math.round(Number(data.payment.amount) * 100),
          currency: data.payment.currency,
          name: "MarketSphere",
          description: `Order ${data.order.order_number}`,
          order_id: rzpOrderId,
          handler: async (response) => {
            try {
              await api.post("/payments/razorpay/verify/", {
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
              });
              await refreshCart();
              navigate(`/account/orders/${data.order.order_number}`);
            } catch {
              setError("Payment verification failed. Contact support if charged.");
            }
          },
          modal: {
            ondismiss: async () => {
              await api.post("/payments/razorpay/failed/", {
                razorpay_order_id: rzpOrderId,
                reason: "Checkout modal dismissed by user",
              });
              idempotencyKeyRef.current = generateIdempotencyKey();
              setError("Payment was cancelled. Reserved stock has been released.");
            },
          },
        });
        rzp.open();
      } else {
        setError("Razorpay SDK not loaded. Order created in PENDING_PAYMENT state.");
      }
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.payment_method?.[0] || "Checkout failed.");
    } finally {
      setSubmitting(false);
    }
  };

  if (!cart || cart.item_count === 0) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-12 text-center">
        <p className="text-slate-600">Your cart is empty. Add items before checking out.</p>
      </div>
    );
  }

  const summary = cart.summary;

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold mb-6">Checkout</h1>
      {error && <div className="mb-4 p-3 rounded-lg bg-red-50 text-red-700 text-sm">{error}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <section className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-lg flex items-center gap-2">
                <MapPin className="w-5 h-5 text-brand-600" /> Delivery Address
              </h2>
              <button
                type="button"
                onClick={() => setShowNewAddress(!showNewAddress)}
                className="text-sm font-semibold text-brand-600 hover:underline flex items-center gap-1"
              >
                <Plus className="w-4 h-4" /> Add New
              </button>
            </div>

            {addresses.length === 0 && !showNewAddress && (
              <p className="text-sm text-slate-500">No saved addresses. Please add a delivery address.</p>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {addresses.map((addr) => (
                <label
                  key={addr.id}
                  className={`p-4 rounded-xl border cursor-pointer transition ${
                    selectedAddressId === addr.id
                      ? "border-brand-600 bg-brand-50"
                      : "border-slate-200 hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-center gap-2 mb-1">
                    <input
                      type="radio"
                      name="delivery_address"
                      checked={selectedAddressId === addr.id}
                      onChange={() => setSelectedAddressId(addr.id)}
                    />
                    <span className="font-semibold text-sm">{addr.recipient_name}</span>
                    <span className="text-xs bg-slate-200 px-1.5 py-0.5 rounded">{addr.label}</span>
                  </div>
                  <p className="text-xs text-slate-600">
                    {addr.line1}, {addr.city}, {addr.state} - {addr.postal_code}
                  </p>
                  <p className="text-xs text-slate-500 mt-1">Phone: {addr.phone}</p>
                </label>
              ))}
            </div>

            {showNewAddress && (
              <form onSubmit={handleCreateAddress} className="pt-4 border-t border-slate-200 grid grid-cols-1 sm:grid-cols-2 gap-3">
                <input
                  type="text"
                  required
                  placeholder="Recipient Name"
                  value={newAddress.recipient_name}
                  onChange={(e) => setNewAddress({ ...newAddress, recipient_name: e.target.value })}
                  className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
                />
                <input
                  type="tel"
                  required
                  placeholder="Phone"
                  value={newAddress.phone}
                  onChange={(e) => setNewAddress({ ...newAddress, phone: e.target.value })}
                  className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  required
                  placeholder="Address Line 1"
                  value={newAddress.line1}
                  onChange={(e) => setNewAddress({ ...newAddress, line1: e.target.value })}
                  className="border border-slate-300 rounded-lg px-3 py-2 text-sm sm:col-span-2"
                />
                <input
                  type="text"
                  required
                  placeholder="City"
                  value={newAddress.city}
                  onChange={(e) => setNewAddress({ ...newAddress, city: e.target.value })}
                  className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  required
                  placeholder="State"
                  value={newAddress.state}
                  onChange={(e) => setNewAddress({ ...newAddress, state: e.target.value })}
                  className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  required
                  placeholder="Postal Code"
                  value={newAddress.postal_code}
                  onChange={(e) => setNewAddress({ ...newAddress, postal_code: e.target.value })}
                  className="border border-slate-300 rounded-lg px-3 py-2 text-sm"
                />
                <button type="submit" className="bg-slate-900 text-white font-semibold rounded-lg px-4 py-2 text-sm">
                  Save Address
                </button>
              </form>
            )}
          </section>

          <section className="bg-white p-6 rounded-xl border border-slate-200 space-y-3">
            <h2 className="font-semibold text-lg flex items-center gap-2">
              <CreditCard className="w-5 h-5 text-brand-600" /> Payment Method
            </h2>

            <label className="flex items-center gap-3 p-3 rounded-lg border border-slate-200 cursor-pointer">
              <input
                type="radio"
                name="payment_method"
                value="RAZORPAY"
                checked={paymentMethod === "RAZORPAY"}
                onChange={() => setPaymentMethod("RAZORPAY")}
              />
              <div>
                <div className="font-semibold text-sm">Razorpay Online (UPI, Cards, Netbanking)</div>
                <div className="text-xs text-slate-500">Verified server-side with HMAC-SHA256</div>
              </div>
            </label>

            <label className="flex items-center gap-3 p-3 rounded-lg border border-slate-200 cursor-pointer">
              <input
                type="radio"
                name="payment_method"
                value="COD"
                checked={paymentMethod === "COD"}
                onChange={() => setPaymentMethod("COD")}
              />
              <div>
                <div className="font-semibold text-sm flex items-center gap-1.5">
                  Cash on Delivery (COD) <Truck className="w-4 h-4 text-slate-500" />
                </div>
                <div className="text-xs text-slate-500">Pay in cash/UPI upon delivery</div>
              </div>
            </label>
          </section>
        </div>

        <aside className="space-y-4">
          <div className="bg-white p-5 rounded-xl border border-slate-200 space-y-3 text-sm">
            <h2 className="font-semibold text-base border-b border-slate-200 pb-2">Order Summary</h2>
            <div className="text-xs text-slate-600 flex justify-between">
              <span>Items ({cart.item_count})</span>
              <span>₹{Number(summary.subtotal).toLocaleString("en-IN")}</span>
            </div>

            {!cart.coupon ? (
              <div className="flex gap-2 pt-2">
                <input
                  type="text"
                  placeholder="Coupon code"
                  value={couponCode}
                  onChange={(e) => setCouponCode(e.target.value)}
                  className="flex-1 border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs uppercase"
                />
                <button
                  type="button"
                  onClick={() => couponCode.trim() && applyCoupon(couponCode.trim())}
                  className="bg-slate-900 text-white px-3 py-1.5 rounded-lg text-xs font-semibold"
                >
                  Apply
                </button>
              </div>
            ) : (
              <div className="flex justify-between items-center text-xs bg-emerald-50 p-2 rounded">
                <span className="text-emerald-700 font-semibold">{cart.coupon.code} applied</span>
                <button type="button" onClick={removeCoupon} className="text-red-600 hover:underline">
                  Remove
                </button>
              </div>
            )}

            <div className="border-t border-slate-200 pt-3 space-y-2">
              <div className="flex justify-between text-slate-600">
                <span>Subtotal</span>
                <span>₹{Number(summary.subtotal).toLocaleString("en-IN")}</span>
              </div>
              <div className="flex justify-between text-emerald-600">
                <span>Discount</span>
                <span>-₹{Number(summary.coupon_discount).toLocaleString("en-IN")}</span>
              </div>
              <div className="flex justify-between text-slate-600">
                <span>Shipping</span>
                <span>₹{Number(summary.shipping_total).toLocaleString("en-IN")}</span>
              </div>
              <div className="flex justify-between text-slate-600">
                <span>Tax (GST)</span>
                <span>₹{Number(summary.tax_total).toLocaleString("en-IN")}</span>
              </div>
              <div className="border-t border-slate-200 pt-2 flex justify-between font-bold text-base">
                <span>Total Payable</span>
                <span>₹{Number(summary.grand_total).toLocaleString("en-IN")}</span>
              </div>
            </div>

            <button
              type="button"
              disabled={submitting || cart.has_unavailable_items}
              onClick={handlePlaceOrder}
              className="w-full bg-accent-500 hover:bg-accent-600 text-slate-950 font-bold py-3 rounded-lg transition disabled:opacity-40 flex items-center justify-center gap-2"
            >
              <ShieldCheck className="w-4 h-4" />
              {submitting ? "Processing..." : paymentMethod === "COD" ? "Place COD Order" : "Pay Now"}
            </button>
          </div>
        </aside>
      </div>
    </div>
  );
}
