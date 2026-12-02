import { NavLink, Outlet } from "react-router";
import { CorridorToolbar } from "../components/CorridorToolbar";
import { useAuth } from "../lib/auth/useAuth";
import { useLocale } from "../lib/i18n/useLocale";

export function WarehouseLayout() {
  const { user, logout } = useAuth();
  const { dict, countries, fmt, t } = useLocale();

  const isRep = user?.role === "KENYA_OPS" || user?.role === "COUNTRY_REP";
  const repCountryName =
    countries.find((c) => c.country_code === (user?.assigned_country_code || "KE"))?.country_name ?? "Kenya";

  const links = isRep
    ? [
        { href: "/warehouse", label: "Dashboard", end: true },
        { href: "/warehouse/payments", label: dict.portal.countryPayments },
        { href: "/warehouse/external-shipments", label: "External Shipments" },
        { href: "/warehouse/packages", label: "Package Registry" },
        { href: "/warehouse/consolidations", label: "Consolidations" },
        { href: "/warehouse/customs", label: "Customs & Clearance" },
        { href: "/warehouse/exceptions", label: "Exceptions" },
        { href: "/warehouse/messages", label: dict.nav.messages },
      ]
    : [
        { href: "/warehouse", label: "Dashboard", end: true },
        { href: "/warehouse/receive", label: "Receive Package" },
        { href: "/warehouse/packages", label: "Package Registry" },
        { href: "/warehouse/external-shipments/new", label: "New External Shipment" },
        { href: "/warehouse/external-shipments", label: "External Shipments" },
        { href: "/warehouse/consolidation-queue", label: "Consolidation Queue" },
        { href: "/warehouse/consolidations", label: "Consolidations" },
        { href: "/warehouse/customs", label: "Customs" },
        { href: "/warehouse/exceptions", label: "Exceptions" },
        { href: "/warehouse/messages", label: dict.nav.messages },
      ];

  const portalTitle = isRep
    ? fmt(dict.portal.countryRepTitle, { country: repCountryName })
    : dict.portal.warehouseTitle;

  return (
    <div className="portal-shell">
      <aside className="portal-sidebar">
        <div className="portal-sidebar__brand">
          <span>Hiar Business</span>
          <small>{portalTitle}</small>
        </div>

        <CorridorToolbar compact />

        <nav className="portal-sidebar__nav" aria-label="Warehouse navigation">
          {links.map((link) => (
            <NavLink
              key={link.href}
              to={link.href}
              end={link.end}
              className={({ isActive }) =>
                ["portal-sidebar__link", isActive ? "portal-sidebar__link--active" : ""].join(" ").trim()
              }
            >
              {t(link.label)}
            </NavLink>
          ))}
        </nav>

        <div className="portal-sidebar__footer">
          <span className="portal-sidebar__user">{user?.email}</span>
          <span className="portal-sidebar__role">
            {user?.role}
            {user?.assigned_country_code ? ` (${user.assigned_country_code})` : ""}
          </span>
          <button type="button" className="portal-sidebar__signout" onClick={() => void logout()}>
            {dict.portal.signOut}
          </button>
        </div>
      </aside>

      <main className="portal-main">
        <Outlet />
      </main>
    </div>
  );
}
