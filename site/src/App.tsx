import { Footer } from './components/Footer'
import { Header } from './components/Header'
import { useSteadyAnchors } from './lib/hooks'
import { BusinessIntelligence } from './sections/BusinessIntelligence'
import { Engineering } from './sections/Engineering'
import { Introduction } from './sections/Introduction'
import { Methodology } from './sections/Methodology'
import { Results } from './sections/Results'

export function App() {
  useSteadyAnchors()
  return (
    <>
      <a className="skip" href="#contenu">
        Aller au contenu
      </a>
      <Header />
      <main id="contenu">
        <Introduction />
        <Results />
        <Engineering />
        <BusinessIntelligence />
        <Methodology />
      </main>
      <Footer />
    </>
  )
}
