import type { ReactNode } from "react";
import { useLocale } from "./useLocale";

export function LocalizedText({ children }: { children: ReactNode }) {
  const { t } = useLocale();
  return typeof children === "string" ? t(children) : children;
}
