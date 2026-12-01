import { useEffect, useState } from "react";
import { Link } from "react-router";
import { CountryFlagSvg } from "./CountryFlagSvg";
import {
  useChatRealtime,
  useChatThreadMessages,
  useChatThreads,
  useCreateChatThread,
  useSendChatMessage,
} from "../features/chat/hooks";
import { useAuth } from "../lib/auth/useAuth";
import { useLocale } from "../lib/i18n/useLocale";

export interface OpenChatEventDetail {
  threadType?: "PRODUCT_NEGOTIATION" | "ORDER_FULFILMENT" | "SUPPORT_CONCIERGE";
  productId?: string;
  orderId?: string;
  countryCode?: string;
  subject?: string;
}

export function ChatWidget() {
  const { isAuthenticated } = useAuth();
  const { locale, dict, activeCountry, formatLocal, fmt } = useLocale();
  const [open, setOpen] = useState(false);
  const [selectedThreadId, setSelectedThreadId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [showOriginalIds, setShowOriginalIds] = useState<Record<string, boolean>>({});

  const { data: threads } = useChatThreads();
  const createThread = useCreateChatThread();
  const activeThreadId = selectedThreadId ?? threads?.[0]?.id ?? null;
  const { data: threadDetail } = useChatThreadMessages(open ? activeThreadId : null);
  const sendMessage = useSendChatMessage(activeThreadId);

  useChatRealtime(open ? activeThreadId : null);

  useEffect(() => {
    function handleOpenChat(ev: Event) {
      const detail = (ev as CustomEvent<OpenChatEventDetail>).detail ?? {};
      setOpen(true);
      if (!isAuthenticated) return;
      void createThread
        .mutateAsync({
          thread_type: detail.threadType ?? "PRODUCT_NEGOTIATION",
          product_id: detail.productId,
          order_id: detail.orderId,
          country_code: detail.countryCode ?? activeCountry.country_code,
          subject: detail.subject,
        })
        .then((res) => {
          if (res?.thread.id) setSelectedThreadId(res.thread.id);
        })
        .catch(() => undefined);
    }

    window.addEventListener("hiar:open-chat", handleOpenChat);
    return () => window.removeEventListener("hiar:open-chat", handleOpenChat);
  }, [isAuthenticated, createThread, activeCountry.country_code]);

  function handleSend(e: React.FormEvent) {
    e.preventDefault();
    const cleaned = draft.trim();
    if (!cleaned || !activeThreadId) return;
    sendMessage.mutate(
      { body: cleaned, source_language: locale },
      { onSuccess: () => setDraft("") },
    );
  }

  return (
    <>
      <button
        type="button"
        className="chat-fab no-print"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
        </svg>
        <span>{dict.chat.fabLabel}</span>
      </button>

      {open && (
        <aside className="chat-drawer no-print" aria-label={dict.chat.panelTitle}>
          <div className="chat-drawer__header">
            <div>
              <strong style={{ display: "block", fontSize: "0.92rem" }}>{dict.chat.panelTitle}</strong>
              <span className="chat-drawer__badge">{dict.chat.autoTranslateBadge}</span>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close chat"
              style={{ background: "transparent", border: "none", color: "#fff", cursor: "pointer", fontSize: "1.1rem" }}
            >
              ✕
            </button>
          </div>

          {!isAuthenticated ? (
            <div className="chat-drawer__body" style={{ justifyContent: "center", textAlign: "center" }}>
              <p className="muted">{dict.chat.loginRequired}</p>
              <Link to="/login" className="button-link" onClick={() => setOpen(false)}>
                {dict.nav.login}
              </Link>
            </div>
          ) : (
            <>
              <div style={{ padding: "0.45rem 0.7rem", borderBottom: "1px solid var(--border)", display: "flex", gap: "0.4rem", alignItems: "center", background: "#fff" }}>
                <CountryFlagSvg code={activeCountry.flag_code} width={18} height={12} />
                <select
                  aria-label="Select conversation"
                  value={activeThreadId ?? ""}
                  onChange={(e) => setSelectedThreadId(e.target.value)}
                  style={{ flex: 1, minWidth: 0, fontSize: "0.8rem" }}
                >
                  <option value="">-- Conversations --</option>
                  {threads?.map((t) => (
                    <option key={t.id} value={t.id}>
                      [{t.country_code}] {t.subject}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  style={{ fontSize: "0.75rem", padding: "0.25rem 0.5rem" }}
                  disabled={createThread.isPending}
                  onClick={() => {
                    void createThread
                      .mutateAsync({
                        thread_type: "SUPPORT_CONCIERGE",
                        country_code: activeCountry.country_code,
                      })
                      .then((res) => {
                        if (res?.thread.id) setSelectedThreadId(res.thread.id);
                      });
                  }}
                >
                  + Desk
                </button>
              </div>

              <div className="chat-drawer__body">
                {!activeThreadId || !threadDetail ? (
                  <div style={{ textAlign: "center", marginTop: "1.5rem" }}>
                    <p className="muted">{fmt(dict.chat.noThreads, { country: activeCountry.country_name })}</p>
                    <button
                      type="button"
                      disabled={createThread.isPending}
                      onClick={() => {
                        void createThread
                          .mutateAsync({
                            thread_type: "SUPPORT_CONCIERGE",
                            country_code: activeCountry.country_code,
                          })
                          .then((res) => {
                            if (res?.thread.id) setSelectedThreadId(res.thread.id);
                          });
                      }}
                    >
                      {fmt(dict.chat.startSupportBtn, { country: activeCountry.country_name })}
                    </button>
                  </div>
                ) : (
                  threadDetail.messages.map((m) => {
                    const showRaw = Boolean(showOriginalIds[m.id]);
                    const isTranslated = m.source_language !== locale && m.translated_text !== m.original_text;
                    return (
                      <div key={m.id} className={`chat-msg ${m.is_mine ? "chat-msg--mine" : ""}`}>
                        <div className="chat-msg__meta">
                          <strong>{m.sender_alias}</strong>
                          <span>{m.source_language.toUpperCase()}</span>
                        </div>
                        <div>{showRaw ? m.original_text : m.translated_text}</div>
                        {m.quoted_unit_price_usd && (
                          <div style={{ marginTop: "0.35rem", padding: "0.3rem 0.45rem", background: "#f0fdf4", borderRadius: 6, fontSize: "0.78rem", color: "#15803d" }}>
                            <strong>{dict.chat.officialQuote}:</strong> ${m.quoted_unit_price_usd} ({formatLocal(m.quoted_unit_price_usd)})
                            {m.quoted_moq ? ` · MOQ ${m.quoted_moq}` : ""}
                          </div>
                        )}
                        {isTranslated && (
                          <button
                            type="button"
                            className="chat-msg__translation-toggle"
                            onClick={() => setShowOriginalIds((prev) => ({ ...prev, [m.id]: !showRaw }))}
                          >
                            {showRaw
                              ? dict.chat.hideOriginal
                              : `${fmt(dict.chat.translatedFrom, { lang: m.source_language.toUpperCase() })} · ${dict.chat.showOriginal}`}
                          </button>
                        )}
                      </div>
                    );
                  })
                )}
              </div>

              {activeThreadId && (
                <form className="chat-drawer__composer" onSubmit={handleSend}>
                  <input
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    placeholder={dict.chat.placeholder}
                    disabled={sendMessage.isPending}
                  />
                  <button type="submit" disabled={sendMessage.isPending || !draft.trim()}>
                    {dict.chat.send}
                  </button>
                </form>
              )}
            </>
          )}
        </aside>
      )}
    </>
  );
}
