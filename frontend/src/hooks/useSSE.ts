"use client";

import { useState, useCallback, useRef } from "react";
import { Citation, ChatMessage } from "@/types";

export function useSSE() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);  // FIXED: single <
  const [isStreaming, setIsStreaming] = useState(false);
  const abortRef = useRef(false);

  const sendMessage = useCallback(
    async (sessionId: string, content: string) => {
      setMessages((prev) => [
        ...prev,
        { role: "user", content, citations: [] },
      ]);

      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "", citations: [], isStreaming: true },
      ]);

      setIsStreaming(true);
      abortRef.current = false;

      let fullContent = "";
      const citations: Citation[] = [];

      try {
        const { streamChat } = await import("@/lib/api");
        await streamChat(
          sessionId,
          content,
          (token) => {
            if (abortRef.current) return;
            fullContent += token;
            setMessages((prev) => {
              const newMessages = [...prev];
              const last = newMessages[newMessages.length - 1];
              if (last.role === "assistant") {
                last.content = fullContent;
                last.isStreaming = true;
              }
              return newMessages;
            });
          },
          (citation) => {
            if (abortRef.current) return;
            citations.push(citation);
            setMessages((prev) => {
              const newMessages = [...prev];
              const last = newMessages[newMessages.length - 1];
              if (last.role === "assistant") {
                last.citations = [...citations];
              }
              return newMessages;
            });
          },
          () => {
            setMessages((prev) => {
              const newMessages = [...prev];
              const last = newMessages[newMessages.length - 1];
              if (last.role === "assistant") {
                last.isStreaming = false;
                last.citations = [...citations];
              }
              return newMessages;
            });
            setIsStreaming(false);
          }
        );
      } catch (err) {
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: "Sorry, something went wrong. Please try again.",
            citations: [],
            isStreaming: false,
          },
        ]);
        setIsStreaming(false);
      }
    },
    []
  );

  const stopStreaming = useCallback(() => {
    abortRef.current = true;
    setIsStreaming(false);
  }, []);

  const clearMessages = useCallback(() => {
    setMessages([]);
  }, []);

  return { messages, isStreaming, sendMessage, stopStreaming, clearMessages };
}