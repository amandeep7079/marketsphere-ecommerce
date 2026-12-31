import React, { useEffect, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { SlidersHorizontal } from "lucide-react";
import api from "../../api/client";
import ProductCard from "../../components/ProductCard";
import Pagination from "../../components/Pagination";

export default function ProductListPage() {
  const { slug: routeCategorySlug } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();

  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

  const search = searchParams.get("search") || "";
  const category = routeCategorySlug || searchParams.get("category") || "";
  const brand = searchParams.get("brand") || "";
  const minPrice = searchParams.get("min_price") || "";
  const maxPrice = searchParams.get("max_price") || "";
  const inStock = searchParams.get("in_stock") || "";
  const ordering = searchParams.get("ordering") || "-created_at";
  const page = Number(searchParams.get("page") || 1);

  useEffect(() => {
    api.get("/categories/").then((res) => setCategories(res.data)).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = { page, ordering };
    if (search) params.search = search;
    if (category) params.category = category;
    if (brand) params.brand = brand;
    if (minPrice) params.min_price = minPrice;
    if (maxPrice) params.max_price = maxPrice;
    if (inStock) params.in_stock = inStock;

    api
      .get("/products/", { params })
      .then((res) => {
        setProducts(res.data.results || []);
        setTotalCount(res.data.count || 0);
      })
      .catch(() => {
        setProducts([]);
        setTotalCount(0);
      })
      .finally(() => setLoading(false));
  }, [search, category, brand, minPrice, maxPrice, inStock, ordering, page]);

  const updateFilter = (key, value) => {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    next.set("page", "1");
    setSearchParams(next);
  };

  const clearFilters = () => {
    const next = new URLSearchParams();
    if (search) next.set("search", search);
    setSearchParams(next);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {search ? `Results for "${search}"` : "Browse Products"}
          </h1>
          <p className="text-sm text-slate-500">{totalCount} products found</p>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setMobileFiltersOpen(!mobileFiltersOpen)}
            className="md:hidden inline-flex items-center gap-1.5 px-3 py-2 border border-slate-300 rounded-lg bg-white text-sm font-medium"
          >
            <SlidersHorizontal className="w-4 h-4" /> Filters
          </button>

          <select
            value={ordering}
            onChange={(e) => updateFilter("ordering", e.target.value)}
            className="border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
          >
            <option value="-created_at">Sort: Newest</option>
            <option value="min_price">Price: Low to High</option>
            <option value="-min_price">Price: High to Low</option>
            <option value="-avg_rating">Top Rated</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <aside
          className={`${
            mobileFiltersOpen ? "block" : "hidden"
          } md:block bg-white p-5 rounded-xl border border-slate-200 h-fit space-y-6`}
        >
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-sm uppercase tracking-wide text-slate-700">Filters</h2>
            <button type="button" onClick={clearFilters} className="text-xs text-brand-600 hover:underline">
              Reset
            </button>
          </div>

          <div>
            <h3 className="text-sm font-semibold mb-2">Categories</h3>
            <ul className="space-y-1.5 text-sm">
              <li>
                <button
                  type="button"
                  onClick={() => updateFilter("category", "")}
                  className={`text-left hover:text-brand-600 ${!category ? "font-semibold text-brand-600" : "text-slate-600"}`}
                >
                  All Categories
                </button>
              </li>
              {categories.map((cat) => (
                <li key={cat.id}>
                  <button
                    type="button"
                    onClick={() => updateFilter("category", cat.slug)}
                    className={`text-left hover:text-brand-600 ${
                      category === cat.slug ? "font-semibold text-brand-600" : "text-slate-700"
                    }`}
                  >
                    {cat.name}
                  </button>
                  {cat.children?.length > 0 && (
                    <ul className="ml-3 mt-1 space-y-1 border-l border-slate-200 pl-2">
                      {cat.children.map((sub) => (
                        <li key={sub.id}>
                          <button
                            type="button"
                            onClick={() => updateFilter("category", sub.slug)}
                            className={`text-xs text-left hover:text-brand-600 ${
                              category === sub.slug ? "font-semibold text-brand-600" : "text-slate-500"
                            }`}
                          >
                            {sub.name}
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-semibold mb-2">Price Range (₹)</h3>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="number"
                placeholder="Min"
                value={minPrice}
                onChange={(e) => updateFilter("min_price", e.target.value)}
                className="border border-slate-300 rounded-lg px-2.5 py-1.5 text-sm w-full"
              />
              <input
                type="number"
                placeholder="Max"
                value={maxPrice}
                onChange={(e) => updateFilter("max_price", e.target.value)}
                className="border border-slate-300 rounded-lg px-2.5 py-1.5 text-sm w-full"
              />
            </div>
          </div>

          <div>
            <h3 className="text-sm font-semibold mb-2">Brand</h3>
            <input
              type="text"
              placeholder="e.g. Samsung"
              value={brand}
              onChange={(e) => updateFilter("brand", e.target.value)}
              className="border border-slate-300 rounded-lg px-2.5 py-1.5 text-sm w-full"
            />
          </div>

          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={inStock === "true"}
              onChange={(e) => updateFilter("in_stock", e.target.checked ? "true" : "")}
              className="rounded border-slate-300"
            />
            In Stock Only
          </label>
        </aside>

        <section className="md:col-span-3">
          {loading ? (
            <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
              {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="bg-white h-72 rounded-xl border border-slate-200 animate-pulse" />
              ))}
            </div>
          ) : products.length === 0 ? (
            <div className="bg-white p-12 rounded-xl border border-slate-200 text-center">
              <p className="text-slate-600 font-medium">No products match your filters.</p>
              <button
                type="button"
                onClick={clearFilters}
                className="mt-3 text-sm font-semibold text-brand-600 hover:underline"
              >
                Clear all filters
              </button>
            </div>
          ) : (
            <>
              <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
                {products.map((product) => (
                  <ProductCard key={product.id} product={product} />
                ))}
              </div>
              <Pagination
                page={page}
                totalCount={totalCount}
                onPageChange={(nextPage) => {
                  const next = new URLSearchParams(searchParams);
                  next.set("page", String(nextPage));
                  setSearchParams(next);
                }}
              />
            </>
          )}
        </section>
      </div>
    </div>
  );
}
