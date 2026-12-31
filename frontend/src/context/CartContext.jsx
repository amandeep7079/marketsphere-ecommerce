import React, { createContext, useContext, useEffect, useState } from "react";
import api from "../api/client";
import { useAuth } from "./AuthContext";

const CartContext = createContext(null);

export function CartProvider({ children }) {
  const { user } = useAuth();
  const [cart, setCart] = useState(null);
  const [loading, setLoading] = useState(false);

  const refreshCart = async () => {
    if (!user || user.role !== "CUSTOMER") {
      setCart(null);
      return;
    }
    setLoading(true);
    try {
      const { data } = await api.get("/cart/");
      setCart(data);
    } catch {
      setCart(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshCart();
  }, [user?.id]);

  const addToCart = async (variantId, quantity = 1) => {
    const { data } = await api.post("/cart/items/", { variant_id: variantId, quantity });
    setCart(data);
    return data;
  };

  const updateQuantity = async (itemId, quantity) => {
    const { data } = await api.patch(`/cart/items/${itemId}/`, { quantity });
    setCart(data);
    return data;
  };

  const removeItem = async (itemId) => {
    const { data } = await api.delete(`/cart/items/${itemId}/`);
    setCart(data);
    return data;
  };

  const applyCoupon = async (code) => {
    const { data } = await api.post("/cart/apply-coupon/", { code });
    setCart(data);
    return data;
  };

  const removeCoupon = async () => {
    const { data } = await api.delete("/cart/remove-coupon/");
    setCart(data);
    return data;
  };

  return (
    <CartContext.Provider
      value={{
        cart,
        loading,
        itemCount: cart?.item_count || 0,
        refreshCart,
        addToCart,
        updateQuantity,
        removeItem,
        applyCoupon,
        removeCoupon,
      }}
    >
      {children}
    </CartContext.Provider>
  );
}

export const useCart = () => useContext(CartContext);
