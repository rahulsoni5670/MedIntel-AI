'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useRouter } from 'next/navigation';
import { BookOpen, Zap, Shield, BarChart3, ArrowRight, FileText, ChevronRight } from 'lucide-react';
import UploadCard from '@/components/UploadCard';
import type { IngestionResponse, UploadedDocument } from '@/types';

const FEATURES = [
  {
    icon: Zap,
    title: 'Instant Answers',
    description: 'Ask questions in plain English. Get grounded, cited answers in seconds.',
    color: '#06B6D4',
  },
  {
    icon: Shield,
    title: 'Document-Grounded',
    description: 'Every answer cites the exact source passage and page number.',
    color: '#10B981',
  },
  {
    icon: BarChart3,
    title: 'Semantic Search',
    description: 'Vector embeddings find the most relevant content, not just keywords.',
    color: '#8B5CF6',
  },
];

export default function LandingPage() {
  const router = useRouter();
  const [documents, setDocuments] = useState<UploadedDocument[]>([]);

  function handleUploadSuccess(result: IngestionResponse) {
    const doc: UploadedDocument = {
      id: result.document_id,
      filename: result.filename,
      pages: result.pages_processed,
      chunks: result.chunks_created,
      uploadedAt: new Date(),
    };
    setDocuments((prev) => [doc, ...prev]);

    // Store in sessionStorage for use on chat page
    const existing: UploadedDocument[] = JSON.parse(
      sessionStorage.getItem('medintel_docs') ?? '[]',
    );
    sessionStorage.setItem(
      'medintel_docs',
      JSON.stringify([
        { ...doc, uploadedAt: doc.uploadedAt.toISOString() },
        ...existing,
      ]),
    );
  }

  return (
    <main
      className="relative min-h-screen overflow-x-hidden"
      style={{ background: 'var(--background)' }}
    >
      {/* ── Animated background orbs ── */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        <motion.div
          className="orb w-[600px] h-[600px] -top-40 -left-40"
          style={{ background: 'radial-gradient(circle, #2563EB, transparent)' }}
          animate={{ scale: [1, 1.08, 1], opacity: [0.12, 0.18, 0.12] }}
          transition={{ duration: 8, repeat: Infinity, ease: 'easeInOut' }}
        />
        <motion.div
          className="orb w-[500px] h-[500px] -bottom-32 -right-32"
          style={{ background: 'radial-gradient(circle, #06B6D4, transparent)' }}
          animate={{ scale: [1, 1.12, 1], opacity: [0.08, 0.15, 0.08] }}
          transition={{ duration: 10, repeat: Infinity, ease: 'easeInOut', delay: 2 }}
        />
        <motion.div
          className="orb w-[300px] h-[300px] top-1/3 left-1/2"
          style={{ background: 'radial-gradient(circle, #8B5CF6, transparent)' }}
          animate={{ scale: [1, 1.2, 1], opacity: [0.06, 0.1, 0.06] }}
          transition={{ duration: 12, repeat: Infinity, ease: 'easeInOut', delay: 4 }}
        />
      </div>

      <div className="relative z-10 flex flex-col items-center px-4 py-16 sm:py-24">
        {/* ── Hero ── */}
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center max-w-3xl mx-auto mb-16"
        >
          {/* Logo mark */}
          <motion.div
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.5 }}
            className="flex justify-center mb-6"
          >
            <div
              className="w-20 h-20 rounded-2xl flex items-center justify-center"
              style={{
                background: 'linear-gradient(135deg, #2563EB 0%, #06B6D4 100%)',
                boxShadow: '0 8px 32px rgba(37,99,235,0.35)',
              }}
            >
              <BookOpen className="w-10 h-10 text-white" />
            </div>
          </motion.div>

          {/* Badge */}
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-semibold mb-6"
            style={{
              background: 'rgba(6,182,212,0.1)',
              border: '1px solid rgba(6,182,212,0.25)',
              color: 'var(--accent)',
            }}
          >
            <Zap className="w-3.5 h-3.5" />
            Powered by Groq · RAG · ChromaDB
          </motion.div>

          {/* Title */}
          <motion.h1
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15 }}
            className="text-5xl sm:text-7xl font-bold tracking-tight mb-5"
          >
            <span className="gradient-text">MedIntel AI</span>
          </motion.h1>

          {/* Subtitle */}
          <motion.p
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.22 }}
            className="text-xl sm:text-2xl font-medium mb-4"
            style={{ color: 'var(--text-secondary)' }}
          >
            AI-powered Medical Research Assistant
          </motion.p>

          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.3 }}
            className="text-base max-w-lg mx-auto"
            style={{ color: 'var(--text-muted)' }}
          >
            Upload your medical PDFs and ask questions in plain English. Every answer is
            grounded in your documents with page-level citations.
          </motion.p>
        </motion.div>

        {/* ── Upload card ── */}
        <motion.div
          initial={{ opacity: 0, y: 24, scale: 0.97 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ delay: 0.35, duration: 0.5 }}
          className="w-full max-w-xl mb-8"
        >
          <UploadCard onSuccess={handleUploadSuccess} />
        </motion.div>

        {/* ── Recently uploaded ── */}
        <AnimatePresence>
          {documents.length > 0 && (
            <motion.div
              initial={{ opacity: 0, y: 12, height: 0 }}
              animate={{ opacity: 1, y: 0, height: 'auto' }}
              className="w-full max-w-xl mb-8 space-y-2"
            >
              <p className="text-xs font-semibold uppercase tracking-wider px-1" style={{ color: 'var(--text-muted)' }}>
                Uploaded this session
              </p>
              {documents.map((doc, i) => (
                <motion.div
                  key={doc.id}
                  initial={{ opacity: 0, x: -12 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className="flex items-center gap-3 px-4 py-3 rounded-xl"
                  style={{ background: 'var(--card)', border: '1px solid var(--border)' }}
                >
                  <FileText className="w-4 h-4 shrink-0" style={{ color: 'var(--primary)' }} />
                  <span className="text-sm flex-1 truncate" style={{ color: 'var(--text-secondary)' }}>
                    {doc.filename}
                  </span>
                  <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                    {doc.pages}p · {doc.chunks} chunks
                  </span>
                </motion.div>
              ))}
            </motion.div>
          )}
        </AnimatePresence>

        {/* ── Start researching CTA ── */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5 }}
          className="mb-24"
        >
          <motion.button
            whileHover={{ scale: 1.03 }}
            whileTap={{ scale: 0.97 }}
            onClick={() => router.push('/chat')}
            className="flex items-center gap-2.5 px-8 py-3.5 rounded-2xl text-sm font-semibold text-white transition-all"
            style={{
              background: 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)',
              boxShadow: '0 6px 24px rgba(37,99,235,0.35)',
            }}
          >
            Start Researching
            <ArrowRight className="w-4 h-4" />
          </motion.button>
          <p className="text-xs text-center mt-2" style={{ color: 'var(--text-muted)' }}>
            Upload a PDF first, then ask questions
          </p>
        </motion.div>

        {/* ── Feature cards ── */}
        <motion.section
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.55 }}
          className="grid grid-cols-1 sm:grid-cols-3 gap-4 w-full max-w-3xl"
          aria-label="Key features"
        >
          {FEATURES.map((f, i) => {
            const Icon = f.icon;
            return (
              <motion.div
                key={f.title}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.6 + i * 0.08 }}
                className="glass rounded-2xl p-5 flex flex-col gap-3 group hover:border-blue-500/30 transition-all duration-300"
                style={{ border: '1px solid var(--border)' }}
              >
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center"
                  style={{
                    background: `rgba(${f.color === '#06B6D4' ? '6,182,212' : f.color === '#10B981' ? '16,185,129' : '139,92,246'},0.12)`,
                    border: `1px solid rgba(${f.color === '#06B6D4' ? '6,182,212' : f.color === '#10B981' ? '16,185,129' : '139,92,246'},0.25)`,
                  }}
                >
                  <Icon className="w-5 h-5" style={{ color: f.color }} />
                </div>
                <div>
                  <h3 className="font-semibold text-sm mb-1" style={{ color: 'var(--text-primary)' }}>
                    {f.title}
                  </h3>
                  <p className="text-xs leading-relaxed" style={{ color: 'var(--text-muted)' }}>
                    {f.description}
                  </p>
                </div>
                <ChevronRight className="w-4 h-4 mt-auto opacity-0 group-hover:opacity-50 transition-opacity" style={{ color: 'var(--text-muted)' }} />
              </motion.div>
            );
          })}
        </motion.section>
      </div>
    </main>
  );
}
