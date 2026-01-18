import { useMemo, useState } from 'react'
import './Reader.css'
import type { SourceDoc } from '../lib/types'

type Props = {
  sources: SourceDoc[]
  activeSourceId: number | null
  onSelectSource: (id: number) => void
  title: string
  bodyText: string
}

export function Reader({ sources, activeSourceId, onSelectSource, title, bodyText }: Props) {
  const [sourceMenuOpen, setSourceMenuOpen] = useState(false)

  const activeMeta = useMemo(() => {
    if (activeSourceId == null) return null
    return sources.find((s) => s.id === activeSourceId) ?? null
  }, [sources, activeSourceId])


  return (
    <div className="mxReader">
      <div className="mxReaderTop">
        <button className="mxReaderSelect" onClick={() => setSourceMenuOpen((v) => !v)}>
          <span className="mxReaderSelectTitle">{activeMeta ? `${activeMeta.volume} / ${activeMeta.essay}` : 'Sources'}</span>
          <span className="mxReaderSelectSub">{activeMeta ? activeMeta.section : 'Pick a source section'}</span>
        </button>

        {sourceMenuOpen && (
          <div className="mxReaderMenu" role="menu">
            {sources.length === 0 && <div className="mxReaderMenuEmpty">No sources yet.</div>}
            {sources.map((s) => (
              <button
                key={s.id}
                className={`mxReaderMenuItem ${s.id === activeSourceId ? 'mxReaderMenuItemActive' : ''}`}
                onClick={() => onSelectSource(s.id)}
              >
                <div className="mxReaderMenuItemTitle">{s.title}</div>
                <div className="mxReaderMenuItemMeta">{s.volume} / {s.essay} / {s.section}</div>
              </button>
            ))}
          </div>
        )}
      </div>

      <article className="mxReaderBody" aria-label={title}>
        <h1 className="mxReaderTitle">{title}</h1>
        <div className="mxReaderMeta">
          <span className="mxMetaChip">{activeMeta?.volume ?? 'V?'} </span>
          <span className="mxMetaChip">{activeMeta?.essay ?? '[Essay]'} </span>
          <span className="mxMetaChip">{activeMeta?.section ?? '[Section]'} </span>
        </div>

        <div className="mxReaderText">
          {bodyText
            .split('\n')
            .filter((l) => l.trim().length > 0)
            .map((line, idx) => {
              const m = line.match(/^§(\d+)\s*(.*)$/)
              if (!m) {
                return (
                  <p key={idx} className="mxPara">
                    {line}
                  </p>
                )
              }

              const paraId = m[1]
              const rest = m[2] || ''
              return (
                <p key={idx} className="mxPara" data-para={paraId}>
                  <span className="mxParaGutter">§{paraId}</span>
                  <span>{rest}</span>
                </p>
              )
            })}
        </div>

        <div className="mxReaderFoot">
          Only store locators + your summaries. Do not paste long copyrighted excerpts.
        </div>
      </article>
    </div>
  )
}
