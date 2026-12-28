# Qualité des données

Les résultats de la dernière exécution sont dans [reports/RAPPORT_QUALITE.md](../reports/RAPPORT_QUALITE.md), généré par le pipeline. Ce document explique les contrôles et la façon de lire leurs résultats.

## Principe

Un contrôle est **critique** ou d'**alerte**. L'échec d'un contrôle critique empêche la construction de Gold : la base précédente reste en place. Une alerte ne bloque rien, mais elle signale une limite à connaître avant d'interpréter les chiffres.

Les seuils sont dans `config/pipeline.yaml`.

## Contrôles

| Contrôle | Niveau | Ce qui est vérifié |
|---|---|---|
| S1 | Critique | L'empreinte de chaque fichier Bronze est celle du manifeste |
| S2 | Critique | Les tables Silver ont les colonnes et les types attendus |
| S3 | Critique | Aucune valeur ne manque dans Silver |
| S4 | Critique | Aucune ligne n'est répétée au grain de la table |
| S5 | Critique | Aucun identifiant n'est répété dans les sources |
| S6 | Alerte | Tous les documents ont été lus |
| M1 | Critique | Les volumes sont entiers et positifs |
| M2 | Critique | Volume extrait = volume Silver + volume rejeté |
| M3 | Alerte | Au moins 90 % du volume passe par une règle explicite de modèle |
| M4 | Alerte | Au plus 0,1 % du volume n'a pas de nom de modèle |
| M5 | Critique | Deux modèles ne diffèrent pas par la seule casse, que Power BI ignore |
| H1 | Critique | Toutes les années demandées sont présentes |
| H2 | Critique | La série mensuelle n'a pas de trou |
| H3 | Alerte | Le marché ne varie pas de plus de 30 % en un an |
| H4 | Alerte | Aucune marque de plus de 3 000 voitures ne perd plus de 80 % en un an |
| H5 | Alerte | Aucune année n'est provisoire |
| A1 | Critique | La somme des mois égale le total annuel, à 0,1 % près |
| A2 | Critique | Le total AEE est à moins de 10 % du total SDES |
| A3 | Alerte | Le même écart reste sous 5 % |
| A4 | Alerte | Cet écart ne varie pas de plus de 1,5 point en un an |
| A5 | Alerte | La répartition par énergie diffère de moins de 2 points entre AEE et SDES |
| A6 | Alerte | Les volumes par constructeur sont à moins de 5 % de ceux de l'Insee |
| G1 | Critique | Les clés primaires sont uniques |
| G2 | Critique | Toutes les clés étrangères existent |
| G3 | Critique | Les totaux Gold égalent les totaux Silver |
| G4 | Critique | Les parts de marché totalisent 100 % chaque année |
| G5 | Critique | Les rangs annuels commencent à 1 |
| G6 | Critique | La marque du fait est celle du modèle |

## Résultats du 28 décembre 2026

28 contrôles exécutés, 24 réussis, 4 alertes, aucun échec critique.

### Alertes et interprétation

**H4, effondrement d'une marque.** Quatre cas, de nature différente :

- Chevrolet 2015 et Smart 2020 correspondent à des décisions commerciales connues : retrait de Chevrolet d'Europe, passage de Smart au tout électrique.
- Lynk & Co 2024 passe de 3 307 à 519 voitures. La cause n'a pas été recherchée.
- Land Rover 2025 passe de 11 000 à 818 voitures dans un fichier provisoire. La déclaration semble incomplète. Ne pas commenter les volumes de Land Rover ni de Jaguar en 2025.

**H5, année provisoire.** Les volumes par modèle de 2025 seront remplacés par une version définitive.

**A3, écart de 2016.** Le total de l'AEE dépasse celui du SDES de 5,19 %.

**A4, ruptures de périmètre.** L'écart change nettement en 2012, 2015, 2016, 2019 et 2020. Une hausse de volume d'un modèle entre 2014 et 2016 peut donc venir en partie de la source. La colonne `comparaison_fiable` des indicateurs vaut faux pour ces années.

### Recoupements externes

| Comparaison | Résultat |
|---|---|
| Somme des mois et total annuel du SDES, 16 années | Écart nul |
| Total AEE et total SDES, 2020-2025 | Entre +3,7 % et +4,1 % |
| Répartition par énergie, AEE et SDES | Écart maximal de 1,92 point (diesel, 2018) |
| Peugeot, Citroën et Renault-Dacia face à l'Insee, 2010-2013 | Écart maximal de 3,46 % (Peugeot, 2011) |

## Quarantaine

Une ligne est rejetée si sa catégorie n'est pas une voiture particulière, si son énergie est inconnue, si son volume est nul, négatif ou non entier, si son année sort de la période, ou si son département ou le statut de l'acheteur est inconnu.

L'exécution du 28 décembre 2026 a rejeté une seule ligne : un Mercedes Vito de 2021 homologué comme utilitaire. Le volume rejeté est d'une voiture.

Les lignes d'autres pays ou d'autres catégories de véhicules sont écartées dès la lecture. Elles sont comptées dans le rapport, mais ce ne sont pas des rejets.

## Ce que ces contrôles ne prouvent pas

- Ils ne vérifient pas chaque modèle contre une source indépendante, faute de source ouverte.
- L'explication de l'écart entre AEE et SDES par les versions société reste une hypothèse.
- Le SDES et l'AEE partent tous deux de données administratives françaises. Une erreur commune aux deux resterait invisible.
