import { Chapter } from '../components/Plate'
import { Deferred } from '../charts/ChartFrame'
import { ScopeChart } from '../charts/ScopeChart'
import { engineering, summary } from '../lib/content'
import { french, integer, list, percent } from '../lib/format'
import { file } from '../lib/links'

const { recent, derniere_annee: last, perimetre: scope } = summary

const LIMITS = [
  {
    title: "Une immatriculation n'est pas une vente",
    text: `Une voiture de démonstration est immatriculée sans avoir été vendue à un client. Et ${percent(summary.acheteurs.morales_du_marche_pct)} des immatriculations de ${last} sont au nom de personnes morales, pas de particuliers.`,
  },
  {
    title: 'Deux producteurs, deux périmètres',
    text: "Le SDES donne le total officiel. L'AEE détaille les modèles, sur un périmètre un peu plus large. Leurs volumes ne s'additionnent jamais, et chaque part se calcule sur le total de sa propre source.",
  },
  {
    title: 'Avant 2020, des parts plutôt que des volumes',
    text: `Le périmètre de l'AEE change en ${list(scope.ruptures)}. Une hausse de volume entre deux de ces années peut venir de la source. De 2020 à ${last}, les volumes par modèle se comparent.`,
  },
  {
    title: 'Les générations sont confondues',
    text: 'La source déclare « CLIO », sans dire laquelle. Un classement qui sépare les générations, comme ceux repris par la presse, peut donc donner un ordre différent.',
  },
  {
    title: `${last} est provisoire pour les modèles`,
    text: "Les données de l'AEE seront remplacées par une version définitive. Les totaux du SDES ne sont pas concernés.",
  },
  {
    title: `${recent.annee} s'arrête en ${recent.dernier_mois}`,
    text: `La série mensuelle compte ${recent.mois_publies} mois. Elle n'est comparée qu'aux mêmes mois de ${recent.annee - 1}.`,
  },
  {
    title: 'Aucun modèle par département',
    text: "Aucune source ouverte retenue ne croise les deux. L'étude ne l'estime pas : répartir des totaux nationaux entre départements aurait produit des chiffres inventés.",
  },
]

const ALERTS: Record<string, string> = {
  H4: "Le retrait de Chevrolet d'Europe et le passage de Smart à l'électrique sont connus. La cause n'a pas été recherchée pour Lynk & Co. Pour Land Rover en 2025, la déclaration semble incomplète : la marque n'est pas commentée.",
  H5: `Les volumes par modèle de ${last} peuvent encore changer. Ils sont signalés comme provisoires partout où ils apparaissent.`,
  A3: "Cette année-là, le total de l'AEE dépasse nettement celui du SDES. Les volumes par modèle de 2016 ne sont pas commentés.",
  A4: "L'écart entre les deux sources change d'une année à l'autre. Les variations de volume par modèle sont masquées pour ces années.",
}

export function Methodology() {
  const alerts = engineering.controles.filter((check) => check.statut !== 'Réussi')
  return (
    <section id="methode" className="method" aria-labelledby="methode-titre">
      <div className="wrap">
        <Chapter number="04">Méthode et limites</Chapter>
        <div className="section-head">
          <h2 id="methode-titre">Ce que ces chiffres ne disent pas</h2>
          <p>
            L'étude compte des premières immatriculations de voitures particulières neuves. Voici ce
            qu'il faut savoir avant d'en tirer une conclusion.
          </p>
        </div>

        <dl className="limits">
          {LIMITS.map((limit, index) => (
            <div key={limit.title}>
              <dt>
                <span className="note-label">
                  {index === 0 ? 'À savoir' : index === 1 ? 'Sources' : 'Limite'}
                </span>
                {limit.title}
              </dt>
              <dd>{limit.text}</dd>
            </div>
          ))}
        </dl>

        <div className="split split-chart">
          <div>
            <h3>Pourquoi les volumes ne se comparent qu'à partir de 2020</h3>
            <p>
              Les deux totaux devraient évoluer ensemble. Quand leur écart change brusquement, c'est
              le contenu de la source qui a changé, pas le marché. Depuis 2020, l'écart reste entre{' '}
              {percent(scope.ecart_min_pct)} et {percent(scope.ecart_max_pct)}.
            </p>
            <p>
              Une explication est probable, sans être prouvée : l'AEE compterait des voitures
              transformées en version société, que le SDES classe parmi les utilitaires.
            </p>
          </div>
          <Deferred height={360} series={['marche']}>
            {(data) => <ScopeChart data={data.perimetre} />}
          </Deferred>
        </div>

        <h3 id="alertes">Les {alerts.length} alertes du contrôle qualité</h3>
        <p className="hint">
          Sur {integer(engineering.controles.length)} contrôles, aucun échec critique. Ces alertes
          restent affichées parce qu'elles limitent l'interprétation.
        </p>
        <dl className="alerts">
          {alerts.map((alert) => (
            <div key={alert.code}>
              <dt>
                <b>{alert.code}</b> {french(alert.libelle)}
              </dt>
              <dd>
                <p className="alert-measure">{french(alert.mesure)}</p>
                <p>{ALERTS[alert.code]}</p>
              </dd>
            </div>
          ))}
        </dl>

        <p className="further">
          Documentation complète : <a href={file('docs/01_AUDIT_SOURCES.md')}>audit des sources</a>,{' '}
          <a href={file('docs/03_QUALITE_DONNEES.md')}>qualité des données</a>,{' '}
          <a href={file('docs/08_PREMIERS_RESULTATS.md')}>quatorze résultats détaillés</a>,{' '}
          <a href={file('reports/RAPPORT_QUALITE.md')}>rapport de qualité</a>.
        </p>
      </div>
    </section>
  )
}
