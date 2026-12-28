# Rapport Power BI

Rapport interactif sur le marché français des voitures particulières neuves : marché, modèles et marques, motorisations, territoires.

![Vue d'ensemble du rapport](exports/captures/01_vue_ensemble.png)

## Ouvrir le rapport

| Besoin | Fichier |
|---|---|
| Consulter | [Analyse_voitures_France.pbix](Analyse_voitures_France.pbix), données incluses |
| Modifier | [projet/Analyse_voitures_France.pbip](projet/Analyse_voitures_France.pbip), après réglage du paramètre `DossierExports` |

Il faut Power BI Desktop sous Windows. Les étapes sont dans le [guide](../docs/09_GUIDE_POWERBI.md).

## Contenu du dossier

| Élément | Contenu |
|---|---|
| `Analyse_voitures_France.pbix` | Rapport enregistré par Power BI Desktop |
| `projet/` | Projet PBIP : modèle au format TMDL, rapport au format PBIR |
| `theme/theme.json` | Thème réutilisable |
| `carte/` | Fond des 101 départements |
| `dax/mesures.dax` | Les 91 mesures, exécutables dans la vue de requête DAX |
| `validation/` | Script de contrôle, résultats chiffrés et contrôles visuels |
| `exports/captures/` | Captures faites dans Power BI Desktop |

Le cache de données et les réglages propres au poste, dans les dossiers `.pbi`, ne sont pas versionnés.

## Contrôler les mesures

Rapport ouvert dans Power BI Desktop, depuis la racine du dépôt :

```powershell
python powerbi/validation/controler_mesures.py
```

Le script interroge le modèle en DAX, recalcule chaque valeur en SQL sur les fichiers Parquet et compare les deux. Dernier résultat : 110 comparaisons, 52 995 valeurs, aucun écart. Le détail est dans [controles_mesures.csv](validation/controles_mesures.csv), et l'essai des filtres dans [controles_visuels.md](validation/controles_visuels.md).

## Documentation

- [Modèle de données](../docs/04_MODELE_POWERBI.md)
- [Mesures DAX](../docs/07_MESURES_DAX.md)
- [Premiers résultats](../docs/08_PREMIERS_RESULTATS.md)
- [Guide](../docs/09_GUIDE_POWERBI.md)
- [Conception visuelle](../docs/10_DESIGN_POWERBI.md)

## Fond de carte

Contours Admin Express de l'IGN, diffusés par [france-geojson](https://github.com/gregoiredavid/france-geojson) sous Licence Ouverte, simplifiés pour ce rapport. L'outre-mer est placé en encarts, hors échelle.
