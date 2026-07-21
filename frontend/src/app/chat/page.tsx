'use client';

import { useState, useCallback, useEffect } from 'react';
import { motion } from 'framer-motion';
import { v4 as uuidv4 } from 'uuid';
import Sidebar from '@/components/Sidebar';
import Navbar from '@/components/Navbar';
import ChatWindow from '@/components/ChatWindow';
import ChatInput from '@/components/ChatInput';
import { sendChat } from '@/lib/api';
import type { Message, UploadedDocument } from '@/types';

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [documents, setDocuments] = useState<UploadedDocument[]>([]);

  // Restore documents uploaded in the current session from sessionStorage
  useEffect(() => {
    try {
      const raw = sessionStorage.getItem('medintel_docs');
      if (raw) {
        const parsed = JSON.parse(raw) as Array<UploadedDocument & { uploadedAt: string }>;
        setDocuments(
          parsed.map((d) => ({ ...d, uploadedAt: new Date(d.uploadedAt) })),
        );
      }
    } catch {
      // ignore parse errors
    }
  }, []);

  const handleSend = useCallback(async (text: string) => {
    if (!text.trim() || isLoading) return;

    const userMsg: Message = {
      id: uuidv4(),
      role: 'user',
      content: text,
      timestamp: new Date(),
    };

    const loadingMsg: Message = {
      id: uuidv4(),
      role: 'assistant',
      content: '',
      timestamp: new Date(),
      isLoading: true,
    };

    setMessages((prev) => [...prev, userMsg, loadingMsg]);
    setIsLoading(true);

    try {
      const response = await sendChat(text);

      const assistantMsg: Message = {
        id: loadingMsg.id,
        role: 'assistant',
        content: response.answer,
        sources: response.sources,
        timestamp: new Date(),
        isLoading: false,
      };

      setMessages((prev) =>
        prev.map((m) => (m.id === loadingMsg.id ? assistantMsg : m)),
      );
    } catch (err: unknown) {
      const errMsg: Message = {
        id: loadingMsg.id,
        role: 'assistant',
        content:
          err instanceof Error
            ? `Error: ${err.message}`
            : 'Something went wrong. Please check the backend is running and try again.',
        timestamp: new Date(),
        isLoading: false,
      };
      setMessages((prev) =>
        prev.map((m) => (m.id === loadingMsg.id ? errMsg : m)),
      );
    } finally {
      setIsLoading(false);
    }
  }, [isLoading]);

  return (
    <div
      className="flex h-screen overflow-hidden"
      style={{ background: 'var(--background)' }}
    >
      {/* Sidebar */}
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        documents={documents}
      />

      {/* Main content */}
      <motion.div
        className="flex flex-col flex-1 min-w-0"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.3 }}
      >
        {/* Navbar */}
        <Navbar
          onMenuToggle={() => setSidebarOpen((o) => !o)}
          title="Medical Research Chat"
        />

        {/* Chat window */}
        <ChatWindow
          messages={messages}
          onSuggestion={(text) => handleSend(text)}
        />

        {/* Input */}
        <ChatInput
          onSend={handleSend}
          isLoading={isLoading}
          disabled={false}
        />
      </motion.div>
    </div>
  );
}
