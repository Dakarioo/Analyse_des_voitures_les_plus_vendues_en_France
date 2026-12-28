# Conception du rapport Power BI

## Question et public

Le rapport répond à une question : comment les préférences des automobilistes français ont-elles évolué, et quels modèles et constructeurs dominent le marché des voitures neuves ?

Il s'adresse à un lecteur qui découvre le sujet. Chaque page porte une question en titre, et chaque graphique une phrase qui dit ce qu'il montre, sa source et sa réserve principale.

| Page | Question posée | Réponse en premier plan |
|---|---|---|
| Vue d'ensemble | Où en est le marché français des voitures neuves ? | Cinq indicateurs, puis la courbe annuelle |
| Modèles et constructeurs | Quels modèles et quelles marques dominent ? | Deux classements, puis le comparateur |
| Évolution historique | Comment le marché a-t-il changé depuis 2011 ? | Courbe annotée, parts des marques, matrice des rangs |
| Motorisations et territoires | Où et chez qui l'électrique progresse-t-il ? | Carte et classement des départements |
| Méthode et limites | Que mesurent ces chiffres ? | Réserves, sources, contrôles |

La page de méthode est masquée dans les onglets et s'ouvre par un bouton présent sur les quatre autres. Elle reste ainsi à un clic, sans compter comme une page d'analyse.

## Mise en page

- Format 16:9, canevas de 1 280 sur 720 pixels.
- Bandeau de navigation, titre et filtres en haut, sources en bas : leur place ne change pas d'une page à l'autre.
- Marges de 20 pixels, écarts de 8 à 10 pixels entre les cadres, coins de 6 pixels, bordure fine sans ombre.
- Aucun élément décoratif : ni image, ni dégradé, ni relief.

## Couleurs

| Rôle | Couleur |
|---|---|
| Fond de page | `#F1F3F5` |
| Cadres | `#FFFFFF`, bordure `#D9DDE3` |
| Texte principal et secondaire | `#23282E` et `#5B6470` |
| Couleur principale, bandeau et classements | `#1B2F45` |
| Accent, réservé à ce qu'il faut remarquer | `#C8442B` |

L'accent signale les points repères des courbes, l'année 2026, le modèle B du comparateur et les ruptures de périmètre. Hausses et baisses emploient un vert `#1F7A5C` et un rouge `#B3372B`, toujours accompagnés du signe.

Une catégorie garde la même couleur partout, même quand un filtre change son rang :

| Motorisation | Couleur | Marque | Couleur |
|---|---|---|---|
| Essence thermique | `#3E6FB0` | Renault | `#C98F1E` |
| Diesel thermique | `#9A4F2E` | Peugeot | `#2F66B0` |
| Hybride non rechargeable | `#D9A02E` | Citroën | `#C8442B` |
| Hybride rechargeable | `#8A63B8` | Dacia | `#12957E` |
| Électrique et hydrogène | `#0E8F78` | Volkswagen | `#62B5E0` |
| Gaz et autres | `#A9B1BB` | | |

Les deux palettes ont été passées dans un validateur qui simule les principales déficiences de la vision des couleurs. Les légendes et les étiquettes évitent de toute façon que la couleur porte seule l'information.

La carte utilise une seule teinte, du clair au foncé, en cinq classes de même effectif.

Le thème est dans [theme.json](../powerbi/theme/theme.json). Il fixe les polices, les tailles, les bordures, les grilles et les couleurs par défaut, et peut servir à un autre rapport.

## Choix des visuels

| Besoin | Visuel | Raison |
|---|---|---|
| Classer des modèles, des marques | Barres horizontales | Les noms longs se lisent sans pencher la tête |
| Suivre une valeur annuelle | Courbe | La continuité du temps est visible |
| Montrer la composition du marché | Colonnes empilées à 100 % | Les totaux annuels diffèrent, les parts restent comparables |
| Suivre les rangs de dix modèles | Matrice colorée | Dix courbes de rang se croiseraient sans cesse |
| Comparer des territoires | Carte et tableau | La carte montre la répartition, le tableau donne la valeur exacte |
| Comparer deux modèles | Deux listes, une courbe, un tableau | Les deux choix sont indépendants des autres filtres |

Les axes de volumes et de parts partent de zéro. Quand un axe est masqué, chaque barre porte sa valeur.

## Carte des départements

Le visuel de carte de formes utilise un fond ajouté au projet, sans service en ligne. Les cinq départements d'outre-mer sont placés en encarts à gauche de la métropole et agrandis ou réduits : le sous-titre précise qu'ils sont hors échelle. La Corse garde sa place réelle.

Le fond vient des contours Admin Express de l'IGN, diffusés par [france-geojson](https://github.com/gregoiredavid/france-geojson) sous Licence Ouverte, puis simplifiés. Le fichier est dans [departements_encarts.geojson](../powerbi/carte/departements_encarts.geojson).

## Filtres et interactions

- Chaque page a ses filtres. Un filtre ne se propage pas d'une page à l'autre : les sources et les périodes diffèrent.
- Les courbes historiques ignorent le filtre d'année, qui les réduirait à un point.
- Le comparateur ignore les filtres d'année, d'énergie et de marque.
- Aucune page ne propose à la fois un filtre de modèle et un filtre de territoire, puisque aucune source ne croise les deux.
- Le bouton Réinitialiser rétablit les filtres de départ de la page.

## Accessibilité

- Chaque graphique, tableau, filtre et bouton a un texte de remplacement.
- L'ordre de tabulation suit la lecture : navigation, titre, filtres, indicateurs, graphiques.
- Le plus petit texte est à 8 points, pour les années de la matrice des rangs et les tableaux denses. Les autres vont de 9 à 18 points.

## Limites connues

- Le rapport est conçu pour un écran d'ordinateur. Aucune disposition pour téléphone n'a été préparée.
- Le visuel de carte de formes est sorti de préversion en juin 2026. Avec une version plus ancienne de Power BI Desktop, il peut falloir l'activer dans les options.
- La liste des départements montre cinq lignes : les autres sont accessibles par défilement.
