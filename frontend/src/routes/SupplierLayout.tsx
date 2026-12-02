import { NavLink, Outlet } from "react-router";
import { CorridorToolbar } from "../components/CorridorToolbar";
import { useAuth } from "../lib/auth/useAuth";
import { useLocale } from "../lib/i18n/useLocale";

export function SupplierLayout() {
  const { user, logout } = useAuth();
  const { dict, t } = useLocale();

  const links = [
    { href: "/supplier", label: "Dashboard", end: true },
    { href: "/supplier/orders", label: "Orders" },
    { href: "/supplier/products", label: "Products" },
    { href: "/supplier/guides", label: "Guides" },
    { href: "/supplier/promotions", label: "Promotions" },
    { href: "/supplier/messages", label: dict.nav.messages },
  ];

  return (
    <div className="portal-shell">
      <aside className="portal-sidebar">
        <div className="portal-sidebar__brand">
          <span>Hiar Business</span>
          <small>{dict.portal.supplierTitle}</small>
        </div>

        <CorridorToolbar compact />

        <nav className="portal-sidebar__nav" aria-label="Supplier navigation">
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
