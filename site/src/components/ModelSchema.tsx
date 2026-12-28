import { Fragment, useState } from 'react'
import { engineering, intelligence } from '../lib/content'
import { integer } from '../lib/format'

type Name = keyof typeof engineering.tables
type Kind = 'aee' | 'sdes' | 'shared'

const WIDTH = 1120
const HEIGHT = 420
const BOX = { width: 196, height: 58, fact: 78 }
const isFact = (name: string) => name.startsWith('fait_')

/** Position des tables. Les relations, elles, sont lues dans le modèle Power BI. */
const TABLES: { name: Name; x: number; y: number; kind: Kind; text: string }[] = [
  {
    name: 'dim_marque',
    x: 0,
    y: 90,
    kind: 'aee',
    text: 'Marques commerciales, après normalisation.',
  },
  {
    name: 'dim_modele',
    x: 0,
    y: 270,
    kind: 'aee',
    text: 'Gammes commerciales, générations confondues.',
  },
  {
    name: 'fait_immatriculations_modeles',
    x: 231,
    y: 181,
    kind: 'aee',
    text: "Volumes de l'AEE par année, modèle et motorisation.",
  },
  {
    name: 'dim_annee',
    x: 462,
    y: 30,
    kind: 'shared',
    text: "Années, avec le statut des données et les changements de périmètre de l'AEE.",
  },
  {
    name: 'dim_motorisation',
    x: 462,
    y: 181,
    kind: 'shared',
    text: 'Motorisations communes aux deux producteurs.',
  },
  {
    name: 'dim_source',
    x: 462,
    y: 332,
    kind: 'shared',
    text: 'Producteur, licence et date de chaque source.',
  },
  {
    name: 'fait_marche_mensuel',
    x: 693,
    y: 90,
    kind: 'sdes',
    text: 'Volumes nationaux du SDES par mois, sans autre détail.',
  },
  {
    name: 'fait_immatriculations_geographiques',
    x: 693,
    y: 270,
    kind: 'sdes',
    text: "Volumes du SDES par année, département, motorisation et type d'acheteur.",
  },
  {
    name: 'dim_date',
    x: 924,
    y: 90,
    kind: 'sdes',
    text: 'Calendrier, rattaché à la dimension des années.',
  },
  {
    name: 'dim_geographie',
    x: 924,
    y: 270,
    kind: 'sdes',
    text: 'Départements et régions.',
  },
]
const byName = (name: string) => TABLES.find((table) => table.name === name)!
const FACTS = TABLES.filter((table) => isFact(table.name))

/** Trace d'une relation, du bord d'une table au bord de l'autre. */
function route(from: (typeof TABLES)[number], to: (typeof TABLES)[number]) {
  const middle = (table: typeof from) => table.y + BOX.height / 2
  if (from.name === 'dim_date') {
    // Passe au-dessus de la table des mois, qu'elle ne concerne pas.
    const start = from.x + BOX.width / 2
    return `M${start} ${from.y}V${middle(to)}H${to.x + BOX.width}`
  }
  const forward = to.x > from.x
  const start = forward ? from.x + BOX.width : from.x
  const end = forward ? to.x : to.x + BOX.width
  const bend = (start + end) / 2
  return `M${start} ${middle(from)}C${bend} ${middle(from)} ${bend} ${middle(to)} ${end} ${middle(to)}`
}

export function ModelSchema() {
  const [selected, setSelected] = useState<Name>('fait_immatriculations_modeles')
  const shown = byName(selected)
  const linked = intelligence.relations.filter((r) => r.de === selected || r.vers === selected)
  const near = new Set<string>([selected, ...linked.flatMap((r) => [r.de, r.vers])])

  return (
    <div className="schema">
      <div className="schema-canvas" style={{ aspectRatio: `${WIDTH} / ${HEIGHT}` }}>
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} aria-hidden>
          {intelligence.relations.map((relation) => {
            const active = linked.includes(relation)
            return (
              <path
                key={`${relation.de}-${relation.vers}`}
                className={active ? 'is-active' : undefined}
                d={route(byName(relation.de), byName(relation.vers))}
              />
            )
          })}
        </svg>
        {TABLES.map((table) => {
          const height = isFact(table.name) ? BOX.fact : BOX.height
          const top = table.y - (height - BOX.height) / 2
          return (
            <button
              key={table.name}
              type="button"
              className={`table-box is-${table.kind}${isFact(table.name) ? ' is-fact' : ''}${near.has(table.name) ? '' : ' is-far'}`}
              style={{
                left: `${(100 * table.x) / WIDTH}%`,
                top: `${(100 * top) / HEIGHT}%`,
                width: `${(100 * BOX.width) / WIDTH}%`,
                height: `${(100 * height) / HEIGHT}%`,
              }}
              aria-pressed={table.name === selected}
              onClick={() => setSelected(table.name)}
            >
              {/* Un nom trop long passe à la ligne après « immatriculations_ ». */}
              <span>
                {table.name.split(/(?<=immatriculations_)/).map((part) => (
                  <Fragment key={part}>
                    {part}
                    <wbr />
                  </Fragment>
                ))}
              </span>
              <small>{integer(engineering.tables[table.name])} lignes</small>
            </button>
          )
        })}
      </div>
      <ul className="schema-key">
        <li className="is-aee">
          <i /> AEE
        </li>
        <li className="is-sdes">
          <i /> SDES
        </li>
        <li className="is-shared">
          <i /> communes aux deux
        </li>
      </ul>
      <div className="schema-detail" aria-live="polite">
        <p>
          <code>{shown.name}</code>
          <br />
          {shown.text}
        </p>
        <p>
          Relations :{' '}
          {linked.map((r) => `${r.de === selected ? r.vers : r.de} (${r.cle})`).join(', ')}.
        </p>
      </div>
      <ul className="schema-list">
        {FACTS.map((fact) => (
          <li key={fact.name}>
            <code>{fact.name}</code>
            <span>{fact.text}</span>
            <span>
              Dimensions :{' '}
              {intelligence.relations
                .filter((r) => r.de === fact.name)
                .map((r) => r.vers.replace('dim_', ''))
                .join(', ')}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}
