import { Link } from "react-router";
import { useLocale } from "../../lib/i18n/useLocale";
import { useCart, useRemoveCartItem, useUpdateCartItem } from "./hooks";

export function CartPage() {
  const { dict, activeCountry, formatLocal, fmt } = useLocale();
  const { data: cart, isLoading } = useCart();
  const updateItem = useUpdateCartItem();
  const removeItem = useRemoveCartItem();

  if (isLoading) return <div className="page">Loading cart...</div>;
  if (!cart || cart.items.length === 0) {
    return (
      <div className="page">
        <h1>{dict.cart.title}</h1>
        <p>{dict.cart.empty} <Link to="/products">{dict.cart.browseShop}</Link></p>
      </div>
    );
  }

  const total = cart.items.reduce((sum, item) => sum + Number(item.unit_price_usd) * item.quantity, 0);
  const updateErrorDetail =
    updateItem.isError && typeof updateItem.error === "object" && updateItem.error && "detail" in updateItem.error
      ? String((updateItem.error as { detail: unknown }).detail)
      : updateItem.isError
        ? "Could not update item quantity."
        : null;

  return (
    <div className="page">
      <h1>{dict.cart.title}</h1>
      {updateErrorDetail && <p className="error">{updateErrorDetail}</p>}
      <ul className="cart-list">
        {cart.items.map((item) => (
          <li key={item.id} className="cart-item">
            {item.image_url && <img src={item.image_url} alt={item.name} />}
            <div className="cart-item-info">
              <Link to={`/products/${item.slug}`}>{item.name}</Link>
              {item.variant_label && <p className="muted">{item.variant_label}</p>}
              <p>${item.unit_price_usd} ({formatLocal(item.unit_price_usd)})</p>
            </div>
            <input
              type="number"
              min={1}
              max={50}
              value={item.quantity}
              onChange={(e) => updateItem.mutate({ itemId: item.id, quantity: Number(e.target.value) || 1 })}
            />
            <button type="button" onClick={() => removeItem.mutate(item.id)}>{dict.cart.remove}</button>
          </li>
        ))}
      </ul>
      <p className="muted">{fmt(dict.cart.estimatedShipping, { country: activeCountry.country_name })}</p>
      <p className="cart-total">
        ${total.toFixed(2)} ({formatLocal(total)})
      </p>
      <Link to="/checkout" className="button-link">
        {fmt(dict.cart.proceedCheckout, { country: activeCountry.country_name })}
      </Link>
    </div>
  );
}
