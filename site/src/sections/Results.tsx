import { Chapter } from '../components/Plate'
import { BrandsChart } from '../charts/BrandsChart'
import { BuyersChart } from '../charts/BuyersChart'
import { Deferred } from '../charts/ChartFrame'
import { EnergyChart } from '../charts/EnergyChart'
import { MapChart } from '../charts/MapChart'
import { MarketChart } from '../charts/MarketChart'
import { MonthlyChart } from '../charts/MonthlyChart'
import { RankingChart } from '../charts/RankingChart'
import { Finding } from '../components/Finding'
import { summary } from '../lib/content'
import { integer, list, ordinal, percent, signedPercent } from '../lib/format'

const {
  marche: market,
  recent,
  modeles: models,
  marques: brands,
  energies: energy,
  territoires: areas,
  acheteurs: buyers,
} = summary
const first = summary.premiere_annee
const last = summary.derniere_annee
const span = `${first}-${last}`
const AEE = "Agence européenne pour l'environnement (AEE)"
const SDES = 'SDES, Rsvero'
const rivalYears = models.premiers
  .filter((item) => item.modele !== 'Renault Clio')
  .map((item) => item.annee)

const FINDINGS = [
  {
    id: 'marche',
    rubric: '01 · Marché',
    title: 'Le marché reste loin de son niveau de 2019',
    figure: signedPercent(market.variation_2019_pct),
  },
  {
    id: 'modeles',
    rubric: '02 · Modèles',
    title: 'La Renault Clio domine presque sans interruption',
    figure: `${models.annees_en_tete} sur ${models.premiers.length}`,
  },
  {
    id: 'constructeurs',
    rubric: '03 · Constructeurs',
    title: 'Dacia double sa part, Citroën perd la moitié de la sienne',
    figure: percent(brands.dacia.fin_pct),
  },
  {
    id: 'energies',
    rubric: '04 · Motorisations',
    title: 'Une voiture neuve sur deux est hybride',
    figure: percent(energy.hybrides_pct),
  },
  {
    id: 'territoires',
    rubric: '05 · Territoires',
    title: "L'électrique pèse trois fois plus en métropole qu'outre-mer",
    figure: percent(areas.metropole_pct),
  },
  {
    id: 'recent',
    title: "Le marché remonte en 2026, l'électrique avance par les personnes morales",
    figure: signedPercent(recent.variation_pct),
  },
] as const

export function Results() {
  return (
    <section id="resultats" className="results" aria-labelledby="resultats-titre">
      <div className="wrap">
        <Chapter number="01">Résultats</Chapter>
        <div className="section-head">
          <h2 id="resultats-titre">Ce que montrent les immatriculations</h2>
          <p>
            Sélectionnez un constat pour rejoindre son graphique. Explorez les valeurs à la souris,
            au doigt ou avec les flèches du clavier.
          </p>
        </div>
        <ol className="findings-index">
          {FINDINGS.map((item) => (
            <li key={item.id}>
              <a href={`#${item.id}`}>
                <span>{item.title}</span>
                <b>{item.figure}</b>
              </a>
            </li>
          ))}
        </ol>

        <Finding
          {...FINDINGS[0]}
          label={`d'immatriculations en ${last} par rapport à 2019`}
          period={span}
          source={SDES}
          caution="Les données décrivent la baisse. Elles n'en donnent pas la cause."
          chart={
            <Deferred height={500} series={['marche']}>
              {(data) => <MarketChart data={data} />}
            </Deferred>
          }
        >
          <p>
            La moyenne annuelle passe de {integer(market.moyenne_avant)} voitures entre 2011 et 2019
            à {integer(market.moyenne_apres)} depuis 2020.
          </p>
          <p>
            L'année 2020 marque la rupture : {integer(-market.chute_2020)} voitures de moins en un
            an, soit {signedPercent(market.chute_2020_pct)}. Le rebond de 2023 (
            {signedPercent(market.rebond_2023_pct)}) est suivi de deux nouvelles baisses.
          </p>
        </Finding>

        <Finding
          {...FINDINGS[1]}
          label={`années où la Clio est le premier modèle, de ${first} à ${last}`}
          period={`${span}, ${last} provisoire`}
          source={AEE}
          caution="Les générations d'un modèle sont confondues. Le périmètre de la source change plusieurs fois jusqu'en 2020 : avant cette date, comparer les parts et les rangs, pas les volumes."
          chart={
            <Deferred height={860} series={['modeles']}>
              {(data) => <RankingChart data={data} />}
            </Deferred>
          }
        >
          <p>
            Seule la Peugeot 208 lui prend la première place, en {list(rivalYears)}. En {last}, la
            Clio réunit {percent(models.clio.part_pct)} des immatriculations et la 208{' '}
            {percent(models.peugeot_208.part_pct)}.
          </p>
          <p>
            La Renault 5 E-Tech gagne {models.renault_5.rang_precedent - models.renault_5.rang}{' '}
            places en un an et atteint le {ordinal(models.renault_5.rang)} rang. Elle représente{' '}
            {percent(models.renault_5.part_des_electriques_pct)} des électriques neuves.
          </p>
        </Finding>

        <Finding
          {...FINDINGS[2]}
          label={`part de Dacia en ${last}, contre ${percent(brands.dacia.debut_pct)} en ${first}`}
          period={`${span}, ${last} provisoire`}
          source={AEE}
          caution="Il s'agit de marques, et non de groupes. Land Rover et Jaguar ne sont pas proposées : leur déclaration de 2025 semble incomplète."
          chart={
            <Deferred height={600} series={['marques']}>
              {(data) => <BrandsChart data={data} />}
            </Deferred>
          }
        >
          <p>
            Citroën suit le chemin inverse, de {percent(brands.citroen.debut_pct)} à{' '}
            {percent(brands.citroen.fin_pct)}. Dacia la devance depuis {brands.dacia_devant_depuis}.
          </p>
          <p>
            Renault et Peugeot gardent les deux premières places en {last}, mais leur part cumulée
            recule de {percent(brands.renault.debut_pct + brands.peugeot.debut_pct)} à{' '}
            {percent(brands.renault.fin_pct + brands.peugeot.fin_pct)}.
          </p>
        </Finding>

        <Finding
          {...FINDINGS[3]}
          label={`de voitures hybrides en ${last}, contre ${percent(energy.hybrides_2019_pct)} en 2019`}
          period={span}
          source={SDES}
          caution={`La micro-hybridation compte comme hybride. Le graphique range les hybrides diesel avec les hybrides : le diesel seul y est à ${percent(energy.diesel_thermique_pct)}.`}
          chart={
            <Deferred height={620} series={['energies']}>
              {(data) => <EnergyChart data={data} />}
            </Deferred>
          }
        >
          <p>
            Les hybrides sans prise en forment l'essentiel : {percent(energy.non_rechargeables_pct)}{' '}
            du marché, contre {percent(energy.rechargeables_pct)} pour les rechargeables.
          </p>
          <p>
            Le diesel, hybrides compris, tombe de {percent(energy.diesel_debut_pct)} en {first} à{' '}
            {percent(energy.diesel_fin_pct)}. L'électrique atteint {percent(energy.electrique_pct)},
            soit {integer(energy.electriques)} voitures.
          </p>
        </Finding>

        <Finding
          {...FINDINGS[4]}
          wide
          label={`d'électriques en métropole en ${last}, contre ${percent(areas.outre_mer_pct)} outre-mer`}
          period={span}
          source={SDES}
          caution={
            <>
              Le lieu d'immatriculation n'est pas le lieu d'usage :{' '}
              {percent(areas.premiers[0]!.personnes_morales_pct, 0)} des voitures des Hauts-de-Seine
              sont au nom de personnes morales. Aucune source ouverte ne donne les modèles par
              département.
            </>
          }
          chart={
            <Deferred height={620} series={['territoires', 'carte']}>
              {(data, map) => <MapChart data={data} map={map} />}
            </Deferred>
          }
        >
          <p>
            {areas.premiers[0]!.nom} : {percent(areas.premiers[0]!.part_pct)}, la part la plus
            élevée. Suivent la {areas.premiers[1]!.nom} ({percent(areas.premiers[1]!.part_pct)}) et
            le {areas.premiers[2]!.nom} ({percent(areas.premiers[2]!.part_pct)}).{' '}
            {areas.derniers[0]!.nom} ferme le classement avec {percent(areas.derniers[0]!.part_pct)}
            . Paris n'est qu'à {percent(areas.paris.part_pct)}.
          </p>
        </Finding>

        <div id="recent" className="recent">
          <p className="kicker">Constat 06 · Actualité</p>
          <h3>{FINDINGS[5].title}</h3>
          <div className="recent-grid">
            <Finding
              id="recent-marche"
              level="h4"
              title={`${recent.annee}, à période égale`}
              figure={signedPercent(recent.variation_pct)}
              label={`de janvier à ${recent.dernier_mois} ${recent.annee}, face aux mêmes mois de ${recent.annee - 1}`}
              period={`Janvier à ${recent.dernier_mois} ${recent.annee}`}
              source={`${SDES}, série mensuelle`}
              caution={`L'année ${recent.annee} est incomplète : elle ne se compare pas à ${recent.annee - 1} entière. Les derniers mois peuvent être révisés.`}
              chart={
                <Deferred height={420} series={['marche']}>
                  {(data) => <MonthlyChart data={data.mensuel} />}
                </Deferred>
              }
            >
              <p>
                {integer(recent.cumul)} voitures, contre {integer(recent.cumul_precedent)}.{' '}
                {recent.mois_en_hausse} mois sur {recent.mois_publies} dépassent leur niveau de{' '}
                {recent.annee - 1}. En dessous : {list(recent.mois_en_baisse)}.
              </p>
            </Finding>
            <Finding
              id="recent-acheteurs"
              level="h4"
              title={`${last}, l'électrique selon l'acheteur`}
              figure={percent(buyers.electrique_morales_pct)}
              label={`d'électriques chez les personnes morales, contre ${percent(buyers.electrique_morales_2024_pct)} en ${last - 1}`}
              period={`2019-${last}`}
              source={SDES}
              caution="Les personnes morales réunissent entreprises, loueurs et administrations, sans distinction."
              chart={
                <Deferred height={420} series={['acheteurs']}>
                  {(data) => <BuyersChart data={data} />}
                </Deferred>
              }
            >
              <p>
                Chez les personnes physiques, la part recule de{' '}
                {percent(buyers.electrique_physiques_2024_pct)} à{' '}
                {percent(buyers.electrique_physiques_pct)}. Les personnes morales signent{' '}
                {percent(buyers.morales_du_marche_pct)} des immatriculations de {last}, contre{' '}
                {percent(buyers.morales_du_marche_debut_pct)} en {first}.
              </p>
            </Finding>
          </div>
        </div>

        <aside className="answer" aria-labelledby="reponse">
          <h3 id="reponse">Ce que l'étude répond</h3>
          <p>
            La hiérarchie des modèles bouge peu : la Clio et la 208 occupent le haut du classement,
            et les dix premiers modèles réunissent un tiers des immatriculations en {last} comme en{' '}
            {first} ({percent(models.part_dix_premiers_pct['2025'])} et{' '}
            {percent(models.part_dix_premiers_pct['2011'])}). Ce qui change, c'est l'énergie : le
            diesel dominait, les hybrides l'ont remplacé.
          </p>
          <p>
            Ces chiffres ne mesurent pas les seuls choix des ménages. Plus de la moitié des voitures
            neuves de {last} sont immatriculées par des personnes morales, et aucune source ouverte
            ne donne cette répartition par modèle.
          </p>
        </aside>
      </div>
    </section>
  )
}
