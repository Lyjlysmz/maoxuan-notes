import { useEffect, useState } from 'react'
import './ContextTabs.css'
import type { Backlink, Citation } from '../lib/types'
import { api } from '../lib/api'

type Tab = 'backlinks' | 'citations'

type Props = {
  noteId: number | null
}

export function ContextTabs({ noteId }: Props) {
  const [tab, setTab] = useState<Tab>('backlinks')
  const [backlinks, setBacklinks] = useState<Backlink[]>([])
  const [citations, setCitations] = useState<Citation[]>([])

  useEffect(() => {
    let cancelled = false

    async function load() {
      if (noteId == null) {
        setBacklinks([])
        setCitations([])
        return
      }
      const [b, c] = await Promise.all([api.listBacklinks(noteId), api.listCitations(noteId)])
      if (cancelled) return
      setBacklinks(b)
      setCitations(c)
    }

    load().catch(() => {})
    return () => {
      cancelled = true
    }
  }, [noteId])

  return (
    <aside className="mxContext">
      <div className="mxContextTabs" role="tablist" aria-label="Context">
        <button
          className={`mxContextTab ${tab === 'backlinks' ? 'mxContextTabActive' : ''}`}
          onClick={() => setTab('backlinks')}
          role="tab"
          aria-selected={tab === 'backlinks'}
        >
          Backlinks
        </button>
        <button
          className={`mxContextTab ${tab === 'citations' ? 'mxContextTabActive' : ''}`}
          onClick={() => setTab('citations')}
          role="tab"
          aria-selected={tab === 'citations'}
        >
          Citations
        </button>
      </div>

      <div className="mxContextBody">
        {noteId == null && <div className="mxContextEmpty">Select a note.</div>}

        {noteId != null && tab === 'backlinks' && (
          <>
            {backlinks.length === 0 && <div className="mxContextEmpty">No backlinks yet.</div>}
            {backlinks.map((b) => (
              <div key={b.link_id} className="mxContextItem">
                <div className="mxContextItemTitle">{b.source_title}</div>
                <div className="mxContextItemMeta">
                  from note #{b.source_note_id}
                  {b.anchor ? `  |  #${b.anchor}` : ''}
                </div>
              </div>
            ))}
          </>
        )}

        {noteId != null && tab === 'citations' && (
          <>
            {citations.length === 0 && <div className="mxContextEmpty">No citations yet.</div>}
            {citations.map((c) => (
              <div key={c.id} className="mxContextItem">
                <div className="mxContextItemTitle">{c.volume} / {c.essay}</div>
                <div className="mxContextItemMeta">{c.section}  |  {c.locator}</div>
                <div className="mxContextItemBody">{c.user_summary}</div>
              </div>
            ))}
          </>
        )}
      </div>
    </aside>
  )
}
