import { Chapter } from '../components/Plate'
import { Download, FolderDown } from 'lucide-react'
import { Code } from '../components/Code'
import { Gallery } from '../components/Gallery'
import { ModelSchema } from '../components/ModelSchema'
import { Tabs } from '../components/Tabs'
import { intelligence } from '../lib/content'
import { integer, megabytes } from '../lib/format'
import { file, folder, links } from '../lib/links'

const MEASURES: Record<string, { short: string; text: string }> = {
  'Part de marché': {
    short: 'Part de marché',
    text: "Le dénominateur est toujours le total de l'AEE, jamais celui du SDES. DIVIDE renvoie une valeur vide si ce total est nul.",
  },
  'Variation comparable %': {
    short: 'Variation annuelle',
    text: "La variation n'apparaît que si le périmètre de la source n'a pas changé cette année-là. En 2020, par exemple, la cellule reste vide plutôt que trompeuse.",
  },
  'Rang modèle': {
    short: 'Rang national',
    text: "Le rang porte sur tous les modèles identifiés, même quand un filtre de marque est actif : la première Alfa Romeo n'est pas « numéro 1 ».",
  },
  'Cumul N-1 à période comparable': {
    short: 'Période égale',
    text: "Seuls les mois déjà publiés de l'année en cours sont pris en compte, puis décalés d'un an. L'année 2026 se compare ainsi aux mêmes mois de 2025.",
  },
}

const FIGURES = [
  [String(intelligence.pages.length - 1), "pages d'analyse, plus une page de méthode"],
  [String(intelligence.tables), `tables et ${intelligence.relations.length} relations`],
  [String(intelligence.mesures), 'mesures DAX documentées'],
  [integer(intelligence.valeurs_controlees), 'valeurs comparées aux tables Gold, aucun écart'],
] as const

export function BusinessIntelligence() {
  return (
    <section id="power-bi" className="bi" aria-labelledby="power-bi-titre">
      <div className="wrap">
        <Chapter number="03">Power BI</Chapter>
        <div className="section-head">
          <h2 id="power-bi-titre">Un rapport Power BI pour explorer le marché</h2>
          <p>
            Le rapport répond à la même question que ce site, avec davantage de filtres : comparer
            des constructeurs, suivre un modèle, remonter dans le temps, passer d'une région à
            l'autre.
          </p>
        </div>

        <ul className="bi-figures">
          {FIGURES.map(([value, label]) => (
            <li key={label}>
              <b>{value}</b> {label}
            </li>
          ))}
        </ul>

        <h3>Les pages du rapport</h3>
        <p className="hint">
          Choisissez une page puis ouvrez la capture pour la lire en taille réelle.
        </p>
        <Gallery />

        <h3 id="modele">Le modèle : deux étoiles, trois dimensions communes</h3>
        <div className="prose">
          <p>
            Les volumes par modèle (AEE) et par département (SDES) restent dans deux tables de faits
            distinctes. Leurs périmètres diffèrent, et rien ne relie un modèle à un département. Les
            réunir aurait permis des croisements que les sources ne justifient pas.
          </p>
        </div>
        <p className="hint schema-hint">Choisir une table pour voir ses relations.</p>
        <ModelSchema />

        <h3>Quatre mesures DAX</h3>
        <Tabs
          label="Mesures DAX"
          className="extracts"
          tabs={intelligence.dax.map((measure, index) => ({
            id: `mesure-${index}`,
            label: MEASURES[measure.nom]!.short,
            content: (
              <div className="extract">
                <div>
                  <p>{MEASURES[measure.nom]!.text}</p>
                  <p>
                    <a href={file('docs/07_MESURES_DAX.md')}>
                      Les {intelligence.mesures} mesures, documentées
                    </a>
                  </p>
                </div>
                <Code code={measure.code} language="dax" label={`Mesure DAX : ${measure.nom}`} />
              </div>
            ),
          }))}
        />

        <h3>Télécharger le rapport</h3>
        <div className="downloads">
          <div>
            <a className="button button-light" href={links.pbix}>
              <Download aria-hidden size={20} /> Rapport PBIX, {megabytes(intelligence.octets_pbix)}
            </a>
            <p>
              Données incluses. Il s'ouvre avec Power BI Desktop, gratuit sous Windows, et non dans
              un navigateur.
            </p>
          </div>
          <div>
            <a className="button button-outline" href={links.archive}>
              <FolderDown aria-hidden size={20} /> Dépôt complet, avec le projet PBIP
            </a>
            <p>
              Le <a href={folder('powerbi/projet')}>projet PBIP</a> décrit le modèle et les pages en
              fichiers texte. Un paramètre est à régler à la première ouverture :{' '}
              <a href={file('docs/09_GUIDE_POWERBI.md')}>suivre le guide</a>.
            </p>
          </div>
        </div>
      </div>
    </section>
  )
}
