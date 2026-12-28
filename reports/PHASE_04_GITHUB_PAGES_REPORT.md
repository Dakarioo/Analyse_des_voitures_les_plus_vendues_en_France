# Phase 04 : rapport du site GitHub Pages

Exécution de référence : 28 décembre 2026.

## 1. Résumé exécutif

Le site de l'étude est en ligne : [dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France](https://dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France/).

- Une page en cinq sections : étude, résultats, données et ETL, Power BI, méthode et limites.
- 8 graphiques interactifs, tous calculés à partir des tables Gold.
- 31 tests dans Chrome, réussis en local puis sur l'adresse publique.
- 178 tests Python réussis, dont 10 nouveaux sur les données du site.
- Aucun manquement relevé par axe sur les critères WCAG 2.2 AA qu'il sait contrôler.
- Lighthouse, performance : 95 sur mobile, 100 sur ordinateur.

L'ETL et le rapport Power BI n'ont pas été modifiés. La relecture a fait apparaître une erreur d'arrondi publiée en phase 03 : la part de Citroën en 2011 est de 14,5 %, et non de 14,6 %. Elle est corrigée dans la documentation.

## 2. Architecture frontend

| Élément | Choix | Raison |
|---|---|---|
| Interface | React 19, TypeScript | Composants typés, filtres et graphiques interactifs |
| Compilation | Vite 8 | Fichiers statiques, compatibles avec GitHub Pages |
| Graphiques | SVG écrits dans le projet, échelles et tracés de D3 | Peu de code chargé, chaque valeur accessible au clavier |
| Texte | Écrit dans le HTML à la compilation | Lisible sans JavaScript et par les moteurs de recherche |
| Polices | Barlow et Barlow Condensed, hébergées avec le site | Aucun appel à un service extérieur |

Le site n'a ni serveur, ni base de données, ni cookie. Son code est dans [site](../site).

| Dossier | Contenu |
|---|---|
| `site/src/sections` | Les cinq sections |
| `site/src/charts` | Les graphiques et leur palette |
| `site/src/components` | En-tête, pipeline, contrôles qualité, galerie, schéma du modèle |
| `site/src/data`, `site/public/data` | Données générées |
| `site/scripts` | Captures, image de partage, HTML final, contrôle du site public |
| `site/tests` | Tests dans le navigateur |

## 3. Sources de données utilisées

| Source | Usage sur le site |
|---|---|
| Exports Gold, `data/exports/powerbi` | Tous les volumes, parts et rangs |
| Rapport de qualité et journal d'exécution | Contrôles, lignes lues et retenues |
| Code du pipeline, `src` | Extraits affichés dans la section ETL |
| Définition du modèle Power BI, `powerbi/projet` | Tables, relations, mesures et leurs formules |
| Contours IGN simplifiés, déjà utilisés par le rapport Power BI | Carte des départements |

Les données viennent à l'origine de l'AEE pour les modèles et les marques, et du SDES pour le reste. Chaque graphique cite la sienne.

## 4. Méthode de génération des JSON

[build_site_data.py](../scripts/build_site_data.py) lit les exports avec DuckDB et écrit dix fichiers.

| Fichiers | Taille | Chargement |
|---|---|---|
| `resume`, `etl`, `powerbi` | 22 ko | Inclus dans la page |
| `marche`, `modeles`, `marques`, `energies`, `territoires`, `acheteurs`, `carte` | 134 ko | À l'approche du graphique concerné |

1. Les séries sont recalculées à partir des tables de faits.
2. Elles sont comparées aux tables d'indicateurs produites par le pipeline. Un écart arrête le script avant toute écriture.
3. Les valeurs gardent assez de décimales pour n'être arrondies qu'une fois, à l'affichage.
4. L'option `--verifier` compare sans écrire. Un test l'utilise pour détecter un fichier périmé.

Les composants du site mettent les nombres en forme, mais n'en contiennent aucun qui soit issu des données.

## 5. Organisation du site

| Section | Question du visiteur |
|---|---|
| Étude | De quoi s'agit-il, et quelle est la réponse courte ? |
| Résultats | Que montrent les immatriculations ? |
| Données et ETL | Comment les chiffres ont-ils été obtenus et vérifiés ? |
| Power BI | Que contient le rapport, et comment l'ouvrir ? |
| Méthode et limites | Que ne faut-il pas conclure ? |

Le menu reste visible et signale la section affichée. Sur téléphone, il s'ouvre par un bouton.

## 6. Sections développées

- **Étude.** Problématique, volume de 2025, modèle en tête de chaque année, auteur, accès aux résultats et à la méthode.
- **Résultats.** Six constats, chacun avec son graphique, sa source et sa réserve, puis une réponse à la question de départ.
- **Données et ETL.** Étapes du pipeline, usage de chaque source, normalisation des libellés, 28 contrôles, quatre extraits du code réel, outils.
- **Power BI.** Cinq captures, schéma du modèle, quatre mesures DAX, téléchargement du PBIX et du projet PBIP.
- **Méthode et limites.** Écart de périmètre entre les deux sources, quatre alertes de qualité, sources à citer.

## 7. Graphiques interactifs

| Graphique | Interaction |
|---|---|
| Marché annuel | Lecture année par année |
| Classement des modèles | Choix de l'année, parcours d'un modèle |
| Parts des marques | Choix des marques affichées |
| Motorisations | Mise en avant d'une énergie |
| Carte des départements | Énergie, année, département au clic ou dans la liste |
| 2026 comparée à 2025 | Lecture mois par mois |
| Électrique selon l'acheteur | Lecture année par année |
| Écart entre l'AEE et le SDES | Lecture année par année |

Les graphiques se lisent à la souris, au doigt et au clavier. Un tableau dépliable donne leurs valeurs.

## 8. Résultats analytiques présentés

| Constat | Valeurs | Source |
|---|---|---|
| Le marché reste loin de 2019 | 1 664 674 immatriculations en 2025, soit 26,3 % de moins | SDES |
| La Clio domine presque sans interruption | Première 13 années sur 15, 6,9 % en 2025 | AEE |
| Dacia double sa part, Citroën perd la moitié de la sienne | 4,1 à 8,6 %, et 14,5 à 7,2 %, de 2011 à 2025 | AEE |
| Une voiture neuve sur deux est hybride | 50,1 % du marché en 2025 : 43,5 % non rechargeables et 6,6 % rechargeables | SDES |
| L'électrique pèse trois fois plus en métropole qu'outre-mer | 20,4 % contre 6,8 % en 2025 | SDES |
| Le marché remonte en 2026 | 4,9 % de plus de janvier à novembre, à période égale | SDES |

La hausse de l'électrique en 2025 vient des personnes morales : sa part y passe de 12,0 à 19,1 %, alors qu'elle recule de 22,2 à 20,8 % chez les personnes physiques.

## 9. Intégration du Power BI

- Les cinq captures de la phase 03, prises dans Power BI Desktop, sont converties au format WebP et s'agrandissent dans une galerie.
- Le schéma du modèle et les mesures sont lus dans les fichiers du projet PBIP, et non redessinés à la main.
- Le PBIX se télécharge depuis le dépôt. Le fichier obtenu par le lien public est identique à l'original, empreinte SHA-256 à l'appui.

Le rapport n'est pas intégré à la page. Il aurait fallu le publier dans le service Power BI, ce qui demande un compte adapté.

## 10. Choix UX/UI

- **Repère visuel.** La plaque d'immatriculation, qui rappelle l'indicateur étudié. Elle porte le chiffre principal, les modèles en tête et les numéros de département.
- **Couleurs.** Bleu nuit pour les données, un rouge pour ce qu'il faut remarquer. Les motorisations gardent les teintes du rapport Power BI.
- **Titres.** Chaque titre de résultat énonce le constat.
- **Réserves.** Elles sont placées à côté des graphiques concernés, et pas seulement en fin de page.
- **Mouvement.** Transitions brèves, supprimées si le visiteur a demandé moins d'animations.

## 11. Contrôles de cohérence

| Contrôle | Portée |
|---|---|
| Séries du site et tables d'indicateurs Gold | À chaque génération |
| Séries du site et requêtes SQL indépendantes | Marché, dix premiers modèles sur 15 ans, marques, énergies, 101 départements sur 15 ans |
| Parts des énergies | Somme de 100 % chaque année |
| Arrondis affichés | Identiques à l'arrondi de la valeur exacte |
| Valeurs affichées et fichiers JSON | Tableaux, classements, carte de quatre énergies sur deux années |
| Phrases du site | Un test échoue si les données ne les confirment plus |
| Chiffres de [docs/08](../docs/08_PREMIERS_RESULTATS.md) | Tous recalculés : une erreur trouvée, celle de Citroën en 2011 |

## 12. Tests réalisés

| Famille | Nombre | Contenu |
|---|---|---|
| Contenu | 10 | Chiffres affichés, liens vers le dépôt, lecture sans JavaScript, référencement |
| Interactions et rendu | 21 | Menu, clavier, filtres, infobulles, carte, galerie, téléphone, six largeurs d'écran, accessibilité, mouvement réduit |
| Données du site | 10 | Tests Python décrits dans la rubrique 11 |
| Pipeline et Power BI | 168 | Tests des phases 02 et 03, relancés |

Chaque test de navigateur échoue si la console signale une erreur ou si une ressource manque. S'y ajoutent la vérification des types, l'analyse statique, le format et la compilation de production.

## 13. Résultats des tests navigateur

| Exécution | Résultat |
|---|---|
| Chrome, version compilée en local | 31 sur 31 |
| Chrome, GitHub Actions | 31 sur 31 |
| Chrome, adresse publique | 31 sur 31 |

Le rendu a été contrôlé à 320, 390, 768, 1 024, 1 440 et 1 920 pixels de large, sans débordement horizontal.

Principaux défauts trouvés pendant les tests et la relecture à l'écran, puis corrigés :

| Défaut | Correction |
|---|---|
| Le menu arrivait au mauvais endroit, car des graphiques se chargeaient pendant le défilement | Position réajustée jusqu'au premier geste du visiteur |
| Petits textes rouges trop peu contrastés sur fond gris | Rouge plus foncé pour ces textes |
| Une courbe de marque sortait du graphique | Échelle calculée sur les données |
| Paris et la petite couronne illisibles sur la carte | Agrandissement ajouté |
| Schéma du modèle trop serré sur petit écran | Affichage en liste |

## 14. Performances

Mesures faites sur le site public, une exécution de Lighthouse par profil :

| Mesure | Mobile | Ordinateur |
|---|---|---|
| Performance | 95 | 100 |
| Accessibilité, bonnes pratiques, référencement | 100 chacun | 100 chacun |
| Affichage du plus grand élément | 0,9 s | 0,6 s |
| Temps de blocage | 260 ms | 0 ms |
| Décalage de mise en page | 0 | 0,003 |

| Poids transféré | Requêtes | Taille |
|---|---|---|
| À l'ouverture | 8 | 220 ko |
| Page parcourue jusqu'en bas | 16 | 317 ko |

Toutes les requêtes vont au domaine du site.

## 15. Accessibilité

- Graphiques, onglets, carte et galerie utilisables au clavier, avec un repère de focus visible.
- Lien d'évitement, titres hiérarchisés, textes de remplacement sur les captures.
- Valeurs de chaque graphique disponibles en tableau.
- Couleur toujours accompagnée d'un libellé ou d'une valeur.
- Animations supprimées quand le système le demande.

L'analyse axe ne relève aucun manquement à 390 et 1 440 pixels, galerie ouverte comprise. Un outil automatique ne couvre qu'une partie des critères : le site n'a pas été essayé avec un lecteur d'écran et n'est pas présenté comme conforme au RGAA.

## 16. Captures réelles

Prises dans Chrome sur le site public par `npm run vues`, sans retouche.

| Fichier | Contenu |
|---|---|
| [01_introduction.png](captures_site/01_introduction.png) | Ouverture de la page |
| [02_classement.png](captures_site/02_classement.png) | Classement des modèles |
| [03_carte.png](captures_site/03_carte.png) | Carte de l'électrique |
| [04_pipeline.png](captures_site/04_pipeline.png) | Étapes du pipeline |
| [05_power_bi.png](captures_site/05_power_bi.png) | Section Power BI |
| [06_modele.png](captures_site/06_modele.png) | Schéma du modèle |
| [07_tablette.png](captures_site/07_tablette.png) | Affichage sur tablette |
| [08_telephone_introduction.png](captures_site/08_telephone_introduction.png) | Ouverture sur téléphone |
| [09_telephone_classement.png](captures_site/09_telephone_classement.png) | Classement sur téléphone |

![Ouverture du site](captures_site/01_introduction.png)

Les vues de tablette et de téléphone sont obtenues en réduisant la fenêtre de Chrome, et non sur des appareils physiques.

## 17. Configuration GitHub Pages

Le site est publié par GitHub Actions, avec le workflow [pages.yml](../.github/workflows/pages.yml).

| Étape | Contenu |
|---|---|
| Construire et tester | Installation, analyse statique, compilation, 31 tests |
| Publier | Envoi vers GitHub Pages, depuis `main` seulement |
| Contrôler le site public | Version attendue en ligne, ressources et PBIX accessibles |

Un test en échec empêche la publication. Les actions utilisées sont celles de GitHub, fixées à une version précise, et chaque étape ne reçoit que les droits dont elle a besoin.

La description du dépôt, le lien vers le site et huit thèmes ont été renseignés sur GitHub.

## 18. URL de publication

**https://dakarioo.github.io/Analyse_des_voitures_les_plus_vendues_en_France/**

Vérifications faites sur cette adresse : page et ressources accessibles, rafraîchissement, page d'erreur pour une adresse inconnue, liens externes, téléchargement du PBIX, 31 tests.

## 19. Limites restantes

- Les données par modèle de 2025 sont provisoires, et 2026 s'arrête en novembre.
- Le site hérite des limites des sources : une immatriculation n'est pas toujours une vente, et aucun croisement entre modèle et département n'existe.
- Les tests ont été menés dans Chrome. Firefox, Safari et les appareils physiques n'ont pas été essayés.
- Aucun essai avec un lecteur d'écran.
- Environ 54 ko de JavaScript chargés à l'ouverture ne servent pas tout de suite. Le temps de blocage sur mobile, 260 ms, dépasse les 200 ms conseillées.
- Le site est en français uniquement.
- Le PBIX demande Power BI Desktop, donc Windows.

## 20. Recommandations

1. Remplacer 2025 par la version définitive de l'AEE à sa parution, en suivant le [guide de mise à jour](../docs/05_GUIDE_EXECUTION.md#mettre-à-jour-le-site).
2. Relire les textes à chaque nouvelle année : les tests signalent les phrases devenues fausses, mais ne les réécrivent pas.
3. Essayer le site dans Firefox et Safari, sur un téléphone réel et avec un lecteur d'écran.
4. Charger à la demande le code de la carte, de la galerie et du schéma pour réduire le temps de blocage sur mobile.

## Bilan de la phase

| État | Éléments |
|---|---|
| Terminé | Données du site, cinq sections, huit graphiques, tests, publication automatique, contrôle du site public, captures, README, guide |
| Non testé | Firefox, Safari, appareils physiques, lecteur d'écran |
| Reste à faire | Données définitives de 2025, allègement du JavaScript initial |
