# Contrôles visuels

Contrôles faits le 28 décembre 2026 dans Power BI Desktop 2.161.851.0, rapport ouvert et données chargées. Les chiffres sont contrôlés à part, dans [controles_mesures.csv](controles_mesures.csv).

Les filtres ont été essayés sur le rapport en cours de mise au point et sur le fichier `.pbix`. La dernière retouche, la précision d'un axe de la page 2, a été suivie d'un nouvel enregistrement, d'un nouveau contrôle des mesures et de nouvelles captures. Le filtre de marque, le filtre d'année et le bouton Réinitialiser de la page 2 ont été essayés sur ce fichier final, pas les autres filtres.

## Ouverture et chargement

| Point vérifié | Résultat |
|---|---|
| Ouverture du projet `.pbip` | Aucune erreur de lecture |
| Actualisation Power Query | Les 15 tables Gold sont chargées, avec le même nombre de lignes que les exports |
| Ouverture du fichier `.pbix` | Données présentes sans actualisation |
| Mesures en erreur | Aucune sur 91 |
| Relations | 12, toutes actives, à sens unique, sans ligne orpheline |
| Visuels en erreur | Aucun sur les cinq pages |

## Contenu des pages

| Page | Contenu vérifié | Capture |
|---|---|---|
| 1. Vue d'ensemble | Cinq indicateurs, courbe 2011-2025, motorisations, huit marques, comparaison mensuelle, constats | [01](../exports/captures/01_vue_ensemble.png) |
| 2. Modèles et constructeurs | Dix modèles, dix marques, tableau complet, parts depuis 2011, comparateur | [02](../exports/captures/02_modeles_constructeurs.png) |
| 3. Évolution historique | Courbe et variations annuelles, avant et après 2020, parts des marques, matrice des rangs | [03](../exports/captures/03_evolution_historique.png) |
| 4. Motorisations et territoires | Motorisations, acheteurs, carte, 101 départements, 18 régions | [04](../exports/captures/04_motorisations_territoires.png) |
| Méthode et limites | Réserves, sources, écart AEE et SDES, 28 contrôles de qualité | [05](../exports/captures/05_methode_limites.png) |

## Présentation

| Point vérifié | Résultat |
|---|---|
| Ordre des mois | Janvier à décembre |
| Nombres | Espace pour les milliers, virgule décimale, signe sur les variations |
| Alignement et débordements | Aucun texte coupé dans l'état d'ouverture, cadres alignés |
| Couleurs | Une motorisation garde sa couleur d'un visuel à l'autre |
| Sources | Citées en pied de chaque page |
| Données provisoires | « Provisoire » dans les titres de 2025 pour les marques et les modèles |
| Année 2026 | Limitée à janvier-novembre, comparée à la même période de 2025 |

## Filtres et navigation

| Essai | Résultat observé |
|---|---|
| Page 1, année 2019 | 2 258 277 immatriculations, électrique à 1,9 %, 62 marques, 412 modèles. La courbe annuelle et les mois ne changent pas |
| Page 1, Réinitialiser | Retour à 2025 et à la période 2011-2025 |
| Bouton « Méthode et limites » | Ouvre la page de méthode |
| Page 2, énergie électrique | Renault 5 E-Tech première, 40 836 et 12,00 % |
| Page 2, marque Alfa Romeo et année 2022 | Trois modèles, 3 106 immatriculations. Les rangs restent nationaux |
| Page 2, comparateur avec la Tesla Model Y | 19 232 en 2025, rang 17. Valeur vide en 2020 |
| Page 2, survol de la Peugeot 208 | L'[infobulle](../exports/captures/06_infobulle.png) donne volume, part, rang et évolution |
| Page 2, Réinitialiser | Retour à 2025, toutes énergies et toutes marques |
| Page 3, période 2011-2019 | Courbes et matrice réduites. « Avant et après 2020 » ne change pas |
| Page 3, marque Alfa Romeo | Parts et rangs filtrés, marché national inchangé |
| Page 3, Réinitialiser | Retour à l'état de départ |
| Page 4, région Bretagne | Quatre départements, électrique à 20,1 % |
| Page 4, zone outre-mer | Cinq départements, de 8,9 à 2,3 %. La métropole est grisée |
| Page 4, personnes physiques | Haute-Corse première avec 29,8 %. Les classes de la carte sont recalculées |
| Page 4, Réinitialiser | Retour à l'état de départ |

## Défauts corrigés

| Défaut | Correction |
|---|---|
| Le bouton Réinitialiser rétablissait la période 2010-2026 | Le signet conserve maintenant les bornes du filtre |
| Les alertes de qualité apparaissaient comme des échecs | Colonne `resultat`, qui distingue alerte et échec |
| Valeurs des indicateurs rognées, filtre de période réduit à une icône | Tailles et hauteurs revues |
| Classements incomplets, régions coupées | Dimensions des visuels revues |
| « 0 % » répété sur l'axe des parts pour une petite marque | Une décimale ajoutée à l'axe |

## Points non vérifiés

- Publication et affichage dans le service Power BI.
- Affichage sur téléphone : aucune disposition n'a été préparée.
- Lecture avec un lecteur d'écran. Les textes de remplacement existent, leur restitution n'a pas été écoutée.
- Export en PDF ou en PowerPoint depuis Power BI Desktop.
- Modification du paramètre `DossierExports` sur un autre poste.
