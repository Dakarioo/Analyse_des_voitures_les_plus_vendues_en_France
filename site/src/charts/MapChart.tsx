import { scaleQuantile } from 'd3-scale'
import { useState } from 'react'
import { integer, ordinal, percent } from '../lib/format'
import type { AreaEnergy, AreaSeries, MapSeries } from '../lib/series'
import { ChartFrame } from './ChartFrame'
import { LineChart } from './LineChart'
import { INK, RAMPS } from './palette'

const ENERGIES: { key: AreaEnergy; name: string; title: string }[] = [
  { key: 'electrique', name: 'Électrique', title: "Part de l'électrique" },
  { key: 'hybride', name: 'Hybride', title: "Part de l'hybride" },
  { key: 'essence', name: 'Essence', title: "Part de l'essence" },
  { key: 'diesel', name: 'Diesel', title: 'Part du diesel' },
]

/** Part d'une énergie par département, avec le détail du département choisi. */
export function MapChart({ data, map }: { data: AreaSeries; map: MapSeries }) {
  const last = data.annees.length - 1
  const [energy, setEnergy] = useState<AreaEnergy>('electrique')
  const [year, setYear] = useState(last)
  const [selected, setSelected] = useState('92')
  const [hovered, setHovered] = useState<string | null>(null)

  const value = (area: AreaSeries['departements'][number]) => area.parts_pct[energy][year]!
  const ranked = data.departements.toSorted(
    (a, b) => value(b) - value(a) || a.code.localeCompare(b.code),
  )
  const ramp = RAMPS[energy]
  const color = scaleQuantile<string>().domain(ranked.map(value)).range(ramp)
  const limits = color.quantiles()
  const shown = data.departements.find((area) => area.code === (hovered ?? selected))!
  const rank = ranked.findIndex((area) => area.code === shown.code) + 1
  const title = ENERGIES.find((item) => item.key === energy)!.title
  const national = data.france[energy]
  const areas = (contours: Record<string, string>) => (
    <>
      {data.departements
        .filter((area) => contours[area.code])
        .map((area) => (
          <path
            key={area.code}
            d={contours[area.code]}
            fill={color(value(area))}
            onPointerEnter={(event) => event.pointerType === 'mouse' && setHovered(area.code)}
            onClick={() => setSelected(area.code)}
          />
        ))}
      <path className="map-shown" d={contours[shown.code]} />
    </>
  )

  return (
    <ChartFrame
      title={`${title} par département, ${data.annees[year]}`}
      subtitle="Cinq classes de même effectif. En haut à gauche, Paris et la petite couronne agrandis ; en dessous, l'outre-mer, hors échelle"
      table={{
        columns: ['Département', 'Rang', 'Part', 'Immatriculations'],
        rows: ranked.map((area, i) => [
          `${area.nom} (${area.code})`,
          i + 1,
          percent(value(area)),
          integer(area.volumes[year]!),
        ]),
      }}
    >
      <div className="controls">
        <div className="segments" role="group" aria-label="Énergie affichée">
          {ENERGIES.map((item) => (
            <button
              key={item.key}
              type="button"
              aria-pressed={item.key === energy}
              onClick={() => setEnergy(item.key)}
            >
              {item.name}
            </button>
          ))}
        </div>
        <label>
          Année{' '}
          <select value={year} onChange={(event) => setYear(Number(event.target.value))}>
            {data.annees.map((item, i) => (
              <option key={item} value={i}>
                {item}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="map-layout">
        <div className="map">
          <svg
            viewBox={`-6 -6 ${map.largeur + 12} ${map.hauteur + 12}`}
            role="img"
            aria-label={`Carte des départements. ${ranked[0]!.nom} en tête avec ${percent(value(ranked[0]!))}, ${ranked.at(-1)!.nom} en dernier avec ${percent(value(ranked.at(-1)!))}. Le tableau des valeurs suit.`}
            onPointerLeave={() => setHovered(null)}
          >
            {areas(map.contours)}
            <g className="map-zoom" transform="translate(2 2) scale(0.84)">
              {areas(map.encart.contours)}
            </g>
          </svg>
          <ul className="map-legend" aria-label="Classes de la carte">
            {ramp.map((shade, i) => (
              <li key={shade}>
                <i style={{ background: shade }} />
                {i === 0
                  ? `jusqu'à ${percent(limits[0]!)}`
                  : i === ramp.length - 1
                    ? `plus de ${percent(limits[i - 1]!)}`
                    : `${percent(limits[i - 1]!).replace(/\s?%/, '')} à ${percent(limits[i]!)}`}
              </li>
            ))}
          </ul>
        </div>

        <div className="map-detail">
          <label>
            Département{' '}
            <select value={selected} onChange={(event) => setSelected(event.target.value)}>
              {data.departements.map((area) => (
                <option key={area.code} value={area.code}>
                  {area.code} {area.nom}
                </option>
              ))}
            </select>
          </label>
          <p className="map-name">
            <span className="tag">{shown.code}</span> {shown.nom}
          </p>
          <p className="map-value">{percent(value(shown))}</p>
          <p className="map-note">
            {ordinal(rank)} département sur {ranked.length}. Part nationale :{' '}
            {percent(national[year]!)}. Volume : {integer(shown.volumes[year]!)} voitures neuves,
            région {shown.region}.
          </p>
          <LineChart
            years={data.annees}
            lines={[
              { name: shown.nom, values: shown.parts_pct[energy], color: ramp[3]! },
              { name: 'France', values: national, color: INK, dashed: true },
            ]}
            height={190}
            label={`Évolution, ${shown.nom} et France`}
            format={(v) => percent(v)}
            tick={(v) => percent(v, 0)}
          />
          <p className="map-key">
            <i style={{ background: ramp[3] }} /> {shown.nom}
            <i className="dashed" /> France
          </p>
        </div>
      </div>
    </ChartFrame>
  )
}
