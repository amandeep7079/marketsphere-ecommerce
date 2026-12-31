import React from "react";
import { Route, Routes } from "react-router-dom";
import StorefrontLayout from "./layouts/StorefrontLayout";
import SellerLayout from "./layouts/SellerLayout";
import AdminLayout from "./layouts/AdminLayout";
import ProtectedRoute from "./routes/ProtectedRoute";
import HomePage from "./pages/storefront/HomePage";
import ProductListPage from "./pages/storefront/ProductListPage";
import ProductDetailPage from "./pages/storefront/ProductDetailPage";
import CartPage from "./pages/storefront/CartPage";
import CheckoutPage from "./pages/storefront/CheckoutPage";
import OrderConfirmationPage from "./pages/storefront/OrderConfirmationPage";
import LoginPage from "./pages/auth/LoginPage";
import RegisterPage from "./pages/auth/RegisterPage";
import ForgotPasswordPage from "./pages/auth/ForgotPasswordPage";
import ResetPasswordPage from "./pages/auth/ResetPasswordPage";
import VerifyEmailPage from "./pages/auth/VerifyEmailPage";
import ProfilePage from "./pages/account/ProfilePage";
import WishlistPage from "./pages/account/WishlistPage";
import OrdersListPage from "./pages/account/OrdersListPage";
import NotificationsPage from "./pages/account/NotificationsPage";
import SellerProductsPage from "./pages/seller/SellerProductsPage";
import SellerDashboardPage from "./pages/seller/SellerDashboardPage";
import SellerOrdersPage from "./pages/seller/SellerOrdersPage";
import SellerSettlementsPage from "./pages/seller/SellerSettlementsPage";
import AdminCategoriesPage from "./pages/admin/AdminCategoriesPage";
import AdminProductModerationPage from "./pages/admin/AdminProductModerationPage";
import AdminDashboardPage from "./pages/admin/AdminDashboardPage";
import AdminSellersPage from "./pages/admin/AdminSellersPage";
import AdminOrdersRefundsPage from "./pages/admin/AdminOrdersRefundsPage";
import AdminCommissionsPage from "./pages/admin/AdminCommissionsPage";
import AdminCouponsPage from "./pages/admin/AdminCouponsPage";
import AdminBannersPage from "./pages/admin/AdminBannersPage";
import AdminSiteSettingsPage from "./pages/admin/AdminSiteSettingsPage";
import AdminAuditLogsPage from "./pages/admin/AdminAuditLogsPage";

function Placeholder({ title }) {
  return (
    <div className="bg-white p-6 rounded-xl border border-slate-200">
      <h1 className="text-xl font-bold mb-2">{title}</h1>
      <p className="text-sm text-slate-600">Module scheduled for upcoming implementation phases.</p>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route element={<StorefrontLayout />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/products" element={<ProductListPage />} />
        <Route path="/c/:slug" element={<ProductListPage />} />
        <Route path="/p/:slug" element={<ProductDetailPage />} />
        <Route
          path="/cart"
          element={
            <ProtectedRoute allowedRoles={["CUSTOMER"]}>
              <CartPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/checkout"
          element={
            <ProtectedRoute allowedRoles={["CUSTOMER"]}>
              <CheckoutPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/account/orders/:orderNumber"
          element={
            <ProtectedRoute allowedRoles={["CUSTOMER"]}>
              <OrderConfirmationPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/account/orders"
          element={
            <ProtectedRoute allowedRoles={["CUSTOMER"]}>
              <OrdersListPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/account/wishlist"
          element={
            <ProtectedRoute allowedRoles={["CUSTOMER", "SELLER", "ADMIN"]}>
              <WishlistPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/account/notifications"
          element={
            <ProtectedRoute allowedRoles={["CUSTOMER", "SELLER", "ADMIN"]}>
              <NotificationsPage />
            </ProtectedRoute>
          }
        />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
        <Route
          path="/account/profile"
          element={
            <ProtectedRoute allowedRoles={["CUSTOMER", "SELLER", "ADMIN"]}>
              <ProfilePage />
            </ProtectedRoute>
          }
        />
      </Route>

      <Route
        path="/seller"
        element={
          <ProtectedRoute allowedRoles={["SELLER"]}>
            <SellerLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<SellerDashboardPage />} />
        <Route path="products" element={<SellerProductsPage />} />
        <Route path="orders" element={<SellerOrdersPage />} />
        <Route path="settlements" element={<SellerSettlementsPage />} />
      </Route>

      <Route
        path="/admin"
        element={
          <ProtectedRoute allowedRoles={["ADMIN"]}>
            <AdminLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<AdminDashboardPage />} />
        <Route path="sellers" element={<AdminSellersPage />} />
        <Route path="categories" element={<AdminCategoriesPage />} />
        <Route path="products" element={<AdminProductModerationPage />} />
        <Route path="orders" element={<AdminOrdersRefundsPage />} />
        <Route path="coupons" element={<AdminCouponsPage />} />
        <Route path="banners" element={<AdminBannersPage />} />
        <Route path="site-settings" element={<AdminSiteSettingsPage />} />
        <Route path="commissions" element={<AdminCommissionsPage />} />
        <Route path="audit-logs" element={<AdminAuditLogsPage />} />
      </Route>
    </Routes>
  );
}
