# Phase 01 : rapport d'audit des sources

Audit réalisé le 28 décembre 2026. L'analyse détaillée de chaque source est dans [docs/01_AUDIT_SOURCES.md](../docs/01_AUDIT_SOURCES.md).

## 1. Résumé exécutif

Le projet est faisable avec des données ouvertes. L'Agence européenne pour l'environnement (AEE) publie toutes les immatriculations par modèle depuis 2010. Le SDES publie le total officiel du marché, par département, par énergie et par mois.

Trois limites encadrent l'analyse :

- aucune source ouverte ne croise modèle et région ;
- les volumes par modèle n'ont un périmètre stable que de 2020 à 2025 ;
- les classements de la PFA et du CCFA, repris par la presse, ne sont pas réutilisables sans accord.

Onze sources ou familles de sources ont été examinées. Quatre sont intégrées.

## 2. Sources explorées

| Source | Décision |
|---|---|
| AEE, surveillance du CO2 des voitures neuves | Retenue |
| SDES, fichier communal annuel | Retenue |
| SDES, série mensuelle nationale | Retenue |
| Insee, tableaux de l'économie française | Complémentaire, pour contrôle |
| SDES, classeurs mensuels par région et département | Complémentaire, non intégrée |
| Insee, banque de données macroéconomiques | À vérifier |
| ADEME, Car Labelling | Rejetée |
| PFA, classements mensuels | Rejetée |
| CCFA, statistiques | Rejetée |
| FIEV, statistiques | Rejetée |
| Copies tierces | Rejetée |

## 3. Sources retenues et écartées

**Retenues.** L'AEE est la seule source ouverte exhaustive par modèle. Le SDES est la référence officielle du marché. L'Insee fournit un point de comparaison indépendant pour trois constructeurs.

**Écartées pour des raisons de droits.** La PFA interdit toute reproduction ou utilisation sans accord écrit. Le CCFA et la FIEV réservent leurs droits. Aucun de leurs classements n'a été téléchargé. L'extraction de tableaux PDF prévue pour la PFA n'a donc pas été développée : la condition, une source confirmée par l'audit, n'est pas remplie. La même technique sert aux PDF de l'Insee.

**Écartée pour son contenu.** Les listes de modèles de l'ADEME sont partielles et classées par émissions.

## 4. Adresses vérifiées

Réponses obtenues le 28 décembre 2026.

| Adresse | Réponse |
|---|---|
| <https://www.data.gouv.fr/datasets/immatriculations-de-vehicules-routiers> | 200 |
| <https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles/47354cb5-a501-446c-a4f7-1840d6e92f05> | 200 |
| <https://www.statistiques.developpement-durable.gouv.fr/immatriculations-de-voitures-particulieres-neuves-en-novembre-2026> | 200 |
| <https://www.eea.europa.eu/en/datahub/datahubitem-view/fa8b1229-3db6-495d-b18e-9c9b3267c02b> | 200 |
| <https://www.eea.europa.eu/en/legal-notice> | 200 |
| Sept archives sous `https://dis2datalake.blob.core.windows.net/discodata/co2emission/` | 200 |
| Trois fiches PDF sous `https://www.insee.fr/fr/statistiques/fichier/` | 200 |
| <https://carlabelling.ademe.fr/chiffrescles/render/all/pdf> | 200 |
| <https://discodata.eea.europa.eu/> | 503, en panne |
| `https://sdi.eea.europa.eu/catalogue/` | 503, en panne |
| `https://co2cars.apps.eea.europa.eu/` | Connexion refusée |

## 5. Formats réellement téléchargés

| Source | Fichiers | Format | Taille |
|---|---|---|---|
| AEE | 7 | CSV dans des ZIP | 1 761 Mo |
| SDES, fichier communal | 1 | CSV | 122,5 Mo |
| SDES, série mensuelle | 1 | CSV | 6 ko |
| Insee | 3 | PDF | 214 ko |

## 6. Licences et redistribution

| Source | Conditions | Conséquence dans le dépôt |
|---|---|---|
| AEE | Réutilisation libre, y compris commerciale, avec mention de l'AEE | Tables dérivées publiées, mention obligatoire |
| SDES | Licence Ouverte 2.0 | Tables dérivées publiées |
| Insee | Licence Ouverte 2.0, données d'origine CCFA | Contrôle seulement ; ni les PDF ni leurs volumes ne sont publiés |

Aucune donnée brute n'est publiée. Le manifeste permet de retrouver chaque fichier.

## 7. Couverture historique

| Donnée | Couverture |
|---|---|
| Volumes par modèle et motorisation | 2010-2025, 2025 provisoire |
| Volumes par département et motorisation | 2010-2025 |
| Volumes mensuels | Janvier 2010 à novembre 2026 |
| Contrôle par constructeur | 2010-2013 |

## 8. Variables disponibles

| Variable | AEE | SDES annuel | SDES mensuel | Insee |
|---|---|---|---|---|
| Année | Oui | Oui | Oui | Oui |
| Mois | Depuis 2021, non exploité | Non | Oui | Non |
| Marque | Oui | Non | Non | Trois constructeurs |
| Modèle | Oui, sans la génération | Non | Non | Non |
| Motorisation | Oui | Oui | Non | Non |
| Département | Non | Oui | Non | Non |
| Type d'acheteur | Non | Oui | Non | Non |

## 9. Qualité initiale

| Constat | Mesure |
|---|---|
| Identifiants répétés, lignes françaises de l'AEE | 0 |
| Lignes répétées, voitures du fichier communal | 0 |
| Volumes illisibles, fichier communal | 0 |
| Somme des mois face au total annuel, 16 années | Écart nul |
| Voitures de l'AEE sans nom de modèle | 387 sur 31 702 401 |
| Écart entre AEE et SDES | De -2,41 % à +5,19 % |

## 10. Limites méthodologiques

- **Immatriculation et vente.** L'indicateur compte aussi les véhicules de démonstration et ceux des concessionnaires.
- **Périmètre de l'AEE.** Il change en 2012, 2015, 2016, 2019 et 2020. L'inclusion des versions société expliquerait l'essentiel de l'écart depuis 2020. C'est une hypothèse, cohérente avec les chiffres.
- **Champ du SDES.** France avec outre-mer depuis 2011. La colonne 2010 n'est pas décrite par la documentation.
- **Générations.** L'AEE ne les distingue pas. Ses classements diffèrent donc de ceux de la presse.
- **Hybrides.** Non distingués avant 2019 dans l'AEE.
- **Gammes imprécises.** Mini et, au début de la période, les SUV de BMW.

## 11. Risques

| Risque | Probabilité | Parade |
|---|---|---|
| Nouvelle panne ou déplacement des archives de l'AEE | Moyenne | Copie locale dans Bronze, empreintes, copies 2010-2017 sur Internet Archive |
| Adresse de stockage de l'AEE non confirmée par une page officielle | Faible | Totaux recoupés avec le SDES ; comparer aux liens officiels une fois le service rétabli |
| Révision de l'année 2025 | Certaine | Statut provisoire, nouvelle version dans un autre dossier |
| Changement de page mensuelle du SDES | Certaine | Adresse dans la configuration |
| Nouveaux libellés de modèles | Certaine | Libellé conservé, contrôle de couverture des règles |

## 12. Périmètre analytique retenu

- Voitures particulières neuves, premières immatriculations, France avec outre-mer.
- Période importée : 2010-2025. Période de référence : 2011-2025.
- Comparaison directe des volumes par modèle : 2020-2025.
- Année 2026 : série mensuelle seulement, jusqu'en novembre.
- Deux analyses séparées : modèle par motorisation (AEE), département par motorisation (SDES).

## 13. Recommandations pour l'ETL

1. Lire les archives de l'AEE en flux et filtrer un seul statut par année, pour ne pas compter une voiture en provisoire puis en définitif.
2. Additionner la colonne de volume, car une ligne vaut plusieurs véhicules avant 2017.
3. Calculer les parts des modèles sur le total de l'AEE.
4. Marquer les ruptures de périmètre dans les tables.
5. Conserver chaque libellé d'origine et la règle appliquée.
6. Garder l'Insee comme contrôle, sans l'intégrer aux faits.

## Bilan de la phase

| État | Éléments |
|---|---|
| Réalisé | Recherche, lecture des conditions de réutilisation, téléchargement de 12 fichiers, matrice et décisions |
| Testé | Adresses, schémas, totaux, doublons, extraction des trois PDF |
| Échoué | Accès à Discodata, au catalogue SDI et à l'application de l'AEE, tous en panne ; série mensuelle de l'Insee non trouvée |
| Reste à faire | Confirmer les adresses de l'AEE une fois ses services rétablis ; demander un accord à la PFA si ses classements deviennent nécessaires |
