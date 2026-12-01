import { useState } from "react";
import { CountryFlagSvg } from "../../components/CountryFlagSvg";
import { useLocale } from "../../lib/i18n/useLocale";
import {
  useChatRealtime,
  useChatThreadMessages,
  useChatThreads,
  useSendChatMessage,
} from "./hooks";

export function MessagesInboxPage() {
  const { locale, dict, formatLocal, fmt } = useLocale();
  const { data: threads, isLoading } = useChatThreads();
  const [selectedIdOverride, setSelectedIdOverride] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [quoteUsd, setQuoteUsd] = useState("");
  const [quoteMoq, setQuoteMoq] = useState("");
  const [showOriginalIds, setShowOriginalIds] = useState<Record<string, boolean>>({});

  const activeThreadId = selectedIdOverride ?? threads?.[0]?.id ?? null;
  const { data: detail } = useChatThreadMessages(activeThreadId);
  const sendMessage = useSendChatMessage(activeThreadId);

  useChatRealtime(activeThreadId);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const cleaned = draft.trim();
    if (!cleaned || !activeThreadId) return;
    sendMessage.mutate(
      {
        body: cleaned,
        source_language: locale,
        quoted_unit_price_usd: quoteUsd.trim() ? quoteUsd.trim() : null,
        quoted_moq: quoteMoq.trim() ? Number(quoteMoq.trim()) : null,
      },
      {
        onSuccess: () => {
          setDraft("");
          setQuoteUsd("");
          setQuoteMoq("");
        },
      },
    );
  }

  return (
    <div className="page">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
        <div>
          <h1 style={{ marginBottom: "0.2rem" }}>{dict.chat.inboxTitle}</h1>
          <p className="muted" style={{ margin: 0 }}>{dict.chat.autoTranslateBadge}</p>
        </div>
      </div>

      {isLoading ? (
        <p>Loading conversations...</p>
      ) : !threads || threads.length === 0 ? (
        <div className="callout">No customer or supplier conversations yet.</div>
      ) : (
        <div className="inbox-grid">
          <div className="callout" style={{ padding: "0.5rem", display: "flex", flexDirection: "column", gap: "0.35rem" }}>
            {threads.map((t) => {
              const isSelected = t.id === activeThreadId;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setSelectedIdOverride(t.id)}
                  style={{
                    textAlign: "left",
                    padding: "0.65rem",
                    borderRadius: 8,
                    border: isSelected ? "2px solid var(--accent)" : "1px solid var(--border)",
                    background: isSelected ? "#fff5f5" : "#fff",
                    color: "var(--ink)",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "0.4rem" }}>
                    <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem", fontSize: "0.82rem", fontWeight: 700 }}>
                      <CountryFlagSvg code={t.country_code} width={16} height={11} />
                      <span>{t.counterpart_alias}</span>
                    </span>
                    <span className="badge" style={{ fontSize: "0.68rem" }}>{t.thread_type.split("_")[0]}</span>
                  </div>
                  <div style={{ fontSize: "0.82rem", fontWeight: 600, marginTop: "0.2rem" }}>{t.subject}</div>
                  {t.last_message_preview && (
                    <div className="muted" style={{ fontSize: "0.76rem", marginTop: "0.15rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {t.last_message_preview}
                    </div>
                  )}
                </button>
              );
            })}
          </div>

          <div className="callout" style={{ padding: 0, display: "flex", flexDirection: "column", minHeight: 480 }}>
            {detail ? (
              <>
                <div style={{ padding: "0.85rem 1rem", borderBottom: "1px solid var(--border)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <strong style={{ display: "flex", alignItems: "center", gap: "0.45rem" }}>
                      <CountryFlagSvg code={detail.thread.country_code} width={20} height={14} />
                      <span>{detail.thread.subject}</span>
                    </strong>
                    <div className="muted" style={{ fontSize: "0.8rem" }}>
                      {detail.thread.counterpart_alias}
                      {detail.thread.order_number ? ` · Order ${detail.thread.order_number}` : ""}
                      {detail.thread.product_name ? ` · ${detail.thread.product_name}` : ""}
                    </div>
                  </div>
                  <span className="badge">{detail.thread.status}</span>
                </div>

                <div className="chat-drawer__body" style={{ flex: 1 }}>
                  {detail.messages.map((m) => {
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
                  })}
                </div>

                <form onSubmit={handleSubmit} style={{ borderTop: "1px solid var(--border)", padding: "0.75rem", display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                  <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                    <input
                      type="number"
                      step="0.01"
                      min="1"
                      placeholder="Quote USD (optional)"
                      value={quoteUsd}
                      onChange={(e) => setQuoteUsd(e.target.value)}
                      style={{ maxWidth: 180 }}
                    />
                    <input
                      type="number"
                      min="1"
                      placeholder="Quote MOQ (optional)"
                      value={quoteMoq}
                      onChange={(e) => setQuoteMoq(e.target.value)}
                      style={{ maxWidth: 170 }}
                    />
                  </div>
                  <div style={{ display: "flex", gap: "0.5rem" }}>
                    <input
                      value={draft}
                      onChange={(e) => setDraft(e.target.value)}
                      placeholder={dict.chat.placeholder}
                      style={{ flex: 1 }}
                    />
                    <button type="submit" disabled={sendMessage.isPending || !draft.trim()}>
                      {dict.chat.send}
                    </button>
                  </div>
                </form>
              </>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
