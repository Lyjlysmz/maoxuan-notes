export interface Note {
  id: number
  title: string
  body_md: string
  created_at: string
  updated_at: string
}

export interface SearchHit {
  id: number
  title: string
  updated_at: string
  snippet: string
}

export interface SourceDoc {
  id: number
  volume: string
  essay: string
  section: string
  title: string
  body_text: string | null
}

export interface Backlink {
  link_id: number
  source_note_id: number
  source_title: string
  anchor: string | null
  label: string | null
}

export interface Citation {
  id: number
  note_id: number
  source_doc_id: number | null
  volume: string
  essay: string
  section: string
  locator: string
  user_summary: string
  created_at: string
}

export type ViewMode = 'read' | 'note' | 'context'
