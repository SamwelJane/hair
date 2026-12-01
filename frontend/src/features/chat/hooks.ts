import { useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "../../lib/apiClient";
import { tokenStore } from "../../lib/auth/tokenStore";
import { useAuth } from "../../lib/auth/useAuth";
import { useLocale } from "../../lib/i18n/useLocale";

export function useChatThreads() {
  const { isAuthenticated } = useAuth();
  const { locale } = useLocale();
  return useQuery({
    queryKey: ["chat-threads", locale],
    enabled: isAuthenticated,
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/chat/threads", {
        params: { query: { lang: locale } },
      });
      if (error) throw error;
      return data;
    },
    refetchInterval: 8000,
  });
}

export function useChatThreadMessages(threadId: string | null) {
  const { isAuthenticated } = useAuth();
  const { locale } = useLocale();
  return useQuery({
    queryKey: ["chat-thread", threadId, locale],
    enabled: isAuthenticated && !!threadId,
    queryFn: async () => {
      const { data, error } = await apiClient.GET("/chat/threads/{thread_id}/messages", {
        params: { path: { thread_id: threadId! }, query: { lang: locale } },
      });
      if (error) throw error;
      return data;
    },
    refetchInterval: 5000,
  });
}

export function useCreateChatThread() {
  const queryClient = useQueryClient();
  const { locale } = useLocale();
  return useMutation({
    mutationFn: async (payload: {
      thread_type?: "PRODUCT_NEGOTIATION" | "ORDER_FULFILMENT" | "SUPPORT_CONCIERGE";
      product_id?: string | null;
      order_id?: string | null;
      country_code?: string;
      subject?: string | null;
      initial_message?: string | null;
      source_language?: "en" | "fr" | "vi";
    }) => {
      const { data, error } = await apiClient.POST("/chat/threads", {
        params: { query: { lang: locale } },
        body: {
          thread_type: payload.thread_type ?? "PRODUCT_NEGOTIATION",
          product_id: payload.product_id ?? undefined,
          order_id: payload.order_id ?? undefined,
          country_code: payload.country_code ?? "KE",
          subject: payload.subject ?? undefined,
          initial_message: payload.initial_message ?? undefined,
          source_language: payload.source_language,
        },
      });
      if (error) throw error;
      return data;
    },
    onSuccess: (data) => {
      void queryClient.invalidateQueries({ queryKey: ["chat-threads"] });
      if (data?.thread.id) {
        void queryClient.invalidateQueries({ queryKey: ["chat-thread", data.thread.id] });
      }
    },
  });
}

export function useSendChatMessage(threadId: string | null) {
  const queryClient = useQueryClient();
  const { locale } = useLocale();
  return useMutation({
    mutationFn: async (payload: {
      body: string;
      source_language?: "en" | "fr" | "vi";
      quoted_unit_price_usd?: string | null;
      quoted_moq?: number | null;
    }) => {
      if (!threadId) throw new Error("No active thread");
      const { data, error } = await apiClient.POST("/chat/threads/{thread_id}/messages", {
        params: { path: { thread_id: threadId }, query: { lang: locale } },
        body: {
          body: payload.body,
          source_language: payload.source_language ?? locale,
          quoted_unit_price_usd: payload.quoted_unit_price_usd || undefined,
          quoted_moq: payload.quoted_moq || undefined,
        },
      });
      if (error) throw error;
      return data;
    },
    onSuccess: () => {
      if (threadId) {
        void queryClient.invalidateQueries({ queryKey: ["chat-thread", threadId] });
      }
      void queryClient.invalidateQueries({ queryKey: ["chat-threads"] });
    },
  });
}

export function useChatRealtime(threadId: string | null) {
  const { accessToken } = useAuth();
  const { locale } = useLocale();
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!threadId || !accessToken || typeof WebSocket === "undefined") return;
    const wsBase = tokenStore.apiBaseUrl.replace(/^http/, "ws");
    const url = `${wsBase}/chat/ws/${threadId}?token=${encodeURIComponent(accessToken)}&lang=${encodeURIComponent(locale)}`;
    let socket: WebSocket | null = null;
    try {
      socket = new WebSocket(url);
      socket.onmessage = () => {
        void queryClient.invalidateQueries({ queryKey: ["chat-thread", threadId] });
        void queryClient.invalidateQueries({ queryKey: ["chat-threads"] });
      };
    } catch {
      // Fall back cleanly to 5s query polling
    }
    return () => {
      try {
        socket?.close();
      } catch {
        // ignore
      }
    };
  }, [threadId, accessToken, locale, queryClient]);
}
