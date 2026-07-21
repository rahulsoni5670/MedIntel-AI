'use client';

import { motion } from 'framer-motion';
import { User, Bot } from 'lucide-react';
import { cn, formatDate } from '@/lib/utils';
import SourceCard from './SourceCard';
import LoadingIndicator from './LoadingIndicator';
import type { Message } from '@/types';

interface Props {
  message: Message;
}

export default function MessageBubble({ message }: Props) {
  const isUser = message.role === 'user';

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: 'easeOut' }}
      className={cn('flex gap-3 w-full', isUser ? 'flex-row-reverse' : 'flex-row')}
    >
      {/* Avatar */}
      <div
        className={cn(
          'shrink-0 w-8 h-8 rounded-full flex items-center justify-center mt-1',
          isUser
            ? 'bg-blue-600'
            : 'border'
        )}
        style={
          isUser
            ? {}
            : { background: 'var(--card)', borderColor: 'var(--border)' }
        }
      >
        {isUser ? (
          <User className="w-4 h-4 text-white" />
        ) : (
          <Bot className="w-4 h-4" style={{ color: 'var(--accent)' }} />
        )}
      </div>

      {/* Bubble + sources */}
      <div className={cn('flex flex-col gap-2 max-w-[80%]', isUser && 'items-end')}>
        {/* Content bubble */}
        <div
          className={cn(
            'px-4 py-3 rounded-2xl text-sm leading-relaxed',
            isUser
              ? 'rounded-tr-sm text-white'
              : 'rounded-tl-sm'
          )}
          style={
            isUser
              ? {
                  background: 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)',
                }
              : {
                  background: 'var(--card)',
                  border: '1px solid var(--border)',
                  color: 'var(--text-primary)',
                }
          }
        >
          {message.isLoading ? (
            <LoadingIndicator />
          ) : (
            <p className="whitespace-pre-wrap break-words">{message.content}</p>
          )}
        </div>

        {/* Timestamp */}
        <span className="text-xs px-1" style={{ color: 'var(--text-muted)' }}>
          {formatDate(message.timestamp)}
        </span>

        {/* Sources */}
        {!message.isLoading && message.sources && message.sources.length > 0 && (
          <div className="flex flex-col gap-1.5 w-full mt-1">
            <span className="text-xs font-medium px-1" style={{ color: 'var(--text-muted)' }}>
              Sources
            </span>
            {message.sources.map((src, i) => (
              <SourceCard key={`${src.filename}-${src.page_number}-${i}`} source={src} index={i} />
            ))}
          </div>
        )}
      </div>
    </motion.div>
  );
}
