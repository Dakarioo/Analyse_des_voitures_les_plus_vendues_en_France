import { ArrowUp } from 'lucide-react'
import { Wordmark } from './Plate'
import { summary } from '../lib/content'
import { day } from '../lib/format'
import { links } from '../lib/links'
import { Author } from './Author'

export function Footer() {
  return (
    <footer className="footer">
      <div className="wrap footer-mast">
        <Wordmark />
        <a href="#introduction">
          Haut de page <ArrowUp aria-hidden size={18} />
        </a>
      </div>
      <div className="wrap footer-grid">
        <div>
          <p className="footer-name">
            <Author />
          </p>
          <p>
            Auteur de l'étude, du pipeline, du rapport Power BI et de ce site.
            <br />
            <a href={links.profile}>Profil GitHub</a>
          </p>
        </div>
        <div>
          <h2>Sources à citer</h2>
          <p>
            « SDES, Rsvero », sous Licence Ouverte 2.0, et « Agence européenne pour l'environnement
            (AEE) ». Données récupérées le {day(summary.donnees_au)}.
          </p>
          <p>
            Fond de carte : IGN, Admin Express, diffusé par <a href={links.map}>france-geojson</a>{' '}
            sous Licence Ouverte.
          </p>
        </div>
        <div>
          <h2>À propos du site</h2>
          <p>
            Site personnel hébergé par GitHub Pages. Il n'utilise ni cookie ni mesure d'audience.
          </p>
          <p>
            <a href={links.repository}>Code source et données</a>
          </p>
        </div>
      </div>
    </footer>
  )
}
