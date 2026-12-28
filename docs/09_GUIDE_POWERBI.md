# Guide du rapport Power BI

Le rapport existe sous deux formes, au contenu identique :

| Fichier | Usage |
|---|---|
| `powerbi/Analyse_voitures_France.pbix` | Consulter le rapport. Les données sont incluses |
| `powerbi/projet/Analyse_voitures_France.pbip` | Modifier et suivre les changements dans Git. Les données sont à charger |

## Prérequis

- Windows et Power BI Desktop, gratuit. Le rapport a été créé et vérifié avec la version 2.161.851.0.
- Aucun compte Microsoft, aucune passerelle et aucun visuel externe.

## Consulter le rapport

1. Télécharger `Analyse_voitures_France.pbix` et l'ouvrir.
2. Dans Power BI Desktop, les boutons s'activent avec Ctrl + clic. Un clic simple les sélectionne.

Le fichier contient les données du 28 décembre 2026. Rien n'est à actualiser pour le lire.

## Ouvrir le projet

1. Cloner le dépôt. Les exports Gold sont inclus dans `data/exports/powerbi`.
2. Ouvrir `powerbi/projet/Analyse_voitures_France.pbip`.
3. Dans l'onglet Accueil, choisir **Transformer les données**, puis **Modifier les paramètres**.
4. Remplacer `DossierExports` par le chemin complet du dossier des exports, avec la barre oblique inverse finale. Par exemple : `D:\projets\Analyse_des_voitures_les_plus_vendues_en_France\data\exports\powerbi\`.
5. Appliquer les modifications. Le chargement prend quelques secondes.

Power BI n'accepte pas de chemin relatif pour un fichier local. Le chemin enregistré dans le dépôt est celui du poste de l'auteur : c'est le seul réglage à changer.

## Actualiser les données

1. Relancer le pipeline : `python -m src.cli run-all`.
2. Dans Power BI Desktop, cliquer sur **Actualiser**.
3. Relancer le contrôle des mesures, rapport ouvert : `python powerbi/validation/controler_mesures.py`.
4. Enregistrer le projet, puis une copie au format `.pbix` par **Fichier**, **Enregistrer sous**.

Certains textes sont fixes et doivent être relus à chaque nouvelle année :

- la mention « novembre 2026 est le dernier mois publié », page 1 ;
- les années de rupture de périmètre, page 3 ;
- les réserves et la date d'arrêt des données, page de méthode ;
- la couleur de l'année en cours dans la comparaison mensuelle, attachée à 2025 et 2026.

Les périodes « 2011-2019 » et « 2020-2025 », définies dans la requête `dim_annee`, sont aussi à revoir.

## Structure du projet

```text
powerbi/
  Analyse_voitures_France.pbix      Rapport avec données
  projet/
    Analyse_voitures_France.pbip    Point d'entrée du projet
    *.SemanticModel/definition/     Tables, relations et mesures, au format TMDL
    *.Report/definition/            Pages, visuels et signets, au format PBIR
  theme/theme.json                  Couleurs, polices, tailles
  carte/                            Fond des départements
  dax/mesures.dax                   Copie lisible des mesures
  validation/                       Contrôles et résultats
  exports/captures/                 Captures du rapport ouvert dans Desktop
```

## Reconstruire le rapport à la main

Le projet PBIP suffit à tout retrouver. Pour refaire le rapport depuis un fichier vide :

1. Importer les 15 fichiers Parquet de `data/exports/powerbi`.
2. Créer les relations décrites dans [04_MODELE_POWERBI.md](04_MODELE_POWERBI.md), à sens unique.
3. Désactiver la date/heure automatique et marquer `dim_date` comme table de dates.
4. Ajouter dans Power Query les colonnes de regroupement présentées dans le même document.
5. Créer la table `Mesures`, puis exécuter [mesures.dax](../powerbi/dax/mesures.dax) dans la vue de requête DAX et mettre à jour le modèle.
6. Importer [theme.json](../powerbi/theme/theme.json).
7. Placer les visuels d'après [10_DESIGN_POWERBI.md](10_DESIGN_POWERBI.md) et [controles_visuels.md](../powerbi/validation/controles_visuels.md).

## Problèmes fréquents

| Symptôme | Cause probable | Solution |
|---|---|---|
| « Impossible de trouver une partie du chemin » | `DossierExports` désigne un autre poste | Modifier le paramètre |
| Visuels vides à l'ouverture du projet | Le cache des données n'est pas dans Git | Actualiser |
| Carte grise | Aucune donnée pour les filtres choisis, ou noms de départements modifiés | Réinitialiser les filtres |
| Un bouton ne réagit pas | Power BI Desktop est en mode édition | Ctrl + clic |
| Le contrôle signale plusieurs rapports ouverts | Plusieurs fenêtres Power BI Desktop | Fermer les autres, ou passer le port au script |

Le contrôle des mesures ne fonctionne que sous Windows, avec le rapport ouvert. Les tests du dépôt vérifient le reste sans Power BI.
