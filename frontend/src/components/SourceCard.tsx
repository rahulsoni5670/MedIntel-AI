'use client';

import { FileText } from 'lucide-react';
import { motion } from 'framer-motion';
import { truncateFilename } from '@/lib/utils';
import type { Source } from '@/types';

export default function SourceCard({ source, index }: { source: Source; index: number }) {
  return (
    <motion.div
      initial={{ opacity: 0, x: -8 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.06 }}
      className="flex items-center gap-2.5 px-3 py-2 rounded-lg"
      style={{
        background: 'rgba(37, 99, 235, 0.08)',
        border: '1px solid rgba(37, 99, 235, 0.2)',
      }}
    >
      <FileText className="w-3.5 h-3.5 shrink-0" style={{ color: 'var(--accent)' }} />
      <span
        className="text-xs font-medium truncate"
        style={{ color: 'var(--text-secondary)' }}
        title={source.filename}
      >
        {truncateFilename(source.filename)}
      </span>
      <span
        className="ml-auto shrink-0 text-xs px-1.5 py-0.5 rounded-md font-mono"
        style={{
          background: 'rgba(6, 182, 212, 0.12)',
          color: 'var(--accent)',
          border: '1px solid rgba(6, 182, 212, 0.25)',
        }}
      >
        p.{source.page_number}
      </span>
    </motion.div>
  );
}
