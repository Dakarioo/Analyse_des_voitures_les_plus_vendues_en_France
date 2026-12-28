import { Author } from '../components/Author'
import { Plate } from '../components/Plate'
import { engineering, intelligence, summary } from '../lib/content'
import { integer, list, percent, signedPercent } from '../lib/format'

const { marche: market, modeles: models, recent } = summary
const rivals = models.premiers.filter((item) => item.modele !== 'Renault Clio')

const STEPS = [
  {
    name: 'Sources',
    href: '#donnees',
    text: `${engineering.fichiers_sources} fichiers publics, de trois producteurs`,
  },
  {
    name: 'ETL',
    href: '#donnees',
    text: `Nettoyage, normalisation et ${engineering.controles.length} contrôles`,
  },
  {
    name: 'Modèle analytique',
    href: '#modele',
    text: `${engineering.tables_gold} tables, organisées en étoile`,
  },
  {
    name: 'Power BI',
    href: '#power-bi',
    text: `${intelligence.pages.length - 1} pages d'analyse, ${intelligence.mesures} mesures`,
  },
  { name: 'Résultats', href: '#resultats', text: 'Six constats, avec leurs réserves' },
]

export function Introduction() {
  return (
    <section id="introduction" className="intro" aria-labelledby="titre">
      <div className="wrap">
        <div className="hero">
          <h1 id="titre">Quelles voitures dominent le marché français&nbsp;?</h1>
          <div>
            <p className="lead">
              Une analyse des immatriculations de voitures particulières neuves en France, fondée
              sur les données de l'Agence européenne pour l'environnement et du SDES, le service
              statistique du ministère chargé des transports.
            </p>
            <p className="byline">
              Étude réalisée par <Author />. Données de {summary.premiere_annee} à {recent.annee}.
            </p>
            <p className="actions">
              <a className="button" href="#resultats">
                Découvrir les résultats
              </a>
              <a className="button button-plain" href="#methode">
                Comprendre la méthode
              </a>
            </p>
          </div>
          <p className="hero-count">
            <Plate band={String(summary.derniere_annee).slice(2)} size="large">
              {integer(market.volume)}
            </Plate>
            <span>
              voitures neuves immatriculées en {summary.derniere_annee}, total officiel du SDES
            </span>
          </p>
        </div>

        <div className="leaders">
          <h2>Le modèle le plus immatriculé, année par année</h2>
          <ol>
            {models.premiers.map(({ annee, modele, part_pct }) => {
              const clio = modele === 'Renault Clio'
              return (
                <li key={annee}>
                  <span className="visually-hidden">
                    {annee} : {modele}, {percent(part_pct)} des immatriculations
                  </span>
                  <span aria-hidden>
                    <Plate band={String(annee).slice(2)} {...(clio ? {} : { tone: 'accent' })}>
                      {modele.split(' ')[1]!}
                    </Plate>
                    <small>{percent(part_pct)}</small>
                  </span>
                </li>
              )
            })}
          </ol>
          <p className="caption">
            La Renault Clio mène {models.annees_en_tete} années sur {models.premiers.length}. La
            Peugeot 208 passe devant en {list(rivals.map((item) => item.annee))}. Sous chaque
            plaque, la part du modèle dans les immatriculations de l'année. Source : AEE, 2025
            provisoire.
          </p>
        </div>

        <div className="question">
          <h2>La question</h2>
          <p>
            Comment les préférences des automobilistes français ont-elles évolué, et quels modèles
            et constructeurs dominent le marché des voitures neuves&nbsp;?
          </p>
        </div>

        <div className="key-figures">
          <section aria-labelledby="chiffres-marche">
            <h3 id="chiffres-marche">Le marché</h3>
            <dl>
              <div>
                <dt>par rapport à 2019, dernière année avant la chute</dt>
                <dd>{signedPercent(market.variation_2019_pct)}</dd>
              </div>
              <div>
                <dt>
                  de janvier à {recent.dernier_mois} {recent.annee}, face aux mêmes mois de{' '}
                  {recent.annee - 1}
                </dt>
                <dd>{signedPercent(recent.variation_pct)}</dd>
              </div>
              <div>
                <dt>des voitures neuves de {summary.derniere_annee} sont hybrides</dt>
                <dd>{percent(summary.energies.hybrides_pct)}</dd>
              </div>
            </dl>
          </section>
          <section aria-labelledby="chiffres-projet">
            <h3 id="chiffres-projet">Le travail sur les données</h3>
            <dl>
              <div>
                <dt>
                  lignes lues dans des fichiers européens et français, toutes années confondues. Ce
                  ne sont pas des voitures vendues en France
                </dt>
                <dd>{Math.floor(engineering.lignes_lues / 1e6)} millions</dd>
              </div>
              <div>
                <dt>contrôles de qualité, sans échec critique</dt>
                <dd>{engineering.controles.length}</dd>
              </div>
              <div>
                <dt>valeurs du rapport Power BI recalculées en SQL, sans écart</dt>
                <dd>{integer(intelligence.valeurs_controlees)}</dd>
              </div>
            </dl>
          </section>
        </div>

        <nav className="steps" aria-label="Démarche de l'étude">
          <ol>
            {STEPS.map((step) => (
              <li key={step.name}>
                <a href={step.href}>{step.name}</a>
                <span>{step.text}</span>
              </li>
            ))}
          </ol>
        </nav>
      </div>
    </section>
  )
}
