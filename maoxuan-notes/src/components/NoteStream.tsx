import { useEffect, useMemo, useState } from 'react'
import './NoteStream.css'
import type { Note } from '../lib/types'
import { api } from '../lib/api'

type Props = {
  notes: Note[]
  activeNoteId: number | null
  onSelectNote: (id: number) => void
  onCreated: (id: number) => void
  onUpdated: () => void
}

export function NoteStream({ notes, activeNoteId, onSelectNote, onCreated, onUpdated }: Props) {
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [saving, setSaving] = useState(false)

  const active = useMemo(
    () => (activeNoteId == null ? null : notes.find((n) => n.id === activeNoteId) ?? null),
    [notes, activeNoteId],
  )

  useEffect(() => {
    if (!active) {
      setTitle('')
      setBody('')
      return
    }
    setTitle(active.title)
    setBody(active.body_md)
  }, [active])

  async function onNew() {
    setTitle('')
    setBody('')
    try {
      setSaving(true)
      const created = await api.createNote({ title: 'Untitled', body_md: '' })
      onCreated(created.id)
    } finally {
      setSaving(false)
    }
  }

  async function onSave() {
    if (activeNoteId == null) return
    try {
      setSaving(true)
      await api.updateNote(activeNoteId, { title: title.trim() || 'Untitled', body_md: body })
      onUpdated()
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="mxNotes">
      <div className="mxNotesTop">
        <div className="mxNotesTopLeft">
          <div className="mxNotesTitle">Notes</div>
          <div className="mxNotesSub">Wikilinks `[[Title]]` and tags `#tag` are indexed on save.</div>
        </div>
        <div className="mxNotesTopRight">
          <button className="mxBtn" onClick={onNew} disabled={saving}>
            New
          </button>
          <button className="mxBtn mxBtnPrimary" onClick={onSave} disabled={saving || activeNoteId == null}>
            Save
          </button>
        </div>
      </div>

      <div className="mxNotesMain">
        <div className="mxNotesList" aria-label="Notes list">
          {notes.map((n) => (
            <button
              key={n.id}
              className={`mxNoteRow ${n.id === activeNoteId ? 'mxNoteRowActive' : ''}`}
              onClick={() => onSelectNote(n.id)}
            >
              <div className="mxNoteRowTitle">{n.title || 'Untitled'}</div>
              <div className="mxNoteRowMeta">{new Date(n.updated_at).toLocaleString()}</div>
            </button>
          ))}
          {notes.length === 0 && <div className="mxEmpty">No notes yet. Click New.</div>}
        </div>

        <div className="mxEditor" aria-label="Note editor">
          <input
            className="mxEditorTitle"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Title"
          />
          <textarea
            className="mxEditorBody"
            value={body}
            onChange={(e) => setBody(e.target.value)}
            placeholder="Write your own summary/analysis here. Avoid pasting long excerpts.\n\nExample:\n- Claim: ...\n- Evidence locator: V1 / Essay / Section / p.xx / §yy\n- Link: [[Another Note]]\n- Tag: #method"
          />
        </div>
      </div>
    </div>
  )
}
