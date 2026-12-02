import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "../lib/auth/AuthContext";
import { LocaleProvider } from "../lib/i18n/LocaleProvider";
import { useLocale } from "../lib/i18n/useLocale";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1 } },
});

export default function RootLayout() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <LocaleProvider>
          <LocalizedStack />
        </LocaleProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}

function LocalizedStack() {
  const { t } = useLocale();
  return <>
    <StatusBar style="auto" />
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Screen name="(tabs)" />
      <Stack.Screen name="login" options={{ headerShown: true, title: t("Log in") }} />
      <Stack.Screen name="register" options={{ headerShown: true, title: t("Create account") }} />
      <Stack.Screen name="checkout" options={{ headerShown: true, title: t("Checkout") }} />
      <Stack.Screen name="checkout-confirmation/[orderNumber]" options={{ headerShown: true, title: t("Order confirmed") }} />
      <Stack.Screen name="track/[trackingNumber]" options={{ headerShown: true, title: t("Track order") }} />
    </Stack>
  </>;
}
