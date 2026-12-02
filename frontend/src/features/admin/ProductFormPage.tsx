import { useNavigate, useParams } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "../../lib/apiClient";
import { HairProductForm } from "../../components/HairProductForm";
import { LocalizedText } from "../../lib/i18n/LocalizedText";

function useAdminProduct(productId: string | undefined) {
  return useQuery({
    queryKey: ["admin-product", productId],
    enabled: !!productId,
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/admin/products/{product_id}", {
        params: { path: { product_id: productId! } },
      });
      if (error) throw error;
      return data;
    },
  });
}

export function AdminProductFormPage() {
  const { productId } = useParams<{ productId: string }>();
  const navigate = useNavigate();
  const { data: product, isLoading } = useAdminProduct(productId);

  if (productId && isLoading) return <div className="page"><LocalizedText>{"Loading product..."}</LocalizedText></div>;

  return (
    <HairProductForm
      mode="admin"
      productId={productId}
      product={product}
      onCreated={(newId) => navigate(`/admin/products/${newId}`)}
    />
  );
}
