import { useNavigate, useParams } from "react-router";
import { useSupplierProduct } from "./hooks";
import { HairProductForm } from "../../components/HairProductForm";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

export function SupplierProductFormPage() {
  const { productId } = useParams<{ productId: string }>();
  const navigate = useNavigate();
  const { data: product, isLoading } = useSupplierProduct(productId);

  if (productId && isLoading) return <div className="page"><LocalizedText>{"Loading product..."}</LocalizedText></div>;

  return (
    <HairProductForm
      mode="supplier"
      productId={productId}
      product={product}
      onCreated={(newId) => navigate(`/supplier/products/${newId}`)}
    />
  );
}
