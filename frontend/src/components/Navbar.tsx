'use client';

import { Menu, BookOpen, Wifi, WifiOff } from 'lucide-react';
import Link from 'next/link';
import { useState, useEffect } from 'react';

interface Props {
  onMenuToggle: () => void;
  title?: string;
}

export default function Navbar({ onMenuToggle, title = 'Chat' }: Props) {
  const [connected, setConnected] = useState<boolean | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function check() {
      try {
        const res = await fetch('/health', { signal: AbortSignal.timeout(4000) });
        if (!cancelled) setConnected(res.ok);
      } catch {
        if (!cancelled) setConnected(false);
      }
    }
    check();
    const interval = setInterval(check, 30_000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  return (
    <header
      className="flex items-center gap-4 px-4 py-3 glass-strong"
      style={{ borderBottom: '1px solid var(--border)' }}
    >
      {/* Hamburger (mobile) */}
      <button
        id="sidebar-toggle"
        onClick={onMenuToggle}
        className="lg:hidden p-2 rounded-xl transition-colors"
        style={{ color: 'var(--text-muted)' }}
        onMouseEnter={(e) => (e.currentTarget.style.background = 'var(--card)')}
        onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
        aria-label="Toggle sidebar"
      >
        <Menu className="w-5 h-5" />
      </button>

      {/* Brand */}
      <Link href="/" className="flex items-center gap-2 mr-2 lg:hidden">
        <div
          className="w-7 h-7 rounded-lg flex items-center justify-center"
          style={{ background: 'linear-gradient(135deg, #2563EB 0%, #06B6D4 100%)' }}
        >
          <BookOpen className="w-3.5 h-3.5 text-white" />
        </div>
        <span className="font-semibold text-sm gradient-text-blue">MedIntel AI</span>
      </Link>

      {/* Page title */}
      <h1 className="text-sm font-semibold hidden lg:block" style={{ color: 'var(--text-primary)' }}>
        {title}
      </h1>

      <div className="ml-auto flex items-center gap-3">
        {/* Backend status indicator */}
        <div className="flex items-center gap-1.5">
          {connected === null ? (
            <div className="w-2 h-2 rounded-full bg-yellow-400 animate-pulse" />
          ) : connected ? (
            <>
              <Wifi className="w-3.5 h-3.5" style={{ color: 'var(--success)' }} />
              <span className="text-xs hidden sm:block" style={{ color: 'var(--success)' }}>
                Backend connected
              </span>
            </>
          ) : (
            <>
              <WifiOff className="w-3.5 h-3.5" style={{ color: 'var(--error)' }} />
              <span className="text-xs hidden sm:block" style={{ color: 'var(--error)' }}>
                Backend offline
              </span>
            </>
          )}
        </div>

        {/* Upload CTA */}
        <Link
          href="/"
          className="text-xs px-3 py-1.5 rounded-lg font-medium transition-all duration-200"
          style={{
            background: 'rgba(37,99,235,0.12)',
            color: 'var(--accent)',
            border: '1px solid rgba(37,99,235,0.25)',
          }}
        >
          + Upload PDF
        </Link>
      </div>
    </header>
  );
}
