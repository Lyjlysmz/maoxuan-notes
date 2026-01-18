import type { Backlink, Citation, Note, SearchHit, SourceDoc } from './types'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000/api'

async function fetchJson<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${endpoint}`, options)
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(`API ${res.status}: ${text || res.statusText}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  listNotes: (limit = 100) => fetchJson<Note[]>(`/notes?limit=${limit}`),
  createNote: (payload: { title: string; body_md: string }) =>
    fetchJson<Note>('/notes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  updateNote: (id: number, payload: { title: string; body_md: string }) =>
    fetchJson<Note>(`/notes/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getNote: (id: number) => fetchJson<Note>(`/notes/${id}`),

  search: (q: string, limit = 50) => fetchJson<SearchHit[]>(`/search?q=${encodeURIComponent(q)}&limit=${limit}`),

  listSources: () => fetchJson<SourceDoc[]>('/sources'),
  getSource: (id: number) => fetchJson<SourceDoc>(`/sources/${id}`),

  listBacklinks: (noteId: number) => fetchJson<Backlink[]>(`/notes/${noteId}/backlinks`),
  listCitations: (noteId: number) => fetchJson<Citation[]>(`/notes/${noteId}/citations`),
  createCitation: (noteId: number, payload: Omit<Citation, 'id' | 'note_id' | 'created_at'>) =>
    fetchJson<Citation>(`/notes/${noteId}/citations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  exportJson: () => fetchJson<Record<string, unknown>>('/export/json'),
}
