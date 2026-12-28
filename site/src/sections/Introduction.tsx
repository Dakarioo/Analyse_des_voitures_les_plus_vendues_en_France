import {
  ArrowDown,
  ChartColumnIncreasing,
  TrendingDown,
  Database,
  Trophy,
  ArrowUpRight,
} from 'lucide-react'
import { Author } from '../components/Author'
import { Plate } from '../components/Plate'
import { engineering, intelligence, summary } from '../lib/content'
import { integer, list, percent, signedPercent } from '../lib/format'

const { marche: market, modeles: models, recent } = summary
const rivals = models.premiers.filter((item) => item.modele !== 'Renault Clio')

export function Introduction() {
  const year = summary.derniere_annee
  const lines = Math.floor(engineering.lignes_lues / 1e6)
  return (
    <section id="introduction" className="intro" aria-labelledby="titre">
      <div className="cover">
        <div className="wrap">
          <div className="cover-art">
            <img
              src={`${import.meta.env.BASE_URL}clio.webp`}
              alt="Illustration d’une Renault Clio sur la route, modèle le plus souvent en tête du classement."
              width="1536"
              height="1024"
              fetchPriority="high"
            />
          </div>
          <div className="hero">
            <p className="eyebrow">
              Étude automobile{' '}
              <span>
                {summary.premiere_annee} – {recent.annee}
              </span>
            </p>
            <h1 id="titre">
              Quelles voitures <br />
              dominent le <br />
              <em>marché français&nbsp;?</em>
            </h1>
            <p className="lead">
              Analyse des immatriculations de voitures neuves en France par modèle, marque,
              motorisation et territoire.
            </p>
            <p className="actions">
              <a className="button" href="#resultats">
                Explorer les résultats <ArrowDown size={18} aria-hidden />
              </a>
              <a className="button button-plain" href="#power-bi">
                <ChartColumnIncreasing size={19} aria-hidden /> Rapport Power BI
              </a>
            </p>
            <p className="byline">
              Par <Author />
            </p>
          </div>
        </div>
      </div>
      <div className="wrap">
        <dl className="metrics" aria-label="Chiffres clés">
          <div>
            <dt>
              Immatriculations<small>Voitures neuves · {year} · SDES</small>
            </dt>
            <dd>
              <Plate year={year}>{integer(market.volume)}</Plate>
            </dd>
          </div>
          <div>
            <dt>
              Marché en {year}
              <small>Par rapport à 2019 · SDES</small>
            </dt>
            <dd className="decline">
              <TrendingDown aria-hidden />
              {signedPercent(market.variation_2019_pct)}
            </dd>
          </div>
          <div>
            <dt>
              Années en tête pour la Clio
              <small>AEE · {year} provisoire</small>
            </dt>
            <dd>
              <Trophy aria-hidden />
              {models.annees_en_tete} <span>sur</span> {models.premiers.length}
            </dd>
          </div>
          <div>
            <dt>
              Lignes de données lues<small>ETL · France et Europe</small>
            </dt>
            <dd>
              <Database aria-hidden />
              {lines} M
            </dd>
          </div>
        </dl>

        <div className="leaders">
          <p className="eyebrow">Classement annuel</p>
          <div className="leaders-title">
            <h2>
              La Clio en tête {models.annees_en_tete} années sur {models.premiers.length}
            </h2>
            <a href="#modeles">
              Voir le top 10 <ArrowUpRight aria-hidden size={18} />
            </a>
          </div>
          <p>
            Seule la Peugeot 208 passe devant en {list(rivals.map((item) => item.annee))}. Chaque
            colonne indique le premier modèle et sa part des immatriculations de l’année.
          </p>
          <ol>
            {models.premiers.map(({ annee, modele, part_pct }) => (
              <li key={annee} className={modele === 'Renault Clio' ? undefined : 'rival'}>
                <time>{annee}</time>
                <b>
                  <span className="visually-hidden">{modele.split(' ')[0]} </span>
                  {modele.split(' ')[1]}
                </b>
                <span>{percent(part_pct)}</span>
              </li>
            ))}
          </ol>
          <p className="caption">
            <b>Source</b> Agence européenne pour l’environnement (AEE). Données {year} provisoires,
            générations d’un même modèle regroupées. <a href="#methode">Méthode et limites</a>
          </p>
        </div>
        <div className="key-figures">
          <section aria-labelledby="chiffres-marche">
            <h3 id="chiffres-marche">Le marché en transition</h3>
            <dl>
              <div>
                <dt>des voitures neuves de {year} sont hybrides</dt>
                <dd>{percent(summary.energies.hybrides_pct)}</dd>
              </div>
              <div>
                <dt>
                  de janvier à {recent.dernier_mois} {recent.annee}, face aux mêmes mois de{' '}
                  {recent.annee - 1}
                </dt>
                <dd>{signedPercent(recent.variation_pct)}</dd>
              </div>
            </dl>
            <a href="#energies">
              Comparer les motorisations <ArrowDown size={16} aria-hidden />
            </a>
          </section>
          <section aria-labelledby="chiffres-projet">
            <h3 id="chiffres-projet">Les contrôles de qualité</h3>
            <dl>
              <div>
                <dt>
                  contrôles sans échec critique avant publication des {engineering.tables_gold}{' '}
                  tables Gold
                </dt>
                <dd>{engineering.controles.length}</dd>
              </div>
              <div>
                <dt>valeurs du rapport Power BI recalculées en SQL, sans écart</dt>
                <dd>{integer(intelligence.valeurs_controlees)}</dd>
              </div>
            </dl>
            <a href="#donnees">
              Parcourir le pipeline ETL <ArrowDown size={16} aria-hidden />
            </a>
          </section>
        </div>
      </div>
    </section>
  )
}
