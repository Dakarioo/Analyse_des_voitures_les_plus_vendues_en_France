import { Chapter } from '../components/Plate'
import { Check as Tick } from 'lucide-react'
import { useState } from 'react'
import { Code } from '../components/Code'
import { Pipeline } from '../components/Pipeline'
import { Quality } from '../components/Quality'
import { Tabs } from '../components/Tabs'
import { engineering, summary } from '../lib/content'
import { integer } from '../lib/format'
import { file, links } from '../lib/links'

const DETAILS = ['Marque', 'Modèle', 'Motorisation', 'Département', 'Mois'] as const
const SOURCES: {
  name: string
  href: string
  period: string
  has: (typeof DETAILS)[number][]
  use: string
}[] = [
  {
    name: 'AEE, voitures neuves et CO2',
    href: links.aee,
    period: '2010-2025',
    has: ['Marque', 'Modèle', 'Motorisation'],
    use: 'Classements de modèles et de marques',
  },
  {
    name: 'SDES, fichier communal',
    href: links.sdes,
    period: '2010-2025',
    has: ['Motorisation', 'Département'],
    use: 'Total officiel, énergies, territoires, acheteurs',
  },
  {
    name: 'SDES, série mensuelle',
    href: links.sdesMonthly,
    period: `Janvier 2010 à ${summary.recent.dernier_mois} ${summary.recent.annee}`,
    has: ['Mois'],
    use: 'Année en cours',
  },
  {
    name: "Insee, tableaux de l'économie française",
    href: links.insee,
    period: '2010-2013',
    has: ['Marque'],
    use: 'Contrôle des volumes de trois constructeurs',
  },
]

const EXTRACTS: Record<string, { title: string; text: string }> = {
  extract: {
    title: 'Lire sans décompresser',
    text: "Chaque archive est ouverte comme un flux. La fonction vérifie qu'elle contient un seul CSV et toutes les colonnes attendues, puis ne garde qu'un statut de publication : c'est ce qui évite de compter une voiture deux fois.",
  },
  'Models.match': {
    title: 'Normaliser un modèle',
    text: "Un libellé n'est rattaché à un modèle que par une règle écrite, et l'identifiant de la règle suit le résultat. Sans règle, le libellé est seulement remis en forme : aucune fusion ne repose sur une ressemblance.",
  },
  add_up: {
    title: 'Additionner des périodes',
    text: "L'addition refuse deux périodes qui se chevauchent, un mois manquant ou deux périmètres différents. L'erreur la plus fréquente sur ce type de données, le double comptage, devient impossible.",
  },
  require: {
    title: 'Bloquer sur un échec',
    text: "Si un contrôle critique échoue, la couche Gold n'est pas construite et le message cite le contrôle en cause.",
  },
}

const TOOLS = [
  ['Python 3.12', 'Tout le pipeline, en ligne de commande'],
  ['PyArrow', "Lecture en flux des archives de l'AEE"],
  ['pandas', 'Transformations Silver, sur des volumes déjà réduits'],
  ['DuckDB', 'Base Gold, contraintes de clés et contrôles SQL'],
  ['PyMuPDF', "Extraction des tableaux PDF de l'Insee"],
  ['pytest et Ruff', 'Tests automatisés et analyse du code'],
  ['GitHub Actions', 'Vérification sous Ubuntu et Windows à chaque envoi'],
] as const

function LabelExplorer() {
  const names = Object.keys(engineering.libelles_exemples)
  const [name, setName] = useState(names[0]!)
  const example = engineering.libelles_exemples[name as keyof typeof engineering.libelles_exemples]!
  const others = example.libelles - example.exemples.length
  return (
    <div className="labels">
      <label>
        Modèle normalisé{' '}
        <select value={name} onChange={(event) => setName(event.target.value)}>
          {names.map((item) => (
            <option key={item}>{item}</option>
          ))}
        </select>
      </label>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Libellé dans la source</th>
              <th scope="col">Règle</th>
              <th scope="col">Voitures</th>
            </tr>
          </thead>
          <tbody>
            {example.exemples.map((row) => (
              <tr key={`${row.marque} ${row.libelle}`}>
                <th scope="row">
                  <code>{row.libelle}</code>
                </th>
                <td>
                  <code>{row.regle}</code>
                </td>
                <td>{integer(row.volume)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="caption">
        {others > 0
          ? `Et ${others} autre${others > 1 ? 's' : ''} libellé${others > 1 ? 's' : ''}. `
          : ''}
        {integer(example.volume)} voitures de 2010 à 2025, toutes sous le nom « {name} ».
      </p>
    </div>
  )
}

export function Engineering() {
  const alerts = engineering.controles.filter((check) => check.statut !== 'Réussi').length
  return (
    <section id="donnees" className="engineering" aria-labelledby="donnees-titre">
      <div className="wrap">
        <Chapter number="02">Données et ETL</Chapter>
        <div className="section-head">
          <h2 id="donnees-titre">Des fichiers publics à des tables vérifiées</h2>
          <p>
            Aucune source gratuite ne donne à la fois les modèles, les départements et les mois. Le
            projet en réunit quatre, les nettoie et refuse de continuer si un contrôle critique
            échoue.
          </p>
        </div>

        <h3>Les étapes du pipeline ETL</h3>
        <p className="hint">Choisir une étape pour voir ce qu'elle fait.</p>
        <Pipeline />

        <h3>Ce que chaque source permet</h3>
        {/* oxlint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
        <div className="table-scroll" tabIndex={0} role="region" aria-label="Contenu des sources">
          <table className="sources">
            <thead>
              <tr>
                <th scope="col">Source</th>
                {DETAILS.map((detail) => (
                  <th key={detail} scope="col">
                    {detail}
                  </th>
                ))}
                <th scope="col">Période</th>
                <th scope="col">Rôle dans l'étude</th>
              </tr>
            </thead>
            <tbody>
              {SOURCES.map((source) => (
                <tr key={source.name}>
                  <th scope="row">
                    <a href={source.href}>{source.name}</a>
                  </th>
                  {DETAILS.map((detail) => (
                    <td key={detail} className="sources-mark">
                      {source.has.includes(detail) ? (
                        <Tick aria-label="oui" size={20} />
                      ) : (
                        <span aria-label="non">–</span>
                      )}
                    </td>
                  ))}
                  <td>{source.period}</td>
                  <td>{source.use}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="caption">
          Aucune ligne ne coche à la fois « Modèle » et « Département » : c'est pourquoi l'étude ne
          publie aucun classement de modèles par département.
        </p>

        <div className="split">
          <div>
            <h3>Une voiture, plusieurs écritures</h3>
            <p>
              Un même modèle porte plusieurs noms dans les déclarations.{' '}
              {integer(engineering.regles)} règles écrites à la main les réunissent. Le libellé
              d'origine et la règle appliquée restent à côté de chaque valeur : tout rapprochement
              peut être relu.
            </p>
            <p>
              <a href={file('config/model_mapping.csv')}>Voir les règles</a>
            </p>
          </div>
          <LabelExplorer />
        </div>

        <h3>
          {engineering.controles.length} contrôles, {alerts} alertes, aucun échec critique
        </h3>
        <p className="hint">
          Les alertes, en rouge, signalent des limites des sources, pas des erreurs bloquantes. Leur
          portée est expliquée dans la <a href="#alertes">méthode</a>.
        </p>
        <Quality />
        <p className="caption">
          Le code de l'ETL était couvert par {engineering.tests_etl} tests automatisés à la fin de
          sa construction. Le rapport Power BI en a ajouté {engineering.tests_powerbi}.
        </p>

        <h3>Quatre extraits du code</h3>
        <Tabs
          label="Extraits de code"
          className="extracts"
          tabs={engineering.code.map((extract) => ({
            id: extract.nom.replace('.', '-'),
            label: EXTRACTS[extract.nom]!.title,
            content: (
              <div className="extract">
                <div>
                  <p>{EXTRACTS[extract.nom]!.text}</p>
                  <p>
                    <a href={file(extract.fichier, extract.debut, extract.fin)}>
                      {extract.fichier}, lignes {extract.debut} à {extract.fin}
                    </a>
                  </p>
                </div>
                <Code
                  code={extract.code}
                  language="python"
                  label={`Code : ${EXTRACTS[extract.nom]!.title}`}
                />
              </div>
            ),
          }))}
        />

        <h3>Outils employés</h3>
        <dl className="tools">
          {TOOLS.map(([name, use]) => (
            <div key={name}>
              <dt>{name}</dt>
              <dd>{use}</dd>
            </div>
          ))}
        </dl>
        <p>
          Pour aller plus loin : <a href={file('docs/02_ARCHITECTURE_ETL.md')}>architecture</a>,{' '}
          <a href={file('docs/06_DICTIONNAIRE_DONNEES.md')}>dictionnaire des données</a>,{' '}
          <a href={file('docs/05_GUIDE_EXECUTION.md')}>guide d'exécution</a>.
        </p>
      </div>
    </section>
  )
}
