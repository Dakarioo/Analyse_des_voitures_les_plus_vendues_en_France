# AUTO-DATA · Identité du site

**Analyse des voitures les plus vendues en France**

Antonin CAVORY--DUPUIS

[Voir le site](https://dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France/) · [Voir le bilan et les captures](../reports/PHASE_04B_IDENTITE_SITE_REPORT.md)

## 1. Intention

Une plaque identifie un véhicule. Ici, elle identifie aussi une mesure en lui associant un territoire et une année. Le lecteur voit d’abord le nombre de voitures neuves immatriculées en France, puis peut vérifier la série, sa provenance et les réserves qui en limitent l’interprétation.

Le cartouche **AUTO-DATA** signe le dossier. La couverture montre une Clio, en tête 13 années sur les 15 observées. Les feux rouges attirent l’œil sur la carrosserie argentée. On retrouve cette couleur sur la baisse du marché depuis 2019.

![Couverture du dossier dans Chrome](../reports/captures_site/identite/01_introduction.png)

## 2. Références

- La plaque française fournit le format horizontal, le champ blanc, les bandes bleues et les chiffres resserrés.
- La presse automobile inspire le cadrage en mouvement, la question en grand corps, la signature et le classement annuel.
- Le [rapport Power BI](10_DESIGN_POWERBI.md) fournit le vocabulaire statistique, les couleurs des énergies et l’ordre de lecture des graphiques. Ses captures gardent leurs propres légendes et proportions.

## 3. La plaque

La plaque complète porte le **total SDES**. Le F situe la France, le centre donne le volume et les deux derniers chiffres à droite reprennent le millésime. L’année complète figure aussi en clair avec la source. Les bandes sont masquées aux technologies d’assistance pour éviter de lire « 25 » comme une donnée supplémentaire.

Le logotype reprend le format avec un bord tricolore. Les quatre chapitres n’en gardent que le numéro bleu. Le classement annuel se lit comme une suite de colonnes datées. Chaque colonne nomme le modèle et donne son pourcentage, y compris si l’on ne distingue pas les couleurs.

## 4. Palette

Les [variables CSS](../site/src/styles/tokens.css) règlent l’interface. Les [constantes des graphiques](../site/src/charts/palette.ts) règlent les séries et les gammes de la carte.

| Rôle | Teinte | Emploi |
|---|---|---|
| Papier et fond | `#FFFFFF` · `#F3F5F8` | Figures, relevé de chiffres et page |
| Texte et notes | `#232E3C` · `#505E70` | Lecture courante et contexte |
| Bleu nuit | `#10233F` · `#091931` | Titres, Power BI et pied de page |
| Bleu plaque | `#1247AE` · `#083587` | Navigation, action et survol |
| Bleu clair et filet | `#E9F0FC` · `#D5DCE6` | Sources, sélection et séparateurs |
| Rouge signal | `#D33039` · `#B52230` | Repères, écarts négatifs et réserves |
| États | `#1F7A5C` · `#FFF2EF` | Hausse, validation et fond d’alerte |
| Texte sur fond nuit | `#EDF2FB` · `#C1CCDF` | Corps et informations secondaires |

**Motorisations** — essence `#3E6FB0`, diesel `#9A4F2E`, hybride non rechargeable `#D9A02E`, hybride rechargeable `#8A63B8`, électrique et hydrogène `#0E8F78`, gaz et autres `#A9B1BB`. La carte décline chaque énergie disponible en cinq intensités. Les filtres portent leur libellé en toutes lettres.

## 5. Typographie

| Usage | Famille | Règle |
|---|---|---|
| Couverture et titres | Barlow 700 | Casse de phrase, approche resserrée, trois lignes pour la question sur écran large |
| Texte, filtres et notes | Barlow 400 à 600 | Corps courant de 17 px, interligne de 1,6, légendes plus courtes |
| Plaque, rangs et chiffres | Barlow Condensed 600 et 700 | Chiffres tabulaires, espaces insécables, signe moins typographique |
| Python, DAX et tables techniques | Police à chasse fixe du système | Défilement à l’intérieur du bloc |

Les fontes sont servies par le site. Les capitales espacées sont réservées aux repères courts. Garder les deux tirets d’Antonin CAVORY--DUPUIS et désactiver les ligatures sur la signature.

## 6. Composants et mise en page

- **Couverture** — le titre, le résumé et les liens restent en HTML. L’illustration se place sous le texte sur téléphone. Le relevé comprend quatre colonnes, puis deux, puis une sur les écrans les plus étroits.
- **Constat** — numéro et sujet, titre, chiffre, comparaison, période, source et réserve. Le graphique placé en regard passe sous le texte sur les petits écrans. Les valeurs sont accessibles dans un tableau.
- **ETL** — numéro, pictogramme, étape, volume et unité. La sélection nuit ouvre le détail sous les étapes. La validation précède la construction de Gold.
- **Power BI** — le cadre sombre indique la page active et offre un agrandissement. Le bouton se trouve au-dessus de la capture. Les téléchargements précisent le format, le contenu et le logiciel requis.
- **Méthode** — le bleu introduit une définition ou une source. Le rouge signale une limite ou une réserve. Le sens est toujours écrit.
- **Grille** — largeur maximale de 1 440 px, marges de 18 à 88 px, rayon courant de 6 px. Un filet sépare deux constats. Les icônes au trait servent à repérer une étape ou une action.

## 7. Règles d’utilisation

Conserver le focus visible et le lien d’évitement. La touche Échap referme le menu ou la galerie et rend le focus à la commande. Les flèches parcourent les graphiques, les étapes et les captures agrandies. Respecter la préférence de réduction des mouvements.

Après actualisation des données, relire les titres et les périmètres, puis exécuter `npm run build`, `npm run partage` et `npm test` dans `site`. La [carte de partage](../site/public/partage.png) reprend le HTML de la couverture en 1 200 × 630 px. La [favicon](../site/public/favicon.svg) réduit la plaque à la lettre F et aux bandes.

## 8. Erreurs à éviter

- Répéter une plaque complète sur chaque valeur ou coder une information uniquement par couleur.
- Présenter les lignes traitées comme des voitures vendues, ou additionner les périmètres AEE et SDES.
- Masquer le caractère provisoire des modèles 2025 ou comparer onze mois de 2026 à une année complète.
- Inscrire une donnée analytique dans la photographie, superposer une commande aux valeurs du rapport ou couper les mentions de source.

<details>
<summary>Provenance du visuel de couverture et consigne de génération</summary>

[Illustration de la Clio](../site/public/clio.webp), créée avec l’outil intégré de génération d’images, puis encodée en WebP, 1 536 × 1 024 px. La plaque du véhicule est fictive. L’image illustre le modèle toutes générations confondues. Les captures du site et de Power BI proviennent des interfaces réelles.

```text
Use case: photorealistic-natural. A wide 3:2 premium automotive editorial tracking photograph. A single metallic silvery light grey 2025 Renault Clio V facelift Esprit Alpine five door compact hatchback, in motion driving to the RIGHT, seen from its REAR three-quarter view from the left behind the car, low camera at taillight height. Prominent handsome rear end on left and visible passenger side extending toward right, authentic Renault flat diamond emblem above crisp widely spaced black letters "C L I O", sharp lit vivid red LED rear light signature, tinted rear window, gloss black roof spoiler, black lower trim, wheels naturally spinning. On the rear a perfectly legible white French style license plate with two dark blue narrow side bands, black condensed lettering "FR-025-FR".
Composition: capture entire car with both wheels visible. Car fills about 76% of width, biased to the RIGHT (leftmost edge of car at 19%, rightmost at 95%), plenty of bright white sky and roadway above and below. Eye catching crisp car in an airy almost monochrome scene. It is travelling fast on a pale cool concrete elevated expressway in France. Soft horizontally motion blurred modern concrete barriers and distant minimal white geometric urban architecture in very light grey and blue tones, bright almost white overcast sky, road paint white lane marker blurred in perspective in foreground, natural cast shadow on road. Background subdued, minimalist; especially very bright pale on the left. Immaculate commercial car photography with extremely realistic material details and highlights, strong contrast on car, an editorial magazine cover photo. No graphics, no other vehicles or visible people, no typography or watermark outside of car.
```

</details>
