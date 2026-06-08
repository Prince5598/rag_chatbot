"use client";

import { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Send, Square, MessageSquare, Trash2, Bot, Sparkles } from "lucide-react";
import { ChatMessage } from "./ChatMessage";
import { useSSE } from "@/hooks/useSSE";
import { VideoMetadata } from "@/types";

interface ChatPanelProps {
  sessionId: string;
  videoA: VideoMetadata;
  videoB: VideoMetadata;
}

const SUGGESTIONS = [
  "Why did Video A get more engagement than Video B?",
  "What's the engagement rate of each?",
  "Who's the creator of Video B and what's their follower count?",
  "Which video title is more effective and why?",
  "Suggest improvements for B based on what worked in A",
];

export function ChatPanel({ sessionId, videoA, videoB }: ChatPanelProps) {
  const [input, setInput] = useState("");
  const { messages, isStreaming, sendMessage, stopStreaming, clearMessages } = useSSE();
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isStreaming]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;
    sendMessage(sessionId, input.trim());
    setInput("");
  };

  const handleSuggestion = (text: string) => {
    if (isStreaming) return;
    sendMessage(sessionId, text);
  };

  // Check if we're waiting for the first assistant response
  const isProcessing = isStreaming && messages.length > 0 && messages[messages.length - 1].role === "user";

  return (
    <motion.div
      initial={{ opacity: 0, x: 30 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.5, delay: 0.3 }}
      className="flex flex-col h-full bg-slate-900/50 backdrop-blur-xl border border-slate-700/50 rounded-2xl overflow-hidden"
    >
      {/* Header */}
      <div className="flex items-center justify-between px-5 py-4 border-b border-slate-700/50 bg-slate-800/30">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-red-500 to-orange-600 flex items-center justify-center">
            <Bot size={14} className="text-white" />
          </div>
          <div>
            <div className="text-white font-semibold text-sm">AI Analyst</div>
            <div className="text-slate-500 text-xs">
              {videoA.creator} vs {videoB.creator}
            </div>
          </div>
        </div>
        <motion.button
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.9 }}
          onClick={clearMessages}
          className="p-2 rounded-lg text-slate-500 hover:text-red-400 hover:bg-red-500/10 transition"
          title="Clear chat"
        >
          <Trash2 size={16} />
        </motion.button>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4 min-h-0">
        <AnimatePresence>
          {messages.length === 0 && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="space-y-3"
            >
              <div className="text-slate-500 text-sm text-center mb-4">
                Ask anything about these videos
              </div>
              {SUGGESTIONS.map((suggestion, i) => (
                <motion.button
                  key={i}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.1 }}
                  whileHover={{ scale: 1.02, x: 4 }}
                  onClick={() => handleSuggestion(suggestion)}
                  className="w-full text-left px-4 py-3 rounded-xl bg-slate-800/50 border border-slate-700/50 text-slate-300 text-sm hover:bg-slate-700/50 hover:border-red-500/30 transition-all"
                >
                  {suggestion}
                </motion.button>
              ))}
            </motion.div>
          )}

          {messages.map((msg, i) => (
            <ChatMessage key={i} message={msg} index={i} />
          ))}

          {/* Processing Animation */}
          {isProcessing && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex gap-3"
            >
              <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-slate-600 to-slate-700 flex items-center justify-center">
                <Bot size={14} className="text-white" />
              </div>
              <div className="flex-1 max-w-[85%]">
                <div className="bg-slate-800/80 border border-slate-700/50 rounded-2xl px-4 py-3">
                  <div className="flex items-center gap-3">
                    <motion.div
                      animate={{ rotate: 360 }}
                      transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
                    >
                      <Sparkles size={16} className="text-red-400" />
                    </motion.div>
                    <div className="flex flex-col gap-1">
                      <span className="text-sm text-slate-300 font-medium">Analyzing videos...</span>
                      <div className="flex items-center gap-1.5">
                        <div className="w-1.5 h-1.5 rounded-full bg-red-400 animate-pulse" />
                        <div className="w-1.5 h-1.5 rounded-full bg-orange-400 animate-pulse delay-100" />
                        <div className="w-1.5 h-1.5 rounded-full bg-red-400 animate-pulse delay-200" />
                        <span className="text-xs text-slate-500 ml-1">Retrieving chunks • Comparing metadata</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Input */}
      <div className="p-4 border-t border-slate-700/50 bg-slate-800/30">
        <form onSubmit={handleSubmit} className="flex items-center gap-2">
          <div className="flex-1 relative">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about engagement, titles, creators..."
              className="w-full bg-slate-800/80 border border-slate-700/50 rounded-xl px-4 py-3 text-white text-sm placeholder-slate-500 outline-none focus:border-red-500/50 focus:ring-1 focus:ring-red-500/20 transition-all"
              disabled={isStreaming}
            />
          </div>
          <motion.button
            type="submit"
            disabled={!input.trim() || isStreaming}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className={`p-3 rounded-xl flex items-center justify-center transition-all ${
              isStreaming
                ? "bg-red-500/20 text-red-400 border border-red-500/30"
                : "bg-gradient-to-r from-red-500 to-orange-600 text-white"
            }`}
            onClick={isStreaming ? stopStreaming : undefined}
          >
            {isStreaming ? <Square size={16} fill="currentColor" /> : <Send size={16} />}
          </motion.button>
        </form>
      </div>
    </motion.div>
  );
}