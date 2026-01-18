import { useEffect, useMemo, useState } from 'react'
import './Workspace.css'
import type { Note, SourceDoc, ViewMode } from '../lib/types'
import { api } from '../lib/api'
import { Reader } from './Reader'
import { NoteStream } from './NoteStream'
import { ContextTabs } from './ContextTabs'

type View = ViewMode

export function Workspace() {
  const [mode, setMode] = useState<View>('read')
  const [sources, setSources] = useState<SourceDoc[]>([])
  const [notes, setNotes] = useState<Note[]>([])
  const [activeSourceId, setActiveSourceId] = useState<number | null>(null)
  const [activeNoteId, setActiveNoteId] = useState<number | null>(null)

  const activeSource = useMemo(
    () => sources.find((s) => s.id === activeSourceId) ?? null,
    [sources, activeSourceId],
  )

  useEffect(() => {
    let cancelled = false
    async function load() {
      const [s, n] = await Promise.all([api.listSources(), api.listNotes(100)])
      if (cancelled) return
      setSources(s)
      setNotes(n)
      if (s.length > 0) setActiveSourceId(s[0].id)
      if (n.length > 0) setActiveNoteId(n[0].id)
    }

    load().catch(() => {})
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    function onOpenNote(e: Event) {
      const ce = e as CustomEvent
      const id = Number(ce.detail?.id)
      if (Number.isFinite(id)) {
        setActiveNoteId(id)
        setMode('note')
      }
    }

    window.addEventListener('mx:open-note', onOpenNote as EventListener)
    return () => window.removeEventListener('mx:open-note', onOpenNote as EventListener)
  }, [])

  useEffect(() => {
    function onResize() {
      const isMobile = window.matchMedia('(max-width: 768px)').matches
      if (!isMobile) return
      if (mode === 'context') setMode('note')
    }

    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [mode])

  async function refreshNotes() {
    const n = await api.listNotes(100)
    setNotes(n)
    if (activeNoteId != null && !n.some((x) => x.id === activeNoteId)) {
      setActiveNoteId(n.length > 0 ? n[0].id : null)
    }
  }

  return (
    <div className="mxWorkspace">
      <div className={`mxPane mxPaneReader ${mode === 'read' ? 'mxActive' : ''}`}>
        <Reader
          sources={sources}
          activeSourceId={activeSourceId}
          onSelectSource={(id) => {
            setActiveSourceId(id)
            setMode('read')
          }}
          title={activeSource?.title ?? 'Source'}
          bodyText={activeSource?.body_text ?? '[No source text loaded yet.]'}
        />
      </div>

      <div className={`mxPane mxPaneNotes ${mode === 'note' ? 'mxActive' : ''}`}>
        <NoteStream
          notes={notes}
          activeNoteId={activeNoteId}
          onSelectNote={(id) => {
            setActiveNoteId(id)
            setMode('note')
          }}
          onCreated={async (noteId) => {
            await refreshNotes()
            setActiveNoteId(noteId)
            setMode('note')
          }}
          onUpdated={async () => {
            await refreshNotes()
          }}
        />
      </div>

      <div className={`mxPane mxPaneContext ${mode === 'context' ? 'mxActive' : ''}`}>
        <ContextTabs noteId={activeNoteId} />
      </div>

      <nav className="mxMobileTabs" aria-label="View switcher">
        <button className={mode === 'read' ? 'mxTabActive' : ''} onClick={() => setMode('read')}>
          Read
        </button>
        <button className={mode === 'note' ? 'mxTabActive' : ''} onClick={() => setMode('note')}>
          Notes
        </button>
        <button className={mode === 'context' ? 'mxTabActive' : ''} onClick={() => setMode('context')}>
          Context
        </button>
      </nav>
    </div>
  )
}
