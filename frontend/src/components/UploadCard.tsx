'use client';

import { useCallback, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Upload,
  FileText,
  CheckCircle2,
  XCircle,
  Loader2,
  CloudUpload,
} from 'lucide-react';
import { uploadDocument } from '@/lib/api';
import type { IngestionResponse, UploadState } from '@/types';

interface Props {
  onSuccess?: (result: IngestionResponse) => void;
}

const MAX_SIZE_MB = 50;

export default function UploadCard({ onSuccess }: Props) {
  const [state, setState] = useState<UploadState>({ status: 'idle', progress: 0 });
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  function reset() {
    setState({ status: 'idle', progress: 0 });
    setSelectedFile(null);
  }

  async function processFile(file: File) {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setState({ status: 'error', progress: 0, error: 'Only PDF files are supported.' });
      return;
    }
    if (file.size > MAX_SIZE_MB * 1024 * 1024) {
      setState({ status: 'error', progress: 0, error: `File exceeds ${MAX_SIZE_MB} MB limit.` });
      return;
    }

    setSelectedFile(file);
    setState({ status: 'uploading', progress: 0 });

    try {
      const result = await uploadDocument(file, (pct) =>
        setState((prev) => ({ ...prev, progress: pct })),
      );
      setState({ status: 'success', progress: 100, result });
      onSuccess?.(result);
    } catch (err: unknown) {
      const msg =
        err instanceof Error ? err.message : 'Upload failed. Please try again.';
      setState({ status: 'error', progress: 0, error: msg });
    }
  }

  function handleDrop(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragActive(false);
    const file = e.dataTransfer.files[0];
    if (file) processFile(file);
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) processFile(file);
    e.target.value = '';
  }

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(true);
  }, []);

  const handleDragLeave = useCallback(() => setDragActive(false), []);

  const { status, progress, error, result } = state;

  return (
    <div
      className="w-full max-w-xl rounded-2xl overflow-hidden"
      style={{
        background: 'var(--card)',
        border: '1px solid var(--border)',
        boxShadow: '0 20px 60px rgba(0,0,0,0.3)',
      }}
    >
      {/* Drop zone */}
      <div
        id="upload-dropzone"
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        className="relative flex flex-col items-center gap-5 px-8 py-10 transition-all duration-300 cursor-pointer"
        style={{
          borderBottom: '1px solid var(--border)',
          background: dragActive
            ? 'rgba(37,99,235,0.08)'
            : 'transparent',
        }}
        onClick={() => document.getElementById('file-input')?.click()}
      >
        <input
          id="file-input"
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          onChange={handleFileChange}
          disabled={status === 'uploading'}
        />

        {/* Animated border on drag */}
        <AnimatePresence>
          {dragActive && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 rounded-2xl pointer-events-none"
              style={{
                border: '2px dashed rgba(37,99,235,0.6)',
                boxShadow: 'inset 0 0 40px rgba(37,99,235,0.05)',
              }}
            />
          )}
        </AnimatePresence>

        {/* Icon */}
        <motion.div
          animate={dragActive ? { scale: 1.08, y: -4 } : { scale: 1, y: 0 }}
          transition={{ type: 'spring', stiffness: 300, damping: 20 }}
          className="w-16 h-16 rounded-2xl flex items-center justify-center"
          style={{
            background: 'linear-gradient(135deg, rgba(37,99,235,0.15) 0%, rgba(6,182,212,0.15) 100%)',
            border: '1px solid rgba(37,99,235,0.25)',
          }}
        >
          <CloudUpload className="w-8 h-8" style={{ color: 'var(--accent)' }} />
        </motion.div>

        <div className="text-center space-y-1 pointer-events-none">
          <p className="font-semibold" style={{ color: 'var(--text-primary)' }}>
            {dragActive ? 'Drop to upload' : 'Drag & drop your PDF here'}
          </p>
          <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
            or click to browse · Max {MAX_SIZE_MB} MB
          </p>
        </div>

        {/* Upload button */}
        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          type="button"
          className="flex items-center gap-2 px-6 py-2.5 rounded-xl text-sm font-semibold text-white transition-all pointer-events-none"
          style={{
            background: 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)',
            boxShadow: '0 4px 16px rgba(37,99,235,0.3)',
          }}
        >
          <Upload className="w-4 h-4" />
          Upload PDF
        </motion.button>
      </div>

      {/* Status area */}
      <div className="px-8 py-5">
        <AnimatePresence mode="wait">
          {status === 'idle' && !selectedFile && (
            <motion.p
              key="idle"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="text-xs text-center"
              style={{ color: 'var(--text-muted)' }}
            >
              Supported: PDF · Extracts text, chunks, and embeds into vector DB
            </motion.p>
          )}

          {status === 'uploading' && (
            <motion.div
              key="uploading"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className="space-y-3"
            >
              <div className="flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin" style={{ color: 'var(--accent)' }} />
                <span className="text-sm" style={{ color: 'var(--text-secondary)' }}>
                  {selectedFile?.name && (
                    <span className="font-medium">{selectedFile.name}</span>
                  )} — Uploading…
                </span>
                <span className="ml-auto text-sm font-mono" style={{ color: 'var(--accent)' }}>
                  {progress}%
                </span>
              </div>

              {/* Progress bar */}
              <div
                className="h-1.5 rounded-full overflow-hidden"
                style={{ background: 'var(--border)' }}
              >
                <motion.div
                  className="h-full rounded-full"
                  style={{
                    background: 'linear-gradient(90deg, #2563EB, #06B6D4)',
                    width: `${progress}%`,
                  }}
                  transition={{ duration: 0.2 }}
                />
              </div>

              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                Extracting text, generating embeddings, storing in ChromaDB…
              </p>
            </motion.div>
          )}

          {status === 'success' && result && (
            <motion.div
              key="success"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className="space-y-3"
            >
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-5 h-5" style={{ color: 'var(--success)' }} />
                <span className="text-sm font-semibold" style={{ color: 'var(--success)' }}>
                  Document ingested successfully
                </span>
              </div>

              <div className="grid grid-cols-3 gap-3">
                {[
                  { label: 'File', value: result.filename.split('/').pop() ?? result.filename },
                  { label: 'Pages', value: result.pages_processed },
                  { label: 'Chunks', value: result.chunks_created },
                ].map(({ label, value }) => (
                  <div
                    key={label}
                    className="rounded-xl px-3 py-2 text-center"
                    style={{ background: 'rgba(16,185,129,0.08)', border: '1px solid rgba(16,185,129,0.2)' }}
                  >
                    <p className="text-xs" style={{ color: 'var(--text-muted)' }}>{label}</p>
                    <p className="text-sm font-semibold truncate" style={{ color: 'var(--success)' }} title={String(value)}>
                      {String(value)}
                    </p>
                  </div>
                ))}
              </div>

              <button
                onClick={reset}
                className="text-xs underline"
                style={{ color: 'var(--text-muted)' }}
              >
                Upload another
              </button>
            </motion.div>
          )}

          {status === 'error' && (
            <motion.div
              key="error"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className="space-y-2"
            >
              <div className="flex items-center gap-2">
                <XCircle className="w-5 h-5" style={{ color: 'var(--error)' }} />
                <span className="text-sm font-medium" style={{ color: 'var(--error)' }}>
                  Upload failed
                </span>
              </div>
              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                {error}
              </p>
              <button
                onClick={reset}
                className="text-xs underline"
                style={{ color: 'var(--accent)' }}
              >
                Try again
              </button>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
