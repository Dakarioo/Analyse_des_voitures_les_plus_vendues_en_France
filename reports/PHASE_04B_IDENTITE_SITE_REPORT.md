# Phase 04B · Identité du site

**Analyse des voitures les plus vendues en France**

Antonin CAVORY--DUPUIS · 28 décembre 2026

[Site public](https://dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France/) · [Charte visuelle](../docs/11_IDENTITE_SITE.md) · [Ancienne couverture](captures_site/01_introduction.png)

## Ce qui change

La Renault Clio illustre la couverture car elle arrive en tête 13 années sur 15. Le titre reste lisible indépendamment de l’image. La plaque principale associe **1 664 674 immatriculations** au millésime 2025 et au SDES. Les indicateurs voisins distinguent la baisse de 26,3 % depuis 2019, le classement des modèles et les 194 millions de lignes lues par l’ETL.

La signature AUTO-DATA reprend la plaque française. Barlow sert aux titres et au texte, Barlow Condensed aux chiffres. Sur fond clair, le bleu nuit structure la lecture, le bleu plaque indique les actions et le rouge souligne les baisses et les réserves. Les motorisations conservent les teintes de Power BI.

- Le sommaire, les six constats, les filtres et les légendes distinguent le résultat, sa période, sa source et ses limites.
- Le pipeline interactif conserve les six étapes réelles, avec la validation avant Gold. Les alertes ont leur propre encadré.
- Le cadre Power BI affiche la page active et la commande d’agrandissement au-dessus de l’image. Les fichiers à télécharger, la méthode et le pied de page reprennent la même hiérarchie.
- La favicon et la [carte de partage](../site/public/partage.png) reprennent la couverture. Les données, les calculs, le pipeline et le fichier Power BI restent inchangés.

## Captures Chrome

Les quinze images ont été prises sur le site publié avec `npm run vues`, sans retouche. Les formats tablette et téléphone sont simulés dans Chrome, sans essai sur appareil physique. L’illustration de la voiture est générée et sa provenance est documentée dans la charte.

| Format | Captures |
|---|---|
| Ordinateur, 1 440 × 900 | [Accueil](captures_site/identite/01_introduction.png) · [Marché](captures_site/identite/11_marche.png) · [Classement](captures_site/identite/02_classement.png) · [Carte](captures_site/identite/03_carte.png) |
| Données et rapport | [ETL](captures_site/identite/04_pipeline.png) · [Power BI](captures_site/identite/05_power_bi.png) · [Galerie](captures_site/identite/10_galerie.png) · [Modèle](captures_site/identite/06_modele.png) |
| Fin de lecture | [Méthode](captures_site/identite/12_methode.png) · [Pied de page](captures_site/identite/13_pied_de_page.png) |
| Tablette, 768 × 1 024 | [Accueil](captures_site/identite/14_tablette_introduction.png) · [Marques](captures_site/identite/07_tablette.png) |
| Téléphone, 390 × 844 | [Accueil](captures_site/identite/08_telephone_introduction.png) · [Classement](captures_site/identite/09_telephone_classement.png) · [Galerie](captures_site/identite/15_telephone_galerie.png) |

## Vérifications

La compilation TypeScript et Vite, Oxlint et Prettier passent. Les **32 tests Playwright** passent en local et sur le site public. Ils couvrent les chiffres, les graphiques, les liens, le clavier, le tactile, les vues sans JavaScript et la réduction des animations. Aucun débordement constaté à 320, 390, 768, 1 024, 1 440 et 1 920 px. Axe ne relève aucune violation sur les vues contrôlées à 390 et 1 440 px ni dans la galerie agrandie.

La relecture a conduit à dégager le titre de la voiture, à déplacer « Agrandir » hors de la capture Power BI et à faire lire directement le libellé visible du bouton. La fermeture du menu par Échap rend le focus à son bouton.

## Publication

Le [commit 3060bc0](https://github.com/Dakarioo/Analyse_des_voitures_les_plus_vendues_en_France/commit/3060bc0055b55219c9e12717bdf145d104959106) a été poussé sur `main` sans forçage, avec Antonin CAVORY--DUPUIS pour seul auteur. Le [déploiement GitHub Pages](https://github.com/Dakarioo/Analyse_des_voitures_les_plus_vendues_en_France/actions/runs/52348557266) et les [contrôles sous Ubuntu et Windows](https://github.com/Dakarioo/Analyse_des_voitures_les_plus_vendues_en_France/actions/runs/52348557300) ont réussi.

La page publique charge `index-S9iGE2jG.js`. Les 18 ressources contrôlées par `scripts/verifier.mjs`, dont l’image de couverture, les séries, la carte de partage et le fichier PBIX, ont répondu avec le statut HTTP 200.
