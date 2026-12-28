import { Wordmark } from './Plate'
import { ArrowUpRight, Menu, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useActiveSection } from '../lib/hooks'
import { links } from '../lib/links'

const SECTIONS = [
  { id: 'introduction', label: 'L’étude' },
  { id: 'resultats', label: 'Résultats' },
  { id: 'donnees', label: 'Données et ETL' },
  { id: 'power-bi', label: 'Power BI' },
  { id: 'methode', label: 'Méthode et limites' },
] as const
const IDS = SECTIONS.map((section) => section.id)

export function Header() {
  const toggle = useRef<HTMLButtonElement>(null)
  const active = useActiveSection(IDS)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    if (!open) return
    const close = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpen(false)
        toggle.current?.focus()
      }
    }
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [open])

  return (
    <header className="header">
      <div className="header-inner">
        <a className="header-name" href="#introduction" onClick={() => setOpen(false)}>
          <Wordmark />
          <span className="visually-hidden">Analyse des voitures les plus vendues en France</span>
        </a>
        <button
          type="button"
          className="header-toggle"
          ref={toggle}
          aria-expanded={open}
          aria-controls="navigation"
          onClick={() => setOpen(!open)}
        >
          {open ? <X aria-hidden size={22} /> : <Menu aria-hidden size={22} />}
          <span>{open ? 'Fermer' : 'Menu'}</span>
        </button>
        <nav id="navigation" aria-label="Sections" className={open ? 'is-open' : undefined}>
          <ul>
            {SECTIONS.map(({ id, label }) => (
              <li key={id}>
                <a
                  href={`#${id}`}
                  aria-current={active === id ? 'location' : undefined}
                  onClick={() => setOpen(false)}
                >
                  {label}
                </a>
              </li>
            ))}
            <li>
              <a href={links.repository} onClick={() => setOpen(false)}>
                GitHub <ArrowUpRight size={17} aria-hidden />
              </a>
            </li>
          </ul>
        </nav>
      </div>
    </header>
  )
}
