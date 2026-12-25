"use client";

import React, { useEffect, useState } from "react";
import { Check, Copy, Send, Sparkles, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { AIConversation, AIStatus, Website } from "@/lib/types";
import { Badge, ErrorBanner, PageHeader } from "@/components/ui";
import { useToast } from "@/components/ui/toast";

export default function AIAssistantPage() {
  const { pushToast } = useToast();
  const [status, setStatus] = useState<AIStatus | null>(null);
  const [websites, setWebsites] = useState<Website[]>([]);
  const [conversations, setConversations] = useState<AIConversation[]>([]);
  const [active, setActive] = useState<AIConversation | null>(null);
  const [websiteId, setWebsiteId] = useState<string>("");
  const [provider, setProvider] = useState("auto");
  const [prompt, setPrompt] = useState("");
  const [sending, setSending] = useState(false);
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [st, ws, convs] = await Promise.all([
        apiFetch<AIStatus>("/ai/status"),
        apiFetch<Website[]>("/websites"),
        apiFetch<AIConversation[]>("/ai/conversations"),
      ]);
      setStatus(st);
      setWebsites(ws);
      setConversations(convs);
      if (convs.length && !active) setActive(convs[0]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load AI assistant.");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim()) return;
    setSending(true);
    setError("");
    try {
      const conv = await apiFetch<AIConversation>("/ai/chat", {
        method: "POST",
        body: JSON.stringify({
          conversation_id: active?.id ?? null,
          website_id: websiteId ? Number(websiteId) : null,
          message: prompt,
          provider,
        }),
      });
      setPrompt("");
      setActive(conv);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI request failed.");
    } finally {
      setSending(false);
    }
  };

  const handleCopy = async (id: number, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      pushToast("Response copied to clipboard.", "success");
      setTimeout(() => setCopiedId(null), 1800);
    } catch {
      pushToast("Unable to copy text.", "error");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await apiFetch(`/ai/conversations/${id}`, { method: "DELETE" });
      if (active?.id === id) setActive(null);
      pushToast("Conversation deleted.", "info");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Delete failed.", "error");
    }
  };

  const quickPrompts = [
    "Create a 30-day genuine SEO growth plan for my website.",
    "Analyze my traffic authenticity and explain suspicious patterns.",
    "What content topics should I publish next?",
  ];

  return (
    <div>
      <PageHeader
        title="AI Growth Assistant"
        description="Ask about SEO improvements, traffic reports, content strategy, and conversion optimization grounded in your live metrics."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "AI Growth Assistant" }]}
        actions={
          status && (
            <div className="flex flex-wrap gap-1.5">
              <Badge variant="neutral">Ollama: {status.ollama_model}</Badge>
              <Badge variant={status.cloud_configured ? "success" : "neutral"}>
                Cloud AI: {status.cloud_configured ? status.cloud_model : "Not configured"}
              </Badge>
              <Badge variant="royal">Local Analyst: Ready</Badge>
            </div>
          )
        }
      />

      {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

      <div className="grid lg:grid-cols-4 gap-5">
        <div className="jw-card p-4 space-y-3 h-fit">
          <button
            onClick={() => setActive(null)}
            className="jw-btn-primary w-full py-2 text-xs"
          >
            + New conversation
          </button>
          <div className="space-y-1 max-h-96 overflow-y-auto">
            {conversations.map((c) => (
              <div
                key={c.id}
                className={`p-2 rounded-lg text-xs flex items-center justify-between gap-2 cursor-pointer border transition-colors ${
                  active?.id === c.id
                    ? "bg-[#EFF6FF] dark:bg-blue-950/60 border-blue-200 dark:border-blue-800"
                    : "border-transparent hover:bg-[var(--color-surface-muted)]"
                }`}
                onClick={() => setActive(c)}
              >
                <span className="truncate font-medium flex-1">{c.title}</span>
                <button
                  aria-label="Delete conversation"
                  onClick={(ev) => {
                    ev.stopPropagation();
                    handleDelete(c.id);
                  }}
                  className="text-red-500 hover:text-red-700"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-3 jw-card p-5 flex flex-col min-h-[540px]">
          <div className="flex flex-wrap gap-2 mb-4 pb-3 border-b border-[var(--color-border)]">
            <select aria-label="Website context" value={websiteId} onChange={(e) => setWebsiteId(e.target.value)} className="jw-input w-auto text-xs">
              <option value="">All websites context</option>
              {websites.map((w) => (
                <option key={w.id} value={w.id}>{w.name} ({w.domain})</option>
              ))}
            </select>
            <select aria-label="AI model provider" value={provider} onChange={(e) => setProvider(e.target.value)} className="jw-input w-auto text-xs">
              <option value="auto">Auto (Ollama → Cloud → Local Analyst)</option>
              <option value="ollama">Ollama (Local LLM)</option>
              <option value="cloud">Cloud AI Provider</option>
              <option value="local_analyst">Local Metrics Analyst</option>
            </select>
          </div>

          <div className="flex-1 overflow-y-auto space-y-4 mb-4 pr-1">
            {!active?.messages?.length ? (
              <div className="h-full flex flex-col items-center justify-center text-center gap-4 py-10">
                <div className="w-12 h-12 rounded-xl bg-[#EFF6FF] dark:bg-blue-950 text-[#2563EB] flex items-center justify-center border border-blue-100 dark:border-blue-900">
                  <Sparkles className="w-6 h-6" />
                </div>
                <p className="text-sm text-[var(--color-foreground-muted)] max-w-md">
                  Start a strategy session grounded in your live website, SEO, and genuine traffic data.
                </p>
                <div className="flex flex-wrap justify-center gap-2">
                  {quickPrompts.map((qp) => (
                    <button
                      key={qp}
                      onClick={() => setPrompt(qp)}
                      className="text-xs px-3 py-1.5 rounded-full border border-[var(--color-border-strong)] hover:bg-[var(--color-surface-muted)] transition-colors"
                    >
                      {qp}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              active.messages.map((m) => (
                <div
                  key={m.id}
                  className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[85%] rounded-xl px-4 py-3 text-xs leading-relaxed whitespace-pre-wrap ${
                      m.role === "user"
                        ? "bg-[#2563EB] text-white"
                        : "bg-[var(--color-surface-muted)] text-[var(--color-foreground)] border border-[var(--color-border)]"
                    }`}
                  >
                    {m.content}
                    {m.role === "assistant" && (
                      <div className="mt-2.5 pt-2 border-t border-[var(--color-border)] flex items-center justify-between gap-4 text-[10px] text-[var(--color-foreground-muted)]">
                        <span>Provider: {m.provider_used || "local_analyst"}</span>
                        <button
                          type="button"
                          onClick={() => handleCopy(m.id, m.content)}
                          className="inline-flex items-center gap-1 hover:text-[var(--color-foreground)] font-medium"
                        >
                          {copiedId === m.id ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                          {copiedId === m.id ? "Copied" : "Copy"}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>

          <form onSubmit={handleSend} className="flex gap-2">
            <input
              aria-label="Prompt input"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Ask about SEO, traffic quality, conversion growth..."
              className="jw-input flex-1"
              required
            />
            <button type="submit" disabled={sending} className="jw-btn-primary px-4 py-2 text-xs flex items-center gap-1.5">
              <Send className="w-3.5 h-3.5" />
              {sending ? "Thinking..." : "Send"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
