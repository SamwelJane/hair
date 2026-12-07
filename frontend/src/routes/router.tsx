import { createBrowserRouter } from "react-router";
import { lazyNamed, withSuspense } from "../components/lazyRoute";
import { StorefrontLayout } from "./StorefrontLayout";
import { SupplierLayout } from "./SupplierLayout";
import { AdminLayout } from "./AdminLayout";
import { WarehouseLayout } from "./WarehouseLayout";
import { RequireAuth } from "./RequireAuth";

// Storefront & Account
const HomePage = lazyNamed(() => import("../features/homepage/HomePage"), "HomePage");
const ProductsPage = lazyNamed(() => import("../features/catalog/ProductsPage"), "ProductsPage");
const ProductDetailPage = lazyNamed(() => import("../features/catalog/ProductDetailPage"), "ProductDetailPage");
const GuidesPage = lazyNamed(() => import("../features/guides/GuidesPage"), "GuidesPage");
const GuideTopicPage = lazyNamed(() => import("../features/guides/GuideTopicPage"), "GuideTopicPage");
const SupplierGuidesPage = lazyNamed(() => import("../features/guides/SupplierGuidePages"), "SupplierGuideManagementPage");
const SupplierGuideEditorPage = lazyNamed(() => import("../features/guides/SupplierGuidePages"), "SupplierGuideEditorPage");
const AdminGuidesPage = lazyNamed(() => import("../features/guides/AdminGuidePages"), "AdminGuideManagementPage");
const AdminGuideEditorPage = lazyNamed(() => import("../features/guides/AdminGuidePages"), "AdminGuideEditorPage");
const AdminLegalDocumentsPage = lazyNamed(() => import("../features/legal/AdminLegalDocumentsPage"), "AdminLegalDocumentsPage");
const CartPage = lazyNamed(() => import("../features/cart/CartPage"), "CartPage");
const CheckoutPage = lazyNamed(() => import("../features/checkout/CheckoutPage"), "CheckoutPage");
const ConfirmationPage = lazyNamed(() => import("../features/checkout/ConfirmationPage"), "ConfirmationPage");
const TrackingPage = lazyNamed(() => import("../features/tracking/TrackingPage"), "TrackingPage");
const LoginPage = lazyNamed(() => import("../features/auth/LoginPage"), "LoginPage");
const MfaSetupPage = lazyNamed(() => import("../features/auth/MfaSetupPage"), "MfaSetupPage");
const RegisterPage = lazyNamed(() => import("../features/auth/RegisterPage"), "RegisterPage");
const ForgotPasswordPage = lazyNamed(() => import("../features/auth/ForgotPasswordPage"), "ForgotPasswordPage");
const ResetPasswordPage = lazyNamed(() => import("../features/auth/ResetPasswordPage"), "ResetPasswordPage");
const AccountPage = lazyNamed(() => import("../features/account/AccountPage"), "AccountPage");
const OrdersPage = lazyNamed(() => import("../features/account/OrdersPage"), "OrdersPage");
const OrderDetailPage = lazyNamed(() => import("../features/account/OrderDetailPage"), "OrderDetailPage");
const AddressesPage = lazyNamed(() => import("../features/account/AddressesPage"), "AddressesPage");
const PrivacyPage = lazyNamed(() => import("../features/legal/PrivacyPage"), "PrivacyPage");
const TermsPage = lazyNamed(() => import("../features/legal/TermsPage"), "TermsPage");
const NotFoundPage = lazyNamed(() => import("../features/legal/NotFoundPage"), "NotFoundPage");

// Supplier
const SupplierDashboardPage = lazyNamed(() => import("../features/supplier/DashboardPage"), "SupplierDashboardPage");
const SupplierOrdersPage = lazyNamed(() => import("../features/supplier/OrdersPage"), "SupplierOrdersPage");
const SupplierProductsPage = lazyNamed(() => import("../features/supplier/ProductsPage"), "SupplierProductsPage");
const SupplierProductFormPage = lazyNamed(() => import("../features/supplier/ProductFormPage"), "SupplierProductFormPage");
const SupplierPromotionsPage = lazyNamed(() => import("../features/supplier/PromotionsPage"), "SupplierPromotionsPage");

// Admin
const AdminDashboardPage = lazyNamed(() => import("../features/admin/DashboardPage"), "AdminDashboardPage");
const AdminOrdersPage = lazyNamed(() => import("../features/admin/OrdersPage"), "AdminOrdersPage");
const AdminOrderDetailPage = lazyNamed(() => import("../features/admin/OrderDetailPage"), "AdminOrderDetailPage");
const AdminProductsPage = lazyNamed(() => import("../features/admin/ProductsPage"), "AdminProductsPage");
const AdminProductFormPage = lazyNamed(() => import("../features/admin/ProductFormPage"), "AdminProductFormPage");
const AdminCategoriesPage = lazyNamed(() => import("../features/admin/CategoriesPage"), "AdminCategoriesPage");
const AdminHomepageBannersPage = lazyNamed(() => import("../features/admin/HomepageBannersPage"), "AdminHomepageBannersPage");
const AdminHomepageProductPlacementsPage = lazyNamed(
  () => import("../features/admin/HomepageProductPlacementsPage"),
  "AdminHomepageProductPlacementsPage",
);
const AdminSuppliersPage = lazyNamed(() => import("../features/admin/SuppliersPage"), "AdminSuppliersPage");
const AdminSupplierDetailPage = lazyNamed(() => import("../features/admin/SupplierDetailPage"), "AdminSupplierDetailPage");
const AdminPromotionsPage = lazyNamed(() => import("../features/admin/PromotionsPage"), "AdminPromotionsPage");
const AdminReturnsPage = lazyNamed(() => import("../features/admin/ReturnsPage"), "AdminReturnsPage");
const AdminReviewsPage = lazyNamed(() => import("../features/admin/ReviewsPage"), "AdminReviewsPage");
const AdminPaymentsPage = lazyNamed(() => import("../features/admin/PaymentsPage"), "AdminPaymentsPage");
const AdminUsersPage = lazyNamed(() => import("../features/admin/UsersPage"), "AdminUsersPage");
const AdminPrivacyRequestsPage = lazyNamed(() => import("../features/admin/PrivacyRequestsPage"), "AdminPrivacyRequestsPage");
const AdminAnalyticsPage = lazyNamed(() => import("../features/admin/AnalyticsPage"), "AdminAnalyticsPage");
const AdminAuditLogsPage = lazyNamed(() => import("../features/admin/AuditLogsPage"), "AdminAuditLogsPage");
const AdminExchangeRatePage = lazyNamed(() => import("../features/admin/settings/ExchangeRatePage"), "AdminExchangeRatePage");
const AdminPricingSettingsPage = lazyNamed(() => import("../features/admin/settings/PricingSettingsPage"), "AdminPricingSettingsPage");
const AdminShippingRulesPage = lazyNamed(() => import("../features/admin/settings/ShippingRulesPage"), "AdminShippingRulesPage");
const AdminDiscountCodesPage = lazyNamed(() => import("../features/admin/settings/DiscountCodesPage"), "AdminDiscountCodesPage");
const AdminHubLocationsPage = lazyNamed(() => import("../features/admin/HubLocationsPage"), "HubLocationsPage");

// Warehouse & Kenya Ops
const WarehouseDashboardPage = lazyNamed(() => import("../features/warehouse/DashboardPage"), "WarehouseDashboardPage");
const ReceivePackagePage = lazyNamed(() => import("../features/warehouse/ReceivePackagePage"), "ReceivePackagePage");
const ExternalShipmentFormPage = lazyNamed(() => import("../features/warehouse/ExternalShipmentFormPage"), "ExternalShipmentFormPage");
const ExternalShipmentsListPage = lazyNamed(() => import("../features/warehouse/ExternalShipmentsListPage"), "ExternalShipmentsListPage");
const ExternalShipmentDetailPage = lazyNamed(() => import("../features/warehouse/ExternalShipmentDetailPage"), "ExternalShipmentDetailPage");
const PackageRegistryPage = lazyNamed(() => import("../features/warehouse/PackageRegistryPage"), "PackageRegistryPage");
const PackageDetailPage = lazyNamed(() => import("../features/warehouse/PackageDetailPage"), "PackageDetailPage");
const ConsolidationQueuePage = lazyNamed(() => import("../features/warehouse/ConsolidationQueuePage"), "ConsolidationQueuePage");
const ConsolidationsListPage = lazyNamed(() => import("../features/warehouse/ConsolidationsListPage"), "ConsolidationsListPage");
const ConsolidationDetailPage = lazyNamed(() => import("../features/warehouse/ConsolidationDetailPage"), "ConsolidationDetailPage");
const CustomsQueuePage = lazyNamed(() => import("../features/warehouse/CustomsQueuePage"), "CustomsQueuePage");
const CustomsDeclarationDetailPage = lazyNamed(() => import("../features/warehouse/CustomsDeclarationDetailPage"), "CustomsDeclarationDetailPage");
const CountryPaymentsPage = lazyNamed(() => import("../features/warehouse/CountryPaymentsPage"), "CountryPaymentsPage");
const MessagesInboxPage = lazyNamed(() => import("../features/chat/MessagesInboxPage"), "MessagesInboxPage");

const WarehouseExceptionsPage = lazyNamed(() => import("../features/exceptions/ExceptionsQueuePage"), "WarehouseExceptionsPage");
const AdminExceptionsPage = lazyNamed(() => import("../features/exceptions/ExceptionsQueuePage"), "AdminExceptionsPage");

const SUPPLIER_ROLES = ["SUPPLIER"] as const;
const ADMIN_ROLES = ["ADMIN", "STAFF"] as const;
const WAREHOUSE_PORTAL_ROLES = ["WAREHOUSE", "KENYA_OPS", "COUNTRY_REP"] as const;

export const router = createBrowserRouter([
  {
    path: "mfa-setup",
    element: <RequireAuth>{withSuspense(<MfaSetupPage />)}</RequireAuth>,
  },
  {
    element: <StorefrontLayout />,
    children: [
      { index: true, element: withSuspense(<HomePage />) },
      { path: "products", element: withSuspense(<ProductsPage />) },
      { path: "products/:slug", element: withSuspense(<ProductDetailPage />) },
      { path: "guides", element: withSuspense(<GuidesPage />) },
      { path: "guides/:slug", element: withSuspense(<GuideTopicPage />) },
      { path: "cart", element: withSuspense(<CartPage />) },
      { path: "checkout", element: withSuspense(<CheckoutPage />) },
      { path: "checkout/confirmation/:orderNumber", element: withSuspense(<ConfirmationPage />) },
      { path: "track", element: withSuspense(<TrackingPage />) },
      { path: "track/:trackingNumber", element: withSuspense(<TrackingPage />) },
      { path: "login", element: withSuspense(<LoginPage />) },
      { path: "register", element: withSuspense(<RegisterPage />) },
      { path: "forgot-password", element: withSuspense(<ForgotPasswordPage />) },
      { path: "reset-password", element: withSuspense(<ResetPasswordPage />) },
      { path: "privacy", element: withSuspense(<PrivacyPage />) },
      { path: "terms", element: withSuspense(<TermsPage />) },
      { path: "account", element: <RequireAuth>{withSuspense(<AccountPage />)}</RequireAuth> },
      { path: "account/orders", element: <RequireAuth>{withSuspense(<OrdersPage />)}</RequireAuth> },
      { path: "account/orders/:orderNumber", element: <RequireAuth>{withSuspense(<OrderDetailPage />)}</RequireAuth> },
      { path: "account/addresses", element: <RequireAuth>{withSuspense(<AddressesPage />)}</RequireAuth> },
      { path: "*", element: withSuspense(<NotFoundPage />) },
    ],
  },
  {
    path: "supplier",
    element: <RequireAuth roles={SUPPLIER_ROLES}><SupplierLayout /></RequireAuth>,
    children: [
      { index: true, element: withSuspense(<SupplierDashboardPage />) },
      { path: "orders", element: withSuspense(<SupplierOrdersPage />) },
      { path: "products", element: withSuspense(<SupplierProductsPage />) },
      { path: "products/new", element: withSuspense(<SupplierProductFormPage />) },
      { path: "products/:productId", element: withSuspense(<SupplierProductFormPage />) },
      { path: "promotions", element: withSuspense(<SupplierPromotionsPage />) },
      { path: "guides", element: withSuspense(<SupplierGuidesPage />) },
      { path: "guides/new", element: withSuspense(<SupplierGuideEditorPage />) },
      { path: "guides/:guideId", element: withSuspense(<SupplierGuideEditorPage />) },
      { path: "messages", element: withSuspense(<MessagesInboxPage />) },
    ],
  },
  {
    path: "admin",
    element: <RequireAuth roles={ADMIN_ROLES}><AdminLayout /></RequireAuth>,
    children: [
      { index: true, element: withSuspense(<AdminDashboardPage />) },
      { path: "orders", element: withSuspense(<AdminOrdersPage />) },
      { path: "orders/:orderId", element: withSuspense(<AdminOrderDetailPage />) },
      { path: "products", element: withSuspense(<AdminProductsPage />) },
      { path: "products/new", element: withSuspense(<AdminProductFormPage />) },
      { path: "products/:productId", element: withSuspense(<AdminProductFormPage />) },
      { path: "guides", element: withSuspense(<AdminGuidesPage />) },
      { path: "guides/new", element: withSuspense(<AdminGuideEditorPage />) },
      { path: "guides/:guideId", element: withSuspense(<AdminGuideEditorPage />) },
      { path: "legal-documents", element: withSuspense(<AdminLegalDocumentsPage />) },
      { path: "categories", element: withSuspense(<AdminCategoriesPage />) },
      { path: "homepage/banners", element: withSuspense(<AdminHomepageBannersPage />) },
      { path: "homepage/products", element: withSuspense(<AdminHomepageProductPlacementsPage />) },
      { path: "suppliers", element: withSuspense(<AdminSuppliersPage />) },
      { path: "suppliers/:supplierId", element: withSuspense(<AdminSupplierDetailPage />) },
      { path: "promotions", element: withSuspense(<AdminPromotionsPage />) },
      { path: "exceptions", element: withSuspense(<AdminExceptionsPage />) },
      { path: "returns", element: withSuspense(<AdminReturnsPage />) },
      { path: "reviews", element: withSuspense(<AdminReviewsPage />) },
      { path: "payments", element: withSuspense(<AdminPaymentsPage />) },
      { path: "messages", element: withSuspense(<MessagesInboxPage />) },
      { path: "users", element: withSuspense(<AdminUsersPage />) },
      { path: "privacy/requests", element: withSuspense(<AdminPrivacyRequestsPage />) },
      { path: "analytics", element: withSuspense(<AdminAnalyticsPage />) },
      { path: "audit-logs", element: withSuspense(<AdminAuditLogsPage />) },
      { path: "settings/exchange-rate", element: withSuspense(<AdminExchangeRatePage />) },
      { path: "settings/pricing", element: withSuspense(<AdminPricingSettingsPage />) },
      { path: "settings/shipping-rules", element: withSuspense(<AdminShippingRulesPage />) },
      { path: "settings/hub-locations", element: withSuspense(<AdminHubLocationsPage />) },
      { path: "settings/discount-codes", element: withSuspense(<AdminDiscountCodesPage />) },
    ],
  },
  {
    path: "warehouse",
    element: <RequireAuth roles={WAREHOUSE_PORTAL_ROLES}><WarehouseLayout /></RequireAuth>,
    children: [
      { index: true, element: withSuspense(<WarehouseDashboardPage />) },
      { path: "receive", element: withSuspense(<ReceivePackagePage />) },
      { path: "external-shipments/new", element: withSuspense(<ExternalShipmentFormPage />) },
      { path: "external-shipments", element: withSuspense(<ExternalShipmentsListPage />) },
      { path: "external-shipments/:shipmentId", element: withSuspense(<ExternalShipmentDetailPage />) },
      { path: "packages", element: withSuspense(<PackageRegistryPage />) },
      { path: "packages/:packageId", element: withSuspense(<PackageDetailPage />) },
      { path: "consolidation-queue", element: withSuspense(<ConsolidationQueuePage />) },
      { path: "consolidations", element: withSuspense(<ConsolidationsListPage />) },
      { path: "consolidations/:consolidationId", element: withSuspense(<ConsolidationDetailPage />) },
      { path: "customs", element: withSuspense(<CustomsQueuePage />) },
      { path: "customs/:declarationId", element: withSuspense(<CustomsDeclarationDetailPage />) },
      { path: "payments", element: withSuspense(<CountryPaymentsPage />) },
      { path: "messages", element: withSuspense(<MessagesInboxPage />) },
      { path: "exceptions", element: withSuspense(<WarehouseExceptionsPage />) },
    ],
  },
]);
