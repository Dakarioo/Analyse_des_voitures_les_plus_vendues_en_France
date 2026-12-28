"""Cohérence des fichiers Power BI, sans ouvrir Power BI Desktop."""

import csv
import importlib.util
import json
import re
import sys
from pathlib import Path

import duckdb
import pytest

RACINE = Path(__file__).resolve().parents[2]
POWERBI = RACINE / "powerbi"
MODELE = POWERBI / "projet" / "Analyse_voitures_France.SemanticModel" / "definition"
RAPPORT = POWERBI / "projet" / "Analyse_voitures_France.Report" / "definition"
PAGES = ["marche", "modeles", "historique", "territoires", "methode"]


def lire_json(chemin: Path):
    return json.loads(chemin.read_text(encoding="utf-8-sig"))


def nom_tmdl(texte: str) -> str:
    texte = texte.strip()
    return texte[1:-1].replace("''", "'") if texte.startswith("'") else texte


def objets(texte: str, mot: str) -> set[str]:
    """Noms des mesures ou des colonnes déclarées dans un fichier TMDL."""
    motif = rf"^\t{mot} ('(?:[^']|'')+'|[^\s=]+)"
    return {nom_tmdl(nom) for nom in re.findall(motif, texte, flags=re.MULTILINE)}


@pytest.fixture(scope="module")
def tables() -> dict[str, str]:
    fichiers = sorted((MODELE / "tables").glob("*.tmdl"))
    return {f.stem: f.read_text(encoding="utf-8-sig") for f in fichiers}


@pytest.fixture(scope="module")
def visuels() -> dict[str, dict]:
    fichiers = sorted(RAPPORT.glob("pages/*/visuals/*/visual.json"))
    return {f.parent.name: lire_json(f) for f in fichiers}


def references(noeud, genre: str) -> set[tuple[str, str]]:
    """Couples (table, champ) cités dans un visuel, tables renommées par alias exclues."""
    trouves = set()
    if isinstance(noeud, dict):
        champ = noeud.get(genre)
        if isinstance(champ, dict) and "Property" in champ:
            entite = champ["Expression"].get("SourceRef", {}).get("Entity")
            if entite:
                trouves.add((entite, champ["Property"]))
        for valeur in noeud.values():
            trouves |= references(valeur, genre)
    elif isinstance(noeud, list):
        for valeur in noeud:
            trouves |= references(valeur, genre)
    return trouves


def test_modele_contient_toutes_les_colonnes_gold(tables):
    schema = lire_json(RACINE / "data" / "exports" / "powerbi" / "schema.json")
    for table in schema["tables"]:
        attendues = {c["nom"] for c in table["colonnes"]}
        assert attendues <= objets(tables[table["table"]], "column"), table["table"]


def test_relations_a_sens_unique():
    texte = (MODELE / "relationships.tmdl").read_text(encoding="utf-8-sig")
    assert len(re.findall(r"^relationship ", texte, flags=re.MULTILINE)) == 12
    assert "bothDirections" not in texte
    assert not re.search(r"dim_marque\.\w+\s+toColumn: dim_modele", texte)


def test_mesures_decrites_et_classees(tables):
    blocs = re.split(r"^(?=\t(?:///|measure ))", tables["Mesures"], flags=re.MULTILINE)
    mesures = [b for b in blocs if b.startswith("\tmeasure ")]
    assert len(mesures) == len(objets(tables["Mesures"], "measure"))
    assert all("displayFolder:" in b for b in mesures)
    descriptions = [b for b in blocs if b.startswith("\t///")]
    assert len(descriptions) >= len(mesures)


def test_fichier_dax_et_documentation_a_jour(tables):
    noms = objets(tables["Mesures"], "measure")
    dax = (POWERBI / "dax" / "mesures.dax").read_text(encoding="utf-8")
    assert set(re.findall(r"^MEASURE Mesures\[([^\]]+)\]", dax, flags=re.MULTILINE)) == noms
    doc = (RACINE / "docs" / "07_MESURES_DAX.md").read_text(encoding="utf-8")
    assert set(re.findall(r"^\| `([^`]+)` \|", doc, flags=re.MULTILINE)) == noms


def test_pages_du_rapport():
    assert lire_json(RAPPORT / "pages" / "pages.json")["pageOrder"] == PAGES
    for page in PAGES:
        contenu = lire_json(RAPPORT / "pages" / page / "page.json")
        assert (contenu["width"], contenu["height"]) == (1280, 720)
        masquee = contenu.get("visibility") == "HiddenInViewMode"
        assert masquee == (page == "methode")


def test_champs_des_visuels_presents_dans_le_modele(tables, visuels):
    assert visuels
    for nom, visuel in visuels.items():
        for table, mesure in references(visuel, "Measure"):
            assert mesure in objets(tables[table], "measure"), (nom, mesure)
        for table, colonne in references(visuel, "Column"):
            assert colonne in objets(tables[table], "column"), (nom, table, colonne)


def test_visuels_dans_la_page_et_decrits(visuels):
    for nom, visuel in visuels.items():
        p = visuel["position"]
        assert p["x"] >= 0 and p["y"] >= 0, nom
        assert p["x"] + p["width"] <= 1280.5 and p["y"] + p["height"] <= 720.5, nom
        if visuel["visual"]["visualType"] != "textbox":
            assert "altText" in json.dumps(visuel), nom


def test_aucun_croisement_modele_territoire(visuels):
    """Aucune page ne met en présence un champ de modèle et un champ de territoire."""
    for page in PAGES[:4]:
        de_la_page = [v for nom, v in visuels.items() if nom.startswith(page)]
        cites = {table for v in de_la_page for table, _ in references(v, "Column")}
        assert not {"dim_modele", "dim_geographie"} <= cites, page


def test_carte_complete():
    carte = lire_json(POWERBI / "carte" / "departements_encarts.geojson")
    chemin = RACINE / "data" / "exports" / "powerbi" / "dim_geographie.csv"
    with chemin.open(encoding="utf-8") as fichier:
        attendus = {r["departement"] for r in csv.DictReader(fichier)}
    noms = {f["properties"]["departement"] for f in carte["features"]}
    assert len(noms) == 101
    assert noms < attendus


def test_controles_statistiques_conformes():
    with (POWERBI / "validation" / "controles_mesures.csv").open(encoding="utf-8") as fichier:
        lignes = list(csv.DictReader(fichier))
    assert len(lignes) >= 100
    assert {r["statut"] for r in lignes} == {"Conforme"}


@pytest.fixture(scope="module")
def controle():
    chemin = POWERBI / "validation" / "controler_mesures.py"
    spec = importlib.util.spec_from_file_location("controler_mesures", chemin)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("obtenu", "statut"),
    [
        ({(2024,): (10,), (2025,): (12,)}, "Conforme"),
        ({(2024,): (10,), (2025,): (13,)}, "Écart"),
        ({(2024,): (10,)}, "Écart"),
        ({(2024,): (10,), (2025,): (12,), (2026,): (1,)}, "Écart"),
        ({}, "Écart"),
    ],
)
def test_le_controle_detecte_les_ecarts(controle, obtenu, statut):
    question = controle.Controle("X", "", "", "", "", "", ("m",), "", "", repere=(2025,))
    attendu = {(2024,): (10,), (2025,): (12,)}
    assert controle.comparer(question, attendu, obtenu)[0]["statut"] == statut


def test_requetes_sql_du_controle(controle):
    """Les requêtes de référence s'exécutent sur les exports publiés."""
    connexion = duckdb.connect()
    for requete in controle.VUES.replace("{d}", controle.EXPORTS.as_posix()).split(";\n"):
        if requete.strip():
            connexion.execute(requete)
    for question in controle.controles():
        lignes = connexion.execute(question.sql).fetchall()
        assert lignes, question.code
        assert len(lignes[0]) == question.cles + len(question.mesures), question.code
