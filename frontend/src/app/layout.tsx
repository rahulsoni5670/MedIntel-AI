import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';

const inter = Inter({ subsets: ['latin'], variable: '--font-inter' });

export const metadata: Metadata = {
  title: 'MedIntel AI — AI-Powered Medical Research Assistant',
  description:
    'Upload medical PDFs and ask questions. MedIntel AI uses Retrieval-Augmented Generation (RAG) to provide grounded, document-based answers to your medical research questions.',
  keywords: ['medical AI', 'RAG', 'research assistant', 'medical documents', 'PDF analysis'],
  openGraph: {
    title: 'MedIntel AI',
    description: 'AI-powered Medical Research Assistant',
    type: 'website',
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={inter.variable}>
      <body className={inter.className}>{children}</body>
    </html>
  );
}
