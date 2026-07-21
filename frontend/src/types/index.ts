// ─── Backend response types (mirror Pydantic schemas) ────────────────────────

export interface IngestionResponse {
  filename: string;
  document_id: string;
  pages_processed: number;
  chunks_created: number;
  status: string;
}

export interface Source {
  filename: string;
  page_number: number;
}

export interface ChatResponse {
  answer: string;
  sources: Source[];
}

export interface ChatRequest {
  query: string;
  top_k?: number;
}

// ─── Frontend-only types ──────────────────────────────────────────────────────

export type MessageRole = 'user' | 'assistant';

export interface Message {
  id: string;
  role: MessageRole;
  content: string;
  sources?: Source[];
  timestamp: Date;
  isLoading?: boolean;
}

export interface UploadedDocument {
  id: string;
  filename: string;
  pages: number;
  chunks: number;
  uploadedAt: Date;
}

export interface UploadState {
  status: 'idle' | 'uploading' | 'success' | 'error';
  progress: number;
  error?: string;
  result?: IngestionResponse;
}
