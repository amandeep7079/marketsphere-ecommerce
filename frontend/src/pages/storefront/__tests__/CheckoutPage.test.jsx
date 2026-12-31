import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, it, expect, vi, beforeEach } from "vitest";
import CheckoutPage from "../CheckoutPage";
import api from "../../../api/client";

const mockNavigate = vi.fn();

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual("react-router-dom");
  return { ...actual, useNavigate: () => mockNavigate };
});

vi.mock("../../../api/client", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

vi.mock("../../../context/CartContext", () => ({
  useCart: () => ({
    cart: {
      item_count: 1,
      has_unavailable_items: false,
      coupon: null,
      seller_groups: [
        {
          seller_id: "s1",
          seller_name: "Alpha Tech",
          subtotal: "500.00",
          items: [{ id: "i1" }],
        },
      ],
      summary: {
        subtotal: "500.00",
        coupon_discount: "0.00",
        shipping_total: "0.00",
        tax_total: "90.00",
        grand_total: "590.00",
      },
    },
    refreshCart: vi.fn().mockResolvedValue({}),
    applyCoupon: vi.fn(),
    removeCoupon: vi.fn(),
  }),
}));

describe("CheckoutPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.get.mockResolvedValue({
      data: [
        {
          id: "addr-1",
          label: "Home",
          recipient_name: "Alice",
          phone: "9999999999",
          line1: "10 MG Road",
          city: "Bengaluru",
          state: "KA",
          postal_code: "560001",
          is_default: true,
        },
      ],
    });
  });

  it("loads delivery address, selects COD, and navigates on order creation", async () => {
    api.post.mockResolvedValue({
      data: {
        order: { order_number: "ORD-20261231-ABC123" },
        payment: { gateway: "COD", status: "CREATED" },
      },
    });

    render(
      <MemoryRouter>
        <CheckoutPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText("Alice")).toBeInTheDocument());
    expect(screen.getByText("₹590")).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText(/Cash on Delivery/i));
    fireEvent.click(screen.getByRole("button", { name: /Place COD Order/i }));

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith(
        "/checkout/",
        { address_id: "addr-1", payment_method: "COD" },
        expect.objectContaining({ headers: expect.objectContaining({ "Idempotency-Key": expect.any(String) }) })
      )
    );
    await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith("/account/orders/ORD-20261231-ABC123"));
  });
});
