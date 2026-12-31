import React, { createContext, useContext, useEffect, useState } from "react";
import api from "../api/client";
import { useAuth } from "./AuthContext";

const WishlistContext = createContext(null);

export function WishlistProvider({ children }) {
  const { user } = useAuth();
  const [items, setItems] = useState([]);

  const refreshWishlist = async () => {
    if (!user) {
      setItems([]);
      return;
    }
    try {
      const { data } = await api.get("/wishlist/");
      setItems(Array.isArray(data) ? data : []);
    } catch {
      setItems([]);
    }
  };

  useEffect(() => {
    refreshWishlist();
  }, [user?.id]);

  const isWishlisted = (productId) => items.some((p) => p.id === productId);

  const toggleWishlist = async (productId) => {
    if (isWishlisted(productId)) {
      await api.delete(`/wishlist/${productId}/`);
    } else {
      await api.post("/wishlist/", { product_id: productId });
    }
    await refreshWishlist();
  };

  const removeFromWishlist = async (productId) => {
    await api.delete(`/wishlist/${productId}/`);
    await refreshWishlist();
  };

  return (
    <WishlistContext.Provider
      value={{
        wishlistItems: items,
        wishlistCount: items.length,
        isWishlisted,
        toggleWishlist,
        removeFromWishlist,
        refreshWishlist,
      }}
    >
      {children}
    </WishlistContext.Provider>
  );
}

export const useWishlist = () =>
  useContext(WishlistContext) || {
    wishlistItems: [],
    wishlistCount: 0,
    isWishlisted: () => false,
    toggleWishlist: async () => {},
    removeFromWishlist: async () => {},
    refreshWishlist: async () => {},
  };
