# MarketSphere — Project Intent & Architecture Overview

## 1. Project Vision & Intent
**MarketSphere** is a production-oriented, Flipkart-inspired E-Commerce web application built with a **Django REST Framework** backend and a **React + Tailwind CSS** frontend.

The application is designed to deliver:
- **Simple, Intuitive Customer Shopping:** Category browsing, live search autocomplete, faceted filters, multi-image product galleries with variants, persistent wishlist, server-validated shopping cart, Razorpay & Cash on Delivery (COD) checkout, real-time 5-step order tracking, and downloadable **PDF Tax Invoices**.
- **Complete Admin Manageability:** An all-in-one Admin Console (`/admin`) to manage Products, Categories/Subcategories, Order Approvals & Shipping, Refunds, Coupons, Homepage Promotional Banners, Header & Footer CMS (`SiteSettings`), Customers, and Audit Logs.
- **Enterprise-Grade Safety & Scalability:** Atomic inventory locking (`SELECT ... FOR UPDATE`), idempotent checkout & payment webhooks, server-side price/tax/shipping calculation, and role-based access control (RBAC).

---

## 2. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite, JavaScript, Tailwind CSS, React Router, Axios, Lucide Icons, `jsPDF` + `jspdf-autotable` |
| **Backend** | Python 3.12, Django 5.1, Django REST Framework, `djangorestframework-simplejwt`, `django-filter`, `drf-spectacular` |
| **Database & Cache** | PostgreSQL (Production / Docker), SQLite (Local Dev), Redis + Celery (Caching & Async Tasks) |
| **Payments** | Razorpay (Order creation, HMAC-SHA256 verification, idempotent webhooks) & Cash on Delivery (COD) |
| **Testing & QA** | Pytest + `pytest-django`, Vitest + React Testing Library, Playwright (Desktop & Mobile Chrome) |
| **Version Control** | Git & GitHub (`https://github.com/amandeep7079/marketsphere-ecommerce`) |

---

## 3. Core Functional Modules

### Customer Storefront (`frontend/src/pages/storefront/`, `account/`, `auth/`)
- **Authentication:** Registration, JWT Login/Logout (with refresh token blacklisting), Email Verification, Forgot/Reset Password, and Protected Profile.
- **Homepage & CMS:** Admin-managed Announcement Bar, Gradient Header & Category Navigation, Multi-Column Footer, Promotional Hero Image Slider, Best-Selling & Trending Product sections.
- **Discovery & Product Detail:** Search autocomplete (`/api/v1/products/suggestions/`), category/price/brand/stock filters, sorting, pagination, multi-image gallery synced with product variants, Related Products, Recently Viewed (`localStorage`), Wishlist heart toggle, and Verified Buyer Reviews.
- **Cart & Checkout:** Persistent Cart with server-side Subtotal, Coupon (`WELCOME10`), Shipping, and GST calculation; Address Book management; COD & Razorpay payment flows.
- **Orders & Tracking:** Order history (`/account/orders`), 5-step tracking timeline (`Placed → Approved → Packed → Shipped → Delivered`), Carrier & Tracking Number display, Cancel/Return actions, Notifications, and **PDF Invoice** download.

### Admin Console (`frontend/src/pages/admin/`)
- **Dashboard (`/admin`):** GMV, Orders, Customers, Pending Approvals, and Refunds analytics.
- **Orders & Refunds (`/admin/orders`):** Default **Pending Approval** queue; Admin can **Approve Order**, **Cancel** (restores inventory), **Pack**, **Ship** (with tracking #), and **Mark Delivered** (auto-notifies customer & marks COD as `PAID`).
- **Products & Categories (`/admin/products`, `/admin/categories`):** Create, edit/hide, approve, and delete products & hierarchical categories.
- **Promotions & CMS (`/admin/coupons`, `/admin/banners`, `/admin/site-settings`):** Manage discount coupons, homepage slider banners, and dynamic Header & Footer links/content.
- **Governance (`/admin/sellers`, `/admin/commissions`, `/admin/audit-logs`):** Customer active/block controls, commissions, and immutable audit logs.

---

## 4. Backend App Structure (`backend/apps/`)

| App | Responsibility |
| :--- | :--- |
| `users` | Custom `User` model (`CUSTOMER`, `SELLER`, `ADMIN`), `CustomerProfile`, `Address`, `AdminRole`, JWT auth, RBAC permissions |
| `catalog` | `Category`, `Product`, `ProductVariant`, `ProductImage`, search/filters, `seed_demo` management command |
| `inventory` | `Inventory` (`stock_reserved <= stock_on_hand` check constraint), `StockReservation`, `InventoryMovement` |
| `cart` | `Cart`, `CartItem`, `WishlistItem`, server-side `calculate_cart_summary` pricing engine |
| `promotions` | `Coupon`, `CouponUsage`, Admin Coupon CRUD |
| `orders` | `Order`, `SubOrder`, `OrderItem`, `Shipment`, `ReturnRequest`, atomic `create_checkout_order` |
| `payments` | `Payment`, `PaymentWebhookEvent`, `Refund`, Razorpay signature & webhook verification |
| `reviews` | `Review` (verified purchase check & product rating aggregation) |
| `notifications` | `Notification` (in-app order & status updates) |
| `cms` | `CMSBanner`, `SiteSettings` (Header, Announcement Bar & Footer configuration) |
| `sellers` | `SellerProfile`, `CommissionRule`, `SellerSettlement`, `TransactionLedger`, Admin order/refund APIs |
| `audit` | `AuditLog`, `AuditContextMiddleware`, `log_audit_event` |

---

## 5. Verification & Test Coverage
- **Backend (`pytest`):** 35 automated tests covering database constraints, auth & JWT blacklisting, catalog filters, cart pricing, checkout concurrency/idempotency, Razorpay signature & webhook verification, RBAC, and Admin management.
- **Frontend (`vitest`):** 5 component tests covering Cart, Checkout, and Dashboard flows.
- **End-to-End (`playwright`):** 4 Desktop & Mobile Chrome tests covering browsing, filtering, product detail, auth redirects, and mobile responsiveness.

---

## 6. Local Quick Start
```bash
# Backend (http://127.0.0.1:8000)
cd backend
.\.venv\Scripts\python.exe manage.py migrate --settings=config.settings.local
.\.venv\Scripts\python.exe manage.py seed_demo --settings=config.settings.local
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --settings=config.settings.local

# Frontend (http://127.0.0.1:5173)
cd frontend
npm run dev
```
**Demo Credentials (`DemoPass123!`):**
- Customer: `customer@marketsphere.local`
- Admin: `admin@marketsphere.local`
- Coupon: `WELCOME10`
