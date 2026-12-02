import { Tabs } from "expo-router";
import { useLocale } from "../../lib/i18n/useLocale";

export default function TabsLayout() {
  const { t } = useLocale();
  return (
    <Tabs>
      <Tabs.Screen name="index" options={{ title: t("Shop") }} />
      <Tabs.Screen name="cart" options={{ title: t("Cart") }} />
      <Tabs.Screen name="orders" options={{ title: t("Orders") }} />
      <Tabs.Screen name="account" options={{ title: t("Account") }} />
    </Tabs>
  );
}
