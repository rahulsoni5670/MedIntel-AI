import axios from 'axios';
import type { ChatRequest, ChatResponse, IngestionResponse } from '@/types';

const API_BASE = '/api/v1';

/**
 * Upload a PDF document to the RAG knowledge base.
 * Calls POST /api/v1/upload (multipart/form-data).
 */
export async function uploadDocument(
  file: File,
  onProgress?: (pct: number) => void,
): Promise<IngestionResponse> {
  const form = new FormData();
  form.append('file', file);

  const response = await axios.post<IngestionResponse>(
    `${API_BASE}/upload`,
    form,
    {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (evt) => {
        if (evt.total) {
          onProgress?.(Math.round((evt.loaded / evt.total) * 100));
        }
      },
    },
  );

  return response.data;
}

/**
 * Ask a question against the uploaded knowledge base.
 * Calls POST /api/v1/chat.
 */
export async function sendChat(
  query: string,
  topK = 5,
): Promise<ChatResponse> {
  const body: ChatRequest = { query, top_k: topK };
  const response = await axios.post<ChatResponse>(`${API_BASE}/chat`, body);
  return response.data;
}
