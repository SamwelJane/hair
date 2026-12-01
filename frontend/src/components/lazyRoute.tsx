import { lazy, Suspense, type ComponentType, type ReactNode } from "react";

export function lazyNamed<T extends Record<string, ComponentType<object>>>(
  loader: () => Promise<T>,
  exportName: keyof T,
) {
  return lazy(async () => {
    const mod = await loader();
    return { default: mod[exportName] };
  });
}

export function withSuspense(node: ReactNode) {
  return <Suspense fallback={<div className="page">Loading...</div>}>{node}</Suspense>;
}
