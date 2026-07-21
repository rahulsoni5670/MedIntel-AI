'use client';

import { useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { MessageSquare, Sparkles } from 'lucide-react';
import MessageBubble from './MessageBubble';
import type { Message } from '@/types';

const SUGGESTIONS = [
  'What are the main findings of the uploaded study?',
  'Summarize the treatment recommendations.',
  'What patient populations were studied?',
  'What are the limitations mentioned in the paper?',
];

interface Props {
  messages: Message[];
  onSuggestion?: (text: string) => void;
}

export default function ChatWindow({ messages, onSuggestion }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const isEmpty = messages.length === 0;

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
      <AnimatePresence mode="wait">
        {isEmpty ? (
          <motion.div
            key="empty"
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="flex flex-col items-center justify-center h-full pt-16 gap-8"
          >
            {/* Icon */}
            <div
              className="w-20 h-20 rounded-2xl flex items-center justify-center"
              style={{
                background: 'linear-gradient(135deg, rgba(37,99,235,0.2) 0%, rgba(6,182,212,0.2) 100%)',
                border: '1px solid rgba(37,99,235,0.3)',
              }}
            >
              <Sparkles className="w-9 h-9" style={{ color: 'var(--accent)' }} />
            </div>

            <div className="text-center space-y-2">
              <h2 className="text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                Ask anything about your documents
              </h2>
              <p className="text-sm max-w-sm" style={{ color: 'var(--text-muted)' }}>
                Upload a PDF on the home page, then ask questions here. Answers are grounded in your documents.
              </p>
            </div>

            {/* Suggestion chips */}
            <div className="flex flex-col gap-2 w-full max-w-md">
              {SUGGESTIONS.map((s, i) => (
                <motion.button
                  key={i}
                  initial={{ opacity: 0, x: -12 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.1 + i * 0.07 }}
                  onClick={() => onSuggestion?.(s)}
                  className="text-left px-4 py-3 rounded-xl text-sm transition-all duration-200 flex items-center gap-2.5 group"
                  style={{
                    background: 'var(--card)',
                    border: '1px solid var(--border)',
                    color: 'var(--text-secondary)',
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.borderColor = 'rgba(37,99,235,0.5)';
                    e.currentTarget.style.color = 'var(--text-primary)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.borderColor = 'var(--border)';
                    e.currentTarget.style.color = 'var(--text-secondary)';
                  }}
                >
                  <MessageSquare className="w-4 h-4 shrink-0 opacity-50 group-hover:opacity-100 transition-opacity" />
                  {s}
                </motion.button>
              ))}
            </div>
          </motion.div>
        ) : (
          <motion.div key="messages" className="space-y-6">
            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
          </motion.div>
        )}
      </AnimatePresence>
      <div ref={bottomRef} />
    </div>
  );
}
