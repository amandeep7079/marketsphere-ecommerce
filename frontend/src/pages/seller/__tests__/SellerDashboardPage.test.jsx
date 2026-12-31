import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, it, expect, vi } from "vitest";
import SellerDashboardPage from "../SellerDashboardPage";
import api from "../../../api/client";

vi.mock("../../../api/client", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

describe("SellerDashboardPage", () => {
  it("renders onboarding form when seller has not submitted KYC", async () => {
    api.get.mockRejectedValue({ response: { status: 404 } });

    render(
      <MemoryRouter>
        <SellerDashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText("Seller KYC Onboarding")).toBeInTheDocument());
    expect(screen.getByPlaceholderText("Store Name")).toBeInTheDocument();
  });

  it("renders verified seller KPIs when KYC is APPROVED", async () => {
    api.get.mockImplementation((url) => {
      if (url === "/seller/onboarding/") {
        return Promise.resolve({ data: { store_name: "Alpha Tech", kyc_status: "APPROVED" } });
      }
      if (url === "/seller/dashboard/") {
        return Promise.resolve({
          data: {
            store_name: "Alpha Tech",
            gross_sales: "12500.00",
            pending_orders: 3,
            delivered_orders: 12,
            low_stock_variants: 1,
          },
        });
      }
      return Promise.reject(new Error("Unknown"));
    });

    render(
      <MemoryRouter>
        <SellerDashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText("Alpha Tech")).toBeInTheDocument());
    expect(screen.getByText("Verified Seller")).toBeInTheDocument();
    expect(screen.getByText("₹12,500")).toBeInTheDocument();
  });
});
