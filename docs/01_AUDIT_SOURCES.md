# Audit des sources

Audit réalisé le 28 décembre 2026. Chaque adresse citée comme opérationnelle a été appelée ce jour-là. Les volumes viennent des fichiers téléchargés, pas des pages de présentation.

## Conclusion

Aucune source gratuite ne décrit à la fois les modèles, les départements et les mois. Le projet en combine donc trois, et une quatrième sert de contrôle :

- l'**Agence européenne pour l'environnement (AEE)** donne les volumes par modèle, de 2010 à 2025 ;
- le **SDES** (service statistique du ministère chargé des transports) donne le total officiel du marché, sa répartition par département et par énergie, et la série mensuelle ;
- l'**Insee** publie dans des fiches PDF les volumes de Peugeot, Citroën et Renault de 2010 à 2013, d'après le CCFA.

La PFA, le CCFA et la FIEV, qui diffusent les classements repris par la presse, sont écartés : leurs mentions légales interdisent la réutilisation sans accord écrit.

## Matrice des sources

| Source | Producteur | Période | Granularité | Format | Licence | Fiabilité | Automatisation | Décision |
|---|---|---|---|---|---|---|---|---|
| Surveillance des émissions de CO2 des voitures neuves | AEE, données transmises par l'administration française | 2010-2025, 2025 provisoire | Année, véhicule, marque, dénomination commerciale, énergie | CSV dans des ZIP | Réutilisation libre avec mention de l'AEE | Élevée, avec changements de périmètre | Oui, adresses fixes par version | Retenue |
| Immatriculations de véhicules neufs, niveau communal | SDES, Rsvero | 2010-2025 | Année, commune, énergie, statut de l'utilisateur | CSV par API | Licence Ouverte 2.0 | Élevée, source officielle | Oui, API DiDo | Retenue |
| Immatriculations mensuelles | SDES, Rsvero | Janvier 2010 à novembre 2026 | Mois, France entière | CSV | Licence Ouverte 2.0 | Élevée, source officielle | Oui, adresse à changer chaque mois | Retenue |
| Tableaux de l'économie française, fiche Automobile | Insee, d'après CCFA | 2010-2013 | Année, constructeurs français | PDF | Licence Ouverte 2.0 | Élevée, arrondie au millier dans deux éditions sur trois | Oui, documents figés | Complémentaire |
| Données mensuelles par région et département | SDES, Rsvero | 2011-2026 | Mois, département, énergie | XLSX | Licence Ouverte 2.0 | Élevée | Oui | Complémentaire, non intégrée |
| Chiffres clés Car Labelling | ADEME | Selon l'édition | Énergie, premiers modèles par classe de CO2 | PDF | Non vérifiée pour ce document | Moyenne pour cet usage | Partielle | Rejetée |
| Banque de données macroéconomiques | Insee | Séries longues | Mois, France, sans modèle | API SDMX | Licence Ouverte 2.0 | Élevée | Oui | À vérifier |
| Classements mensuels des modèles | PFA, d'après AAA DATA | Récente | Top 100 par génération | PDF | Reproduction et utilisation interdites sans accord écrit | Élevée | Non autorisée | Rejetée |
| Statistiques de marché | CCFA | Historique | Constructeurs, modèles | PDF | Droits strictement réservés | Élevée | Non autorisée | Rejetée |
| Statistiques de la filière | FIEV | Non évaluée | Non évaluée | PDF | Droits réservés | Non évaluée | Non autorisée | Rejetée |
| Copies tierces (dépôts scientifiques, agrégateurs) | Divers | Variable | Variable | Variable | Variable | Traçabilité insuffisante | Variable | Rejetée |

## Sources retenues

### AEE : immatriculations par modèle

- Présentation : <https://www.eea.europa.eu/en/datahub/datahubitem-view/fa8b1229-3db6-495d-b18e-9c9b3267c02b>
- Conditions de réutilisation : <https://www.eea.europa.eu/en/legal-notice>
- Fichiers : sept archives sous `https://dis2datalake.blob.core.windows.net/discodata/co2emission/`, listées dans `config/sources.yaml`

Le règlement (UE) 2019/631 oblige chaque État à déclarer les voitures neuves immatriculées. Chaque ligne décrit un véhicule, ou un groupe de véhicules identiques avant 2017.

**Ce qu'elle permet.** Le recensement de tous les modèles, sans seuil ni Top N. Les volumes par marque, par modèle et par énergie au même niveau. Seize années avec les mêmes colonnes.

**Ce qu'elle ne permet pas.** Aucune répartition par région ou département. Aucune distinction entre générations : la Clio IV et la Clio V sont déclarées `CLIO`. Aucun détail mensuel dans les tables construites : une date d'immatriculation existe dans les fichiers depuis 2021, elle n'est pas exploitée à ce stade.

**Limites méthodologiques.**

- Le périmètre a changé. L'écart au total du SDES passe de -2,4 % à +5,2 % selon l'année, puis reste entre +3,7 % et +4,1 % de 2020 à 2025.
- Cet écart a une explication probable, non prouvée : l'AEE retient la catégorie européenne M1, qui comprend les voitures transformées en version société. Le SDES classe ces dérivés parmi les utilitaires. En les ajoutant au total du SDES, l'écart tombe entre +0,3 % et +1,1 % sur 2020-2025.
- Les hybrides non rechargeables ne sont distingués qu'à partir de 2019. Avant, ils sont comptés en essence ou en diesel.
- Les libellés varient : `YARIS`, `TOYOTA YARIS` et `YARIS HYBRID` désignent la même gamme.
- L'année 2025 est provisoire. Land Rover y compte 818 voitures, contre 11 000 en 2024 : la déclaration semble incomplète.

**Risques techniques.** Les services de l'AEE étaient en panne pendant l'audit : Discodata, le catalogue SDI et l'application de visualisation ne répondaient pas ou renvoyaient l'erreur 503. Les archives ont été lues sur le stockage qui héberge les tables Discodata. Son adresse a été trouvée dans un connecteur open source public, et non sur une page de l'AEE. Les noms de tables, les versions et les colonnes correspondent à la documentation, et les totaux concordent avec ceux du SDES. Il faudra comparer ces adresses aux liens officiels une fois le service rétabli. Des copies des fichiers 2010-2017 existent aussi sur Internet Archive.

**Décision : retenue.** C'est la seule source ouverte et exhaustive par modèle.

### SDES : volumes par commune et par énergie

- Présentation : <https://www.data.gouv.fr/datasets/immatriculations-de-vehicules-routiers>
- API : <https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1/datafiles/47354cb5-a501-446c-a4f7-1840d6e92f05>

**Ce qu'elle permet.** Le total officiel du marché, sa répartition par département, par énergie (sept catégories) et par type d'acheteur.

**Ce qu'elle ne permet pas.** Aucune marque, aucun modèle.

**Limites méthodologiques.**

- Le SDES a adopté un nouveau champ en janvier 2022 et recalculé ses séries depuis 2011. Ce champ couvre la France avec les départements d'outre-mer, et non plus la seule métropole ([note méthodologique](https://www.hauts-de-france.developpement-durable.gouv.fr/IMG/pdf/methodologie_immatriculations_neuves_voitures_particulieres_2022-2.pdf)).
- Le fichier contient une colonne 2010, absente de cette description. L'année 2010 est importée mais reste hors de la période de référence, fixée à 2011-2025.
- 5 111 voitures ne sont rattachées à aucune commune et 55 525 ont un acheteur de statut inconnu, sur 30 938 393.

**Risques techniques.** Une colonne par année : le schéma change à chaque millésime. Le connecteur lit la date de millésime dans l'API et le pipeline refuse un fichier dont une colonne attendue manque.

**Décision : retenue**, comme total de référence.

### SDES : série mensuelle

- Présentation : <https://www.statistiques.developpement-durable.gouv.fr/immatriculations-de-voitures-particulieres-neuves-en-novembre-2026>

**Ce qu'elle permet.** Une série de 203 mois, brute et corrigée des saisons et des jours ouvrables. La somme des douze mois est égale au total annuel du fichier communal pour les seize années.

**Ce qu'elle ne permet pas.** Aucun détail par énergie, région ou modèle.

**Limites méthodologiques.** Les volumes sont en milliers, avec trois décimales. L'année 2026 s'arrête en novembre. Les derniers mois peuvent être révisés.

**Risques techniques.** L'adresse de la page change chaque mois : elle est à actualiser dans `config/sources.yaml`.

**Décision : retenue.**

### Insee : tableaux de l'économie française

- Fiches : [édition 2013](https://www.insee.fr/fr/statistiques/fichier/1374186/T13F183.pdf), [édition 2014](https://www.insee.fr/fr/statistiques/fichier/1288391/T14F183.pdf), [édition 2015](https://www.insee.fr/fr/statistiques/fichier/1288591/T15F183.pdf)
- Conditions de réutilisation : <https://www.insee.fr/fr/information/2008466>

**Ce qu'elle permet.** Un contrôle indépendant des volumes par constructeur au début de la période.

**Ce qu'elle ne permet pas.** Aucun modèle, aucune marque étrangère, rien après 2013.

**Limites méthodologiques.** Le champ est la France métropolitaine. La ligne « Renault » ne comprend pas Dacia jusqu'en 2012, puis la comprend en 2013 : cette année-là, PSA et Renault suffisent à former le total des marques françaises. Le contrôle compare donc Renault et Dacia ensemble.

**Risques techniques.** Deux tableaux sont côte à côte et le texte du PDF les mélange. L'extraction reconstruit le tableau d'après la position des mots, puis vérifie les totaux.

**Décision : complémentaire.** La source sert au contrôle et n'alimente aucune table de faits. Les PDF ne sont pas redistribués.

## Sources complémentaires ou à vérifier

**SDES, classeurs régionaux mensuels.** Ils croisent mois, département et énergie. Ils ne sont pas nécessaires au premier rapport, le fichier communal donnant déjà le détail annuel. À intégrer si le rapport doit montrer des saisons par région.

**Insee, banque de données macroéconomiques.** L'API répond, mais l'identifiant de la série mensuelle des immatriculations n'a pas été trouvé. La série ne donnerait rien de plus que celle du SDES.

## Sources rejetées

**PFA.** Les mentions légales du site interdisent toute reproduction, représentation, utilisation ou adaptation sans accord préalable et écrit. Le fichier `robots.txt` exclut nommément plusieurs robots. Aucun classement n'a été téléchargé et aucun analyseur de PDF n'a été écrit pour cette source. Deux autres raisons s'ajoutent : ces classements sont des Top 100, et ils séparent les générations.

**CCFA et FIEV.** Droits de reproduction réservés. Seules les pages d'accueil, les mentions légales et le fichier `robots.txt` ont été consultés.

**ADEME, Car Labelling.** Le [rapport](https://carlabelling.ademe.fr/chiffrescles/render/all/pdf) de 141 pages donne des totaux utiles pour recouper 2019 et 2020, mais ses listes de modèles sont partielles et classées par émissions de CO2.

**Copies tierces.** Un dépôt scientifique ou un agrégateur ajoute un intermédiaire sans apporter de donnée nouvelle.

Pour utiliser les classements de la PFA, il faudrait demander une autorisation écrite à la PFA ou à AAA DATA.

## Réponses aux questions décisives

| Question | Réponse |
|---|---|
| Les modèles sont-ils disponibles sur plusieurs années ? | Oui, de 2010 à 2025, avec l'AEE. |
| Top N ou recensement exhaustif ? | Recensement : 1 037 modèles, y compris ceux vendus à un seul exemplaire. |
| Les motorisations sont-elles au même niveau que les modèles ? | Oui, avec l'AEE. Le détail des hybrides non rechargeables commence en 2019. |
| Peut-on croiser région et modèle ? | Non. Aucune source ouverte ne le permet et le projet n'estime pas ce croisement. |
| Les parts de marché ont-elles un dénominateur cohérent ? | Oui. La part d'un modèle se calcule sur le total de l'AEE, jamais sur celui du SDES. |
| Le périmètre est-il homogène ? | De 2020 à 2025, oui. Avant, il change en 2012, 2015, 2016, 2019 et 2020. |

## Conséquences pour l'analyse

- Les volumes par modèle se comparent directement de 2020 à 2025. Sur une période plus longue, il faut préférer les rangs et les parts, moins sensibles au périmètre.
- Les volumes totaux du marché viennent toujours du SDES.
- Un classement tiré de l'AEE peut différer de ceux de la presse. En 2020, l'AEE place la Clio devant la 208 parce qu'elle additionne deux générations de Clio et inclut les versions société. La presse, d'après le CCFA, compte ces générations séparément.
