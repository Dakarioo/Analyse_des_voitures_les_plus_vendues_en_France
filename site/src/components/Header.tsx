import { Menu, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useActiveSection } from '../lib/hooks'
import { links } from '../lib/links'

const SECTIONS = [
  { id: 'introduction', label: 'Étude' },
  { id: 'resultats', label: 'Résultats' },
  { id: 'donnees', label: 'Données et ETL' },
  { id: 'power-bi', label: 'Power BI' },
  { id: 'methode', label: 'Méthode et limites' },
] as const
const IDS = SECTIONS.map((section) => section.id)

export function Header() {
  const active = useActiveSection(IDS)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    if (!open) return
    const close = (event: KeyboardEvent) => event.key === 'Escape' && setOpen(false)
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [open])

  return (
    <header className="header">
      <div className="header-inner">
        <a className="header-name" href="#introduction">
          Analyse des voitures les plus vendues en France
        </a>
        <button
          type="button"
          className="header-toggle"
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
                GitHub
              </a>
            </li>
          </ul>
        </nav>
      </div>
    </header>
  )
}
