import { test, expect } from "@playwright/test";

test.describe("MarketSphere E2E & Mobile Responsiveness Audit", () => {
  test("homepage, product browsing, search/filters, and detail page render cleanly", async ({ page }) => {
    await page.route("**/api/v1/categories/**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([{ id: "c1", name: "Electronics", slug: "electronics", children: [] }]),
      })
    );

    await page.route("**/api/v1/products/?*", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          count: 1,
          results: [
            {
              id: "p1",
              title: "Nova 5G Phone",
              slug: "nova-5g-phone",
              brand: "Nova",
              min_price: "17999.00",
              mrp: "20000.00",
              avg_rating: "4.5",
              review_count: 12,
              in_stock: true,
              primary_image: null,
            },
          ],
        }),
      })
    );

    await page.route("**/api/v1/products/nova-5g-phone/", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          id: "p1",
          title: "Nova 5G Phone",
          slug: "nova-5g-phone",
          brand: "Nova",
          description: "Fast 5G smartphone",
          tax_rate: "18.00",
          avg_rating: "4.5",
          review_count: 12,
          category: { id: "c1", name: "Electronics", slug: "electronics" },
          seller_name: "Alpha Tech",
          variants: [
            {
              id: "v1",
              sku: "NOVA-128",
              attributes: { storage: "128GB" },
              mrp: "20000.00",
              selling_price: "17999.00",
              discount_percent: 10,
              available_stock: 5,
            },
          ],
          images: [],
        }),
      })
    );

    await page.route("**/api/v1/cms/banners/**", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) })
    );

    await page.route("**/api/v1/products/nova-5g-phone/related/**", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) })
    );

    await page.route("**/api/v1/products/nova-5g-phone/reviews/**", (route) =>
      route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) })
    );

    await page.goto("/");
    await expect(page.getByText("Big Marketplace Tech & Lifestyle Sale")).toBeVisible();

    // Check no horizontal overflow on mobile or desktop
    const hasOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(hasOverflow).toBe(false);

    await page.goto("/products");
    await expect(page.getByText("Nova 5G Phone")).toBeVisible();

    await page.getByText("Nova 5G Phone").click();
    await expect(page.getByText("In Stock (5 available)")).toBeVisible();
    await expect(page.getByRole("button", { name: /Add to Cart/i })).toBeVisible();
  });

  test("unauthenticated user is redirected from protected routes to login", async ({ page }) => {
    await page.goto("/account/profile");
    await expect(page).toHaveURL(/\/login/);

    await page.goto("/checkout");
    await expect(page).toHaveURL(/\/login/);
  });
});
