"""Données du site : à jour, égales aux tables Gold, et fidèles aux phrases qu'elles portent."""

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import duckdb
import pytest

from scripts import build_site_data as site

RACINE = Path(__file__).resolve().parents[2]
SERIES = RACINE / "site" / "public" / "data"


def lire(nom: str):
    return json.loads((SERIES / f"{nom}.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def gold():
    """Lecture directe des exports, sans passer par les fonctions du générateur."""
    base = duckdb.connect()
    dossier = (RACINE / "data" / "exports" / "powerbi").as_posix()

    def requete(sql: str) -> list[tuple]:
        return base.execute(sql.replace("@", f"{dossier}/")).fetchall()

    return requete


@pytest.fixture(scope="module")
def resume() -> dict:
    return json.loads((RACINE / "site/src/data/resume.json").read_text(encoding="utf-8"))


def test_les_fichiers_publies_sont_ceux_que_le_generateur_produit():
    for chemin, texte in site.build().items():
        assert (RACINE / chemin).read_text(encoding="utf-8") == texte, chemin


def test_un_ecart_avec_gold_arrete_le_generateur():
    with pytest.raises(site.Incoherence):
        site.expect("Total", 100, 101)


def test_volumes_annuels(gold):
    attendu = gold(
        """SELECT annee, sum(volume) FROM '@fait_immatriculations_geographiques.parquet'
        WHERE annee BETWEEN 2011 AND 2025 GROUP BY 1 ORDER BY 1"""
    )
    marche = lire("marche")
    assert list(zip(marche["annees"], marche["volumes"], strict=True)) == attendu


def test_classement_annuel(gold):
    """Rang et part recalculés par fonctions de fenêtre, pour les dix premiers de chaque année."""
    attendu = gold(
        """WITH v AS (
            SELECT annee, modele_complet AS nom, gamme_identifiee AS ok, sum(volume) AS volume
            FROM '@fait_immatriculations_modeles.parquet' JOIN '@dim_modele.parquet'
            USING (id_modele) WHERE annee BETWEEN 2011 AND 2025 GROUP BY ALL),
        t AS (SELECT *, 100 * volume / sum(volume) OVER (PARTITION BY annee) AS part FROM v),
        r AS (SELECT *, rank() OVER (PARTITION BY annee ORDER BY volume DESC) AS rang
            FROM t WHERE ok)
        SELECT annee, rang, nom, volume, part FROM r WHERE rang <= 10 ORDER BY 1, 2"""
    )
    donnees = lire("modeles")
    obtenu = sorted(
        (annee, m["rangs"][i], m["nom"], m["volumes"][i], m["parts_pct"][i])
        for m in donnees["modeles"]
        for i, annee in enumerate(donnees["annees"])
        if m["rangs"][i] and m["rangs"][i] <= 10
    )
    assert [ligne[:4] for ligne in obtenu] == [ligne[:4] for ligne in attendu]
    assert [ligne[4] for ligne in obtenu] == pytest.approx([x[4] for x in attendu], abs=1e-4)


def test_parts_des_marques(gold):
    parts = {
        (annee, marque): part
        for annee, marque, part in gold(
            """WITH v AS (SELECT annee, marque, sum(volume) AS volume
                FROM '@fait_immatriculations_modeles.parquet' JOIN '@dim_marque.parquet'
                USING (id_marque) GROUP BY ALL)
            SELECT annee, marque, 100 * volume / sum(volume) OVER (PARTITION BY annee) FROM v"""
        )
    }
    donnees = lire("marques")
    for marque in donnees["marques"]:
        for annee, valeur in zip(donnees["annees"], marque["parts_pct"], strict=True):
            assert valeur == pytest.approx(parts.get((annee, marque["nom"])), abs=1e-4)


def test_energies_et_territoires(gold):
    electrique = dict(
        gold(
            """SELECT annee, 100 * sum(volume) FILTER (motorisation = 'Électrique et hydrogène')
            / sum(volume) FROM '@fait_immatriculations_geographiques.parquet'
            JOIN '@dim_motorisation.parquet' USING (id_motorisation) GROUP BY 1"""
        )
    )
    donnees = lire("energies")
    groupe = next(g for g in donnees["groupes"] if g["cle"] == "electrique")
    for annee, valeur in zip(donnees["annees"], groupe["parts_pct"], strict=True):
        assert valeur == pytest.approx(electrique[annee], abs=1e-4)
    for i in range(len(donnees["annees"])):
        assert sum(g["parts_pct"][i] for g in donnees["groupes"]) == pytest.approx(100, abs=1e-3)

    departements = {d["code"]: d for d in lire("territoires")["departements"]}
    lignes = gold(
        """SELECT code_departement, annee, sum(volume),
        100 * coalesce(sum(volume) FILTER (motorisation = 'Électrique et hydrogène'), 0)
        / sum(volume)
        FROM '@fait_immatriculations_geographiques.parquet'
        JOIN '@dim_motorisation.parquet' USING (id_motorisation)
        JOIN '@dim_geographie.parquet' USING (id_geographie)
        WHERE annee BETWEEN 2011 AND 2025 GROUP BY 1, 2"""
    )
    compares = 0
    for code, annee, volume, part in lignes:
        if code not in departements:
            continue
        assert departements[code]["volumes"][annee - 2011] == volume
        valeur = departements[code]["parts_pct"]["electrique"][annee - 2011]
        assert valeur == pytest.approx(part, abs=1e-4)
        compares += 1
    assert (len(departements), compares) == (101, 101 * 15)


def test_le_site_n_arrondit_pas_deux_fois(gold):
    """Une part publiée à quatre décimales s'affiche comme la valeur exacte, à une décimale."""
    dixieme = Decimal("0.1")
    lignes = gold(
        """SELECT code_departement, sum(volume) FILTER (motorisation = 'Électrique et hydrogène'),
        sum(volume) FROM '@fait_immatriculations_geographiques.parquet'
        JOIN '@dim_motorisation.parquet' USING (id_motorisation)
        JOIN '@dim_geographie.parquet' USING (id_geographie) WHERE annee = 2025 GROUP BY 1"""
    )
    exactes = {
        code: (Decimal(100) * int(e or 0) / int(v)).quantize(dixieme, ROUND_HALF_UP)
        for code, e, v in lignes
    }
    for departement in lire("territoires")["departements"]:
        publiee = Decimal(str(departement["parts_pct"]["electrique"][-1]))
        assert publiee.quantize(dixieme, ROUND_HALF_UP) == exactes[departement["code"]]


def test_2026_se_compare_aux_memes_mois(gold, resume):
    recent = resume["recent"]
    cumuls = dict(
        gold(
            f"""SELECT year(date), sum(volume) FROM '@fait_marche_mensuel.parquet'
            WHERE month(date) <= {recent["mois_publies"]} AND year(date) >= 2025 GROUP BY 1"""
        )
    )
    assert cumuls == {2025: recent["cumul_precedent"], 2026: recent["cumul"]}
    assert recent["mois_en_hausse"] + len(recent["mois_en_baisse"]) == recent["mois_publies"]


def test_les_phrases_du_site_restent_vraies(resume):
    """Les titres sont écrits à la main : si les données changent, ce test le signale."""
    marques, energies = resume["marques"], resume["energies"]
    assert resume["marche"]["variation_2019_pct"] < -20
    assert resume["modeles"]["annees_en_tete"] == 13
    assert marques["dacia"]["fin_pct"] / marques["dacia"]["debut_pct"] >= 2
    assert marques["citroen"]["fin_pct"] / marques["citroen"]["debut_pct"] <= 0.5
    assert 48 < energies["hybrides_pct"] < 52
    zones = resume["territoires"]
    assert 2.8 < zones["metropole_pct"] / zones["outre_mer_pct"] < 3.2
    assert resume["recent"]["variation_pct"] > 0
    acheteurs = resume["acheteurs"]
    assert acheteurs["morales_du_marche_pct"] > 50
    assert acheteurs["electrique_morales_pct"] > acheteurs["electrique_morales_2024_pct"]
    assert acheteurs["electrique_physiques_pct"] < acheteurs["electrique_physiques_2024_pct"]
    for part in resume["modeles"]["part_dix_premiers_pct"].values():
        assert 32 < part < 36


def test_la_carte_couvre_les_departements():
    carte, donnees = lire("carte"), lire("territoires")
    codes = {d["code"] for d in donnees["departements"]}
    assert set(carte["contours"]) == codes
    assert set(carte["encart"]["contours"]) == {"75", "92", "93", "94"}
