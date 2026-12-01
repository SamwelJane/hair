import { useState } from "react";
import { Link, Outlet, useNavigate } from "react-router";
import { ChatWidget } from "../components/ChatWidget";
import { CorridorToolbar } from "../components/CorridorToolbar";
import { useAuth } from "../lib/auth/useAuth";
import { useCart } from "../features/cart/hooks";
import { useLocale } from "../lib/i18n/useLocale";

const ADMIN_ROLES = ["ADMIN", "STAFF"];
const WAREHOUSE_PORTAL_ROLES = ["WAREHOUSE", "KENYA_OPS", "COUNTRY_REP"];

/** Storefront — top navigation bar.
 *
 * Whitelabeling rules (per spec):
 *  - No supplier names, supplier links, or "filter by supplier" anywhere
 *  - No internal fulfilment details visible to customers
 */
export function StorefrontLayout() {
  const { user, isAuthenticated, logout } = useAuth();
  const { dict, activeCountry } = useLocale();
  const { data: cart } = useCart();
  const itemCount = cart?.items.reduce((sum, i) => sum + i.quantity, 0) ?? 0;
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    navigate(search ? `/products?q=${encodeURIComponent(search)}` : "/products");
    setMenuOpen(false);
  }

  return (
    <div className="sf-shell">
      <header className="sf-topnav">
        <CorridorToolbar />
        <div className="sf-topnav__inner">
          <Link to="/" className="sf-topnav__brand">
            <span className="sf-topnav__brand-text">Hiar Business</span>
          </Link>

          <form className="sf-topnav__search" onSubmit={handleSearch}>
            <input
              type="search"
              placeholder={dict.nav.searchPlaceholder}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              aria-label={dict.nav.searchBtn}
            />
            <button type="submit" aria-label={dict.nav.searchBtn}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
            </button>
          </form>

          <nav className="sf-topnav__actions" aria-label="Site navigation">
            <Link to="/products">{dict.nav.shop}</Link>
            <Link to="/guides">{dict.nav.guides}</Link>
            <Link to="/track">{dict.nav.track}</Link>
            <Link to="/cart" aria-label={`${dict.nav.cart}, ${itemCount}`} style={{ display: "inline-flex", alignItems: "center", gap: "0.25rem" }}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><circle cx="9" cy="21" r="1"></circle><circle cx="20" cy="21" r="1"></circle><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"></path></svg>
              {itemCount > 0 && <span className="sf-topnav__badge">{itemCount}</span>}
            </Link>

            {isAuthenticated ? (
              <>
                {user?.role === "SUPPLIER" && <Link to="/supplier">{dict.nav.supplierPortal}</Link>}
                {user && WAREHOUSE_PORTAL_ROLES.includes(user.role) && <Link to="/warehouse">{dict.nav.warehouse}</Link>}
                {user && ADMIN_ROLES.includes(user.role) && <Link to="/admin">{dict.nav.admin}</Link>}
                <Link to="/account">{user?.name ?? dict.nav.account}</Link>
                <button type="button" className="sf-topnav__link-btn" onClick={() => void logout()}>
                  {dict.nav.logout}
                </button>
              </>
            ) : (
              <Link to="/login">{dict.nav.login}</Link>
            )}
          </nav>

          <button
            type="button"
            className="sf-topnav__hamburger"
            aria-label="Toggle menu"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((o) => !o)}
          >
            {menuOpen ? (
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
            ) : (
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><line x1="3" y1="12" x2="21" y2="12"></line><line x1="3" y1="6" x2="21" y2="6"></line><line x1="3" y1="18" x2="21" y2="18"></line></svg>
            )}
          </button>
        </div>

        {menuOpen && (
          <nav className="sf-topnav__mobile-drawer" aria-label="Mobile navigation">
            <form className="sf-topnav__search" onSubmit={handleSearch}>
              <input
                type="search"
                placeholder={dict.nav.searchPlaceholder}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <button type="submit">{dict.nav.searchBtn}</button>
            </form>
            <Link to="/products" onClick={() => setMenuOpen(false)}>{dict.nav.shop}</Link>
            <Link to="/guides" onClick={() => setMenuOpen(false)}>{dict.nav.guides}</Link>
            <Link to="/track" onClick={() => setMenuOpen(false)}>{dict.nav.track}</Link>
            <Link to="/cart" onClick={() => setMenuOpen(false)}>
              {dict.nav.cart}{itemCount > 0 ? ` (${itemCount})` : ""}
            </Link>
            {isAuthenticated ? (
              <>
                {user?.role === "SUPPLIER" && <Link to="/supplier" onClick={() => setMenuOpen(false)}>{dict.nav.supplierPortal}</Link>}
                {user && WAREHOUSE_PORTAL_ROLES.includes(user.role) && <Link to="/warehouse" onClick={() => setMenuOpen(false)}>{dict.nav.warehouse}</Link>}
                {user && ADMIN_ROLES.includes(user.role) && <Link to="/admin" onClick={() => setMenuOpen(false)}>{dict.nav.admin}</Link>}
                <Link to="/account" onClick={() => setMenuOpen(false)}>{dict.nav.myAccount}</Link>
                <button type="button" className="sf-topnav__link-btn" onClick={() => { void logout(); setMenuOpen(false); }}>
                  {dict.nav.logout}
                </button>
              </>
            ) : (
              <Link to="/login" onClick={() => setMenuOpen(false)}>{dict.nav.login}</Link>
            )}
          </nav>
        )}
      </header>

      <main className="sf-main">
        <Outlet />
      </main>

      <footer className="sf-footer">
        <div className="sf-footer__inner">
          <div className="sf-footer__col">
            <strong>Hiar Business</strong>
            <p>Vietnam → {activeCountry.country_name} ({activeCountry.currency_code})</p>
          </div>
          <div className="sf-footer__col">
            <strong>{dict.nav.shop}</strong>
            <Link to="/products">{dict.home.shopAll}</Link>
            <Link to="/products?category=wigs">Wigs</Link>
            <Link to="/products?category=extensions">Extensions</Link>
            <Link to="/products?category=bulk-hair">Bulk Hair</Link>
            <Link to="/products?category=hair-care">Hair Care</Link>
          </div>
          <div className="sf-footer__col">
            <strong>{dict.nav.guides}</strong>
            <Link to="/track">{dict.nav.track}</Link>
            <Link to="/guides">{dict.nav.guides}</Link>
            <Link to="/privacy">Privacy Notice</Link>
            <Link to="/terms">Terms of Service</Link>
            <Link to="/account">{dict.nav.myAccount}</Link>
          </div>
          <div className="sf-footer__col">
            <strong>{dict.corridor.localHub}</strong>
            <p>support@hiarbusiness.com</p>
            <p>{activeCountry.local_hub_address || activeCountry.local_hub_name}</p>
          </div>
        </div>
        <p className="sf-footer__copy">&copy; 2026 Hiar Business Ltd. All rights reserved.</p>
      </footer>
      <ChatWidget />
    </div>
  );
}
