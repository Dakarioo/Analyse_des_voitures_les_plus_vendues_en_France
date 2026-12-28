import {
  Files,
  Archive,
  ListFilter,
  ListChecks,
  Database,
  ChartColumnIncreasing,
  type LucideIcon,
} from 'lucide-react'
import type { ReactNode } from 'react'
import { engineering, intelligence } from '../lib/content'
import { gigabytes, integer, megabytes } from '../lib/format'
import { file, folder } from '../lib/links'
import { Tabs } from './Tabs'

const critical = engineering.controles.filter((check) => check.niveau === 'Critique').length

const STAGES: {
  id: string
  icon: LucideIcon
  name: string
  value: string
  unit: string
  text: ReactNode
  facts: string[]
  link: [label: string, href: string]
}[] = [
  {
    id: 'sources',
    icon: Files,
    name: 'Sources',
    value: '4',
    unit: 'jeux de données',
    text: `Trois producteurs publics : l'AEE, le SDES et l'Insee. ${engineering.sources_examinees} sources ont été examinées, et celles dont les conditions interdisent la réutilisation ont été écartées.`,
    facts: [
      'Licence et conditions vérifiées avant tout téléchargement',
      'Reprise automatique des téléchargements interrompus',
    ],
    link: ['Audit des sources', file('docs/01_AUDIT_SOURCES.md')],
  },
  {
    id: 'bronze',
    icon: Archive,
    name: 'Bronze',
    value: integer(engineering.fichiers_sources),
    unit: `fichiers d'origine, ${gigabytes(engineering.octets_sources)}`,
    text: "Les fichiers sont conservés tels que publiés. Une nouvelle version arrive dans un autre dossier et n'écrase jamais la précédente.",
    facts: [
      'Un dossier par empreinte SHA-256',
      'Manifeste : adresse, version, date, taille et licence de chaque fichier',
    ],
    link: ['Manifeste de provenance', file('data/bronze/manifeste.jsonl')],
  },
  {
    id: 'silver',
    icon: ListFilter,
    name: 'Silver',
    value: integer(engineering.lignes_retenues),
    unit: `lignes retenues sur ${integer(engineering.lignes_lues)} lues`,
    text: 'Les archives européennes sont lues en flux, sans être décompressées sur le disque. Seules restent les voitures particulières immatriculées en France, puis les volumes sont agrégés et les libellés normalisés.',
    facts: [
      `${integer(engineering.marques_declarees)} marques déclarées ramenées à ${integer(engineering.marques)}`,
      `${integer(engineering.libelles)} combinaisons de libellés et de règles ramenées à ${integer(engineering.modeles)} modèles`,
      `${integer(engineering.lignes_rejetees)} ligne mise en quarantaine, avec son motif`,
    ],
    link: ['Code des transformations', folder('src/transformation')],
  },
  {
    id: 'validation',
    icon: ListChecks,
    name: 'Validation',
    value: integer(engineering.controles.length),
    unit: `contrôles, dont ${critical} critiques`,
    text: "Un contrôle critique en échec arrête le pipeline : l'ancienne base reste en place. Une alerte ne bloque rien, mais signale une limite à connaître avant d'interpréter.",
    facts: [
      'Conservation des volumes entre chaque étape',
      'Total des mois comparé au total annuel',
      "Volumes des constructeurs comparés à ceux de l'Insee",
    ],
    link: ['Rapport de qualité', file('reports/RAPPORT_QUALITE.md')],
  },
  {
    id: 'gold',
    icon: Database,
    name: 'Gold',
    value: integer(engineering.tables_gold),
    unit: `tables, ${integer(engineering.lignes_gold)} lignes`,
    text: 'Un schéma en étoile dans DuckDB, avec clés primaires et étrangères contrôlées par la base. Les tables sont exportées en CSV et en Parquet, puis relues et comparées au schéma déclaré.',
    facts: [
      `${integer(engineering.fichiers_exportes)} fichiers, ${megabytes(engineering.octets_exportes)}`,
      'Deux exécutions donnent des fichiers identiques',
      'Ce site lit ces mêmes tables',
    ],
    link: ['Tables publiées', folder('data/exports/powerbi')],
  },
  {
    id: 'power-bi-etape',
    icon: ChartColumnIncreasing,
    name: 'Power BI',
    value: integer(intelligence.mesures),
    unit: 'mesures DAX',
    text: 'Le rapport importe les tables Gold sans modifier leurs valeurs. Chaque mesure est ensuite comparée à un calcul SQL indépendant.',
    facts: [
      `${integer(intelligence.tables)} tables et ${integer(intelligence.relations.length)} relations`,
      `${integer(intelligence.valeurs_controlees)} valeurs comparées, aucun écart`,
    ],
    link: ['Dossier du rapport', folder('powerbi')],
  },
]

export function Pipeline() {
  return (
    <Tabs
      label="Étapes du pipeline"
      className="pipeline"
      initial={2}
      tabs={STAGES.map((stage, index) => ({
        id: stage.id,
        label: (
          <>
            <span className="stage-id" aria-hidden>
              <stage.icon size={21} /> 0{index + 1}
            </span>
            <span className="stage-name">{stage.name}</span>
            <span className="stage-value">{stage.value}</span>
            <span className="stage-unit">{stage.unit}</span>
          </>
        ),
        content: (
          <div className="stage-detail">
            <div>
              <h4>{stage.name}</h4>
              <p>{stage.text}</p>
              <p>
                <a href={stage.link[1]}>{stage.link[0]}</a>
              </p>
            </div>
            <ul>
              {stage.facts.map((fact) => (
                <li key={fact}>{fact}</li>
              ))}
            </ul>
          </div>
        ),
      }))}
    />
  )
}
