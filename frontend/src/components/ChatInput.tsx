'use client';

import { useRef, useState, KeyboardEvent } from 'react';
import { motion } from 'framer-motion';
import { Send, Loader2 } from 'lucide-react';

interface Props {
  onSend: (text: string) => void;
  isLoading: boolean;
  disabled?: boolean;
}

const MAX_CHARS = 1024;

export default function ChatInput({ onSend, isLoading, disabled }: Props) {
  const [value, setValue] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const canSend = value.trim().length >= 3 && !isLoading && !disabled;

  function handleSend() {
    if (!canSend) return;
    onSend(value.trim());
    setValue('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      handleSend();
    }
  }

  function handleInput() {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = 'auto';
    ta.style.height = `${Math.min(ta.scrollHeight, 180)}px`;
  }

  const remaining = MAX_CHARS - value.length;

  return (
    <div
      className="px-4 pb-4 pt-3"
      style={{ borderTop: '1px solid var(--border)' }}
    >
      <div
        className="relative flex items-end gap-3 rounded-2xl px-4 py-3 transition-all duration-200"
        style={{
          background: 'var(--card)',
          border: '1px solid var(--border)',
        }}
        onFocus={(e) => {
          const el = e.currentTarget;
          el.style.borderColor = 'rgba(37,99,235,0.6)';
          el.style.boxShadow = '0 0 0 3px rgba(37,99,235,0.1)';
        }}
        onBlur={(e) => {
          if (!e.currentTarget.contains(e.relatedTarget)) {
            const el = e.currentTarget;
            el.style.borderColor = 'var(--border)';
            el.style.boxShadow = 'none';
          }
        }}
      >
        <textarea
          ref={textareaRef}
          id="chat-input"
          rows={1}
          placeholder="Ask a question about your documents… (Ctrl+Enter to send)"
          value={value}
          onChange={(e) => {
            if (e.target.value.length <= MAX_CHARS) setValue(e.target.value);
            handleInput();
          }}
          onKeyDown={handleKeyDown}
          disabled={isLoading || disabled}
          className="flex-1 resize-none bg-transparent text-sm outline-none leading-relaxed"
          style={{
            color: 'var(--text-primary)',
            maxHeight: '180px',
            minHeight: '24px',
          }}
        />

        <div className="flex items-center gap-3 shrink-0">
          {/* Character counter */}
          {value.length > 0 && (
            <motion.span
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-xs"
              style={{ color: remaining < 100 ? 'var(--warning)' : 'var(--text-muted)' }}
            >
              {remaining}
            </motion.span>
          )}

          {/* Send button */}
          <motion.button
            id="send-button"
            whileHover={canSend ? { scale: 1.05 } : {}}
            whileTap={canSend ? { scale: 0.95 } : {}}
            onClick={handleSend}
            disabled={!canSend}
            className="w-9 h-9 rounded-xl flex items-center justify-center transition-all duration-200"
            style={{
              background: canSend
                ? 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)'
                : 'var(--border)',
              cursor: canSend ? 'pointer' : 'not-allowed',
            }}
            aria-label="Send message"
          >
            {isLoading ? (
              <Loader2 className="w-4 h-4 text-white animate-spin" />
            ) : (
              <Send className="w-4 h-4 text-white" />
            )}
          </motion.button>
        </div>
      </div>

      <p className="text-xs mt-2 text-center" style={{ color: 'var(--text-muted)' }}>
        MedIntel AI answers only from uploaded documents · Not a substitute for medical advice
      </p>
    </div>
  );
}
