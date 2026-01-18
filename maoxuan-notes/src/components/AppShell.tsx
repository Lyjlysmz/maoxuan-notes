import { useEffect, useMemo, useRef, useState } from 'react'
import './AppShell.css'
import type { SearchHit } from '../lib/types'
import { api } from '../lib/api'

type Props = {
  children: React.ReactNode
}

export function AppShell({ children }: Props) {
  const [open, setOpen] = useState(false)
  const [q, setQ] = useState('')
  const [hits, setHits] = useState<SearchHit[]>([])
  const [error, setError] = useState<string | null>(null)

  const inputRef = useRef<HTMLInputElement | null>(null)

  const canSearch = useMemo(() => q.trim().length >= 2, [q])

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      const isK = e.key.toLowerCase() === 'k'
      if ((e.ctrlKey || e.metaKey) && isK) {
        e.preventDefault()
        setOpen((v) => !v)
      }
      if (e.key === 'Escape') setOpen(false)
    }

    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  useEffect(() => {
    if (!open) return
    const t = window.setTimeout(() => inputRef.current?.focus(), 0)
    return () => window.clearTimeout(t)
  }, [open])

  useEffect(() => {
    let cancelled = false

    async function run() {
      if (!open || !canSearch) {
        setHits([])
        setError(null)
        return
      }

      try {
        setError(null)
        const res = await api.search(q.trim())
        if (!cancelled) setHits(res)
      } catch (e: unknown) {
        if (!cancelled) {
          setHits([])
          const msg = e instanceof Error ? e.message : 'search failed'
          setError(msg)
        }
      }
    }

    const t = window.setTimeout(run, 120)
    return () => {
      cancelled = true
      window.clearTimeout(t)
    }
  }, [open, q, canSearch])

  return (
    <div className="shell">
      <header className="shellHeader">
        <div className="brand">
          <span className="brandMark" aria-hidden="true">
            ■
          </span>
          <div className="brandText">
            <div className="brandTitle">MAOXUAN NOTES</div>
            <div className="brandSub">Paper & Steel</div>
          </div>
        </div>

        <button className="shellBtn" onClick={() => setOpen(true)}>
          Search
          <span className="kbd">Ctrl K</span>
        </button>
      </header>

      <main className="shellMain">{children}</main>

      {open && (
        <div className="omniOverlay" onMouseDown={() => setOpen(false)}>
          <div className="omni" onMouseDown={(e) => e.stopPropagation()}>
            <div className="omniTop">
              <input
                ref={inputRef}
                className="omniInput"
                placeholder="Search notes..."
                value={q}
                onChange={(e) => setQ(e.target.value)}
              />
              <button className="omniClose" onClick={() => setOpen(false)}>
                Esc
              </button>
            </div>

            <div className="omniBody">
              {error && <div className="omniError">{error}</div>}

              {!error && !canSearch && (
                <div className="omniHint">Type 2+ chars. Use plain words; advanced FTS syntax is not required.</div>
              )}

              {!error && canSearch && hits.length === 0 && (
                <div className="omniHint">No results.</div>
              )}

              {hits.map((h) => (
                <button
                  key={h.id}
                  className="omniItem"
                  onClick={() => {
                    window.dispatchEvent(new CustomEvent('mx:open-note', { detail: { id: h.id } }))
                    setOpen(false)
                  }}
                >
                  <div className="omniItemTitle">{h.title}</div>
                  <div className="omniItemSnippet">{h.snippet}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
