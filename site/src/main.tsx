import { StrictMode } from 'react'
import { createRoot, hydrateRoot } from 'react-dom/client'
import '@fontsource/barlow/latin-400.css'
import '@fontsource/barlow/latin-500.css'
import '@fontsource/barlow/latin-600.css'
import '@fontsource/barlow-condensed/latin-600.css'
import '@fontsource/barlow/latin-700.css'
import '@fontsource/barlow-condensed/latin-700.css'
import './styles/tokens.css'
import './styles/base.css'
import './styles/cover.css'
import './styles/sections.css'
import './styles/charts.css'
import { App } from './App'

const root = document.getElementById('root')
if (!root) throw new Error('Point de montage introuvable')
const page = (
  <StrictMode>
    <App />
  </StrictMode>
)
// La version publiée contient déjà le texte ; en développement, la page part de zéro.
if (root.hasChildNodes()) hydrateRoot(root, page)
else createRoot(root).render(page)
