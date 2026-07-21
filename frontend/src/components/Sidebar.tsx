'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { X, FileText, BookOpen, Clock, ChevronRight, Plus } from 'lucide-react';
import Link from 'next/link';
import { truncateFilename, formatDate } from '@/lib/utils';
import type { UploadedDocument } from '@/types';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  documents: UploadedDocument[];
}

export default function Sidebar({ isOpen, onClose, documents }: Props) {
  return (
    <>
      {/* Mobile backdrop */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            key="backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-20 lg:hidden"
            style={{ background: 'rgba(0,0,0,0.6)' }}
          />
        )}
      </AnimatePresence>

      {/* Sidebar panel */}
      <motion.aside
        initial={false}
        animate={{ x: isOpen ? 0 : '-100%' }}
        transition={{ type: 'spring', stiffness: 300, damping: 30 }}
        className="fixed inset-y-0 left-0 z-30 flex flex-col w-72 lg:static lg:translate-x-0 lg:flex"
        style={{
          background: 'var(--card)',
          borderRight: '1px solid var(--border)',
        }}
      >
        {/* Header */}
        <div
          className="flex items-center justify-between px-5 py-4"
          style={{ borderBottom: '1px solid var(--border)' }}
        >
          {/* Logo */}
          <Link href="/" className="flex items-center gap-2.5 group">
            <div
              className="w-8 h-8 rounded-lg flex items-center justify-center"
              style={{
                background: 'linear-gradient(135deg, #2563EB 0%, #06B6D4 100%)',
              }}
            >
              <BookOpen className="w-4 h-4 text-white" />
            </div>
            <span className="font-semibold text-sm gradient-text-blue">MedIntel AI</span>
          </Link>

          <button
            onClick={onClose}
            className="lg:hidden p-1.5 rounded-lg transition-colors"
            style={{ color: 'var(--text-muted)' }}
            onMouseEnter={(e) => (e.currentTarget.style.color = 'var(--text-primary)')}
            onMouseLeave={(e) => (e.currentTarget.style.color = 'var(--text-muted)')}
            aria-label="Close sidebar"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* New chat / Upload */}
        <div className="px-4 py-3">
          <Link
            href="/"
            className="flex items-center gap-2 w-full px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200"
            style={{
              background: 'linear-gradient(135deg, rgba(37,99,235,0.15) 0%, rgba(6,182,212,0.15) 100%)',
              border: '1px solid rgba(37,99,235,0.25)',
              color: 'var(--accent)',
            }}
          >
            <Plus className="w-4 h-4" />
            Upload new document
          </Link>
        </div>

        {/* Document list */}
        <div className="flex-1 overflow-y-auto px-4 pb-4">
          <p className="text-xs font-semibold uppercase tracking-wider mb-3 px-1" style={{ color: 'var(--text-muted)' }}>
            Documents ({documents.length})
          </p>

          {documents.length === 0 ? (
            <div className="flex flex-col items-center gap-3 mt-8 text-center">
              <div
                className="w-12 h-12 rounded-xl flex items-center justify-center"
                style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid var(--border)' }}
              >
                <FileText className="w-6 h-6" style={{ color: 'var(--text-muted)' }} />
              </div>
              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                No documents yet.{' '}
                <Link href="/" style={{ color: 'var(--accent)' }}>
                  Upload a PDF
                </Link>
              </p>
            </div>
          ) : (
            <div className="space-y-1.5">
              <AnimatePresence>
                {documents.map((doc, i) => (
                  <motion.div
                    key={doc.id}
                    initial={{ opacity: 0, x: -12 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className="group flex items-start gap-3 px-3 py-2.5 rounded-xl cursor-default transition-all duration-200"
                    style={{ border: '1px solid transparent' }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.background = 'rgba(255,255,255,0.04)';
                      e.currentTarget.style.borderColor = 'var(--border)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.background = 'transparent';
                      e.currentTarget.style.borderColor = 'transparent';
                    }}
                  >
                    <div
                      className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5"
                      style={{
                        background: 'rgba(37,99,235,0.12)',
                        border: '1px solid rgba(37,99,235,0.2)',
                      }}
                    >
                      <FileText className="w-4 h-4" style={{ color: 'var(--primary)' }} />
                    </div>

                    <div className="flex-1 min-w-0">
                      <p
                        className="text-xs font-medium leading-snug truncate"
                        style={{ color: 'var(--text-primary)' }}
                        title={doc.filename}
                      >
                        {truncateFilename(doc.filename, 22)}
                      </p>
                      <div className="flex items-center gap-2 mt-1">
                        <span
                          className="text-xs"
                          style={{ color: 'var(--text-muted)' }}
                        >
                          {doc.pages}p · {doc.chunks} chunks
                        </span>
                      </div>
                      <div className="flex items-center gap-1 mt-0.5">
                        <Clock className="w-3 h-3" style={{ color: 'var(--text-muted)' }} />
                        <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                          {formatDate(doc.uploadedAt)}
                        </span>
                      </div>
                    </div>

                    <ChevronRight className="w-3.5 h-3.5 shrink-0 opacity-0 group-hover:opacity-50 transition-opacity mt-1" style={{ color: 'var(--text-muted)' }} />
                  </motion.div>
                ))}
              </AnimatePresence>
            </div>
          )}
        </div>

        {/* Footer */}
        <div
          className="px-5 py-4"
          style={{ borderTop: '1px solid var(--border)' }}
        >
          <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
            Powered by Groq · RAG · ChromaDB
          </p>
        </div>
      </motion.aside>
    </>
  );
}
