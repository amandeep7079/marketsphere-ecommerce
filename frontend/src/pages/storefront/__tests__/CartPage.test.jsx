import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, it, expect, vi } from "vitest";
import CartPage from "../CartPage";

const mockUseCart = vi.fn();

vi.mock("../../../context/CartContext", () => ({
  useCart: () => mockUseCart(),
}));

describe("CartPage", () => {
  it("renders empty cart state when item_count is 0", () => {
    mockUseCart.mockReturnValue({
      cart: { item_count: 0, seller_groups: [], summary: {} },
      loading: false,
      updateQuantity: vi.fn(),
      removeItem: vi.fn(),
      applyCoupon: vi.fn(),
      removeCoupon: vi.fn(),
    });

    render(
      <MemoryRouter>
        <CartPage />
      </MemoryRouter>
    );

    expect(screen.getByText(/your cart is empty/i)).toBeInTheDocument();
  });

  it("renders seller-grouped items, backend totals, and triggers quantity/remove/coupon actions", async () => {
    const updateQuantity = vi.fn().mockResolvedValue({});
    const removeItem = vi.fn().mockResolvedValue({});
    const applyCoupon = vi.fn().mockResolvedValue({});

    mockUseCart.mockReturnValue({
      loading: false,
      updateQuantity,
      removeItem,
      applyCoupon,
      removeCoupon: vi.fn(),
      cart: {
        id: "cart-1",
        item_count: 2,
        has_unavailable_items: false,
        coupon: null,
        seller_groups: [
          {
            seller_id: "s1",
            seller_name: "Alpha Tech",
            subtotal: "300.00",
            shipping_fee: "49.00",
            free_shipping_threshold: "499.00",
            items: [
              {
                id: "item-1",
                product_slug: "wireless-mouse",
                title: "Wireless Mouse",
                sku: "MOU-1",
                attributes: { color: "Black" },
                image_url: null,
                unit_price: "300.00",
                mrp: "500.00",
                quantity: 1,
                available_stock: 5,
                is_available: true,
                availability_error: null,
              },
            ],
          },
        ],
        summary: {
          subtotal: "300.00",
          coupon_discount: "0.00",
          shipping_total: "49.00",
          tax_total: "54.00",
          grand_total: "403.00",
          total_savings: "200.00",
        },
      },
    });

    render(
      <MemoryRouter>
        <CartPage />
      </MemoryRouter>
    );

    expect(screen.getByText("Wireless Mouse")).toBeInTheDocument();
    expect(screen.getByText("₹403")).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText("Increase quantity"));
    await waitFor(() => expect(updateQuantity).toHaveBeenCalledWith("item-1", 2));

    await waitFor(() => expect(screen.getByLabelText("Remove item")).not.toBeDisabled());
    fireEvent.click(screen.getByLabelText("Remove item"));
    await waitFor(() => expect(removeItem).toHaveBeenCalledWith("item-1"));

    fireEvent.change(screen.getByPlaceholderText("Enter coupon code"), { target: { value: "SAVE10" } });
    fireEvent.submit(screen.getByPlaceholderText("Enter coupon code").closest("form"));
    await waitFor(() => expect(applyCoupon).toHaveBeenCalledWith("SAVE10"));
  });
});
