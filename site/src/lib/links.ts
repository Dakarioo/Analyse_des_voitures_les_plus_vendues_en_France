const REPOSITORY =
  'https://github.com/Dakarioo/Analyse_des_voitures_les_plus_vendues_en_France' as const

export const links = {
  repository: REPOSITORY,
  profile: 'https://github.com/Dakarioo',
  pbix: `${REPOSITORY}/raw/main/powerbi/Analyse_voitures_France.pbix`,
  archive: `${REPOSITORY}/archive/refs/heads/main.zip`,
  aee: 'https://www.eea.europa.eu/en/datahub/datahubitem-view/fa8b1229-3db6-495d-b18e-9c9b3267c02b',
  sdes: 'https://www.data.gouv.fr/datasets/immatriculations-de-vehicules-routiers',
  sdesMonthly:
    'https://www.statistiques.developpement-durable.gouv.fr/immatriculation-des-vehicules-routiers',
  insee: 'https://www.insee.fr/fr/information/2008466',
  map: 'https://github.com/gregoiredavid/france-geojson',
}

/** Lien vers un fichier du dépôt, avec les lignes concernées si elles sont données. */
export const file = (path: string, from?: number, to?: number) =>
  `${REPOSITORY}/blob/main/${path}${from ? `#L${from}-L${to}` : ''}`

export const folder = (path: string) => `${REPOSITORY}/tree/main/${path}`
