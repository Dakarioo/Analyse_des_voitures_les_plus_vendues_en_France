"""Normalisation des marques, des modèles et des énergies avec les vraies tables."""

from __future__ import annotations

import re

import pytest

from src.transformation.labels import EMPTY, TIDIED, Brands, Energies, Models, clean
from src.utils.config import load_config

CONFIG = load_config()
BRANDS = Brands(CONFIG.table("marques.csv"))
MODELS = Models(CONFIG.table("model_mapping.csv"))
ENERGIES = Energies(CONFIG.table("energies.csv"))


@pytest.mark.parametrize(
    ("label", "model", "expected"),
    [
        ("RENAULT", "CLIO", "Renault"),
        ("  citroën ", "C3", "Citroën"),
        ("MERCEDES BENZ", "CLASSE A", "Mercedes-Benz"),
        ("MERCEDES-AMG", "AMG GT", "Mercedes-Benz"),
        ("BMW I", "I3", "BMW"),
        ("FIAT", "500", "Fiat"),
        ("FIAT", "500 ABARTH", "Abarth"),
        ("SEAT", "CUPRA ATECA", "Cupra"),
        ("JAGUAR LAND ROVER LIMITED", "XE", "Jaguar"),
        ("JAGUAR LAND ROVER LIMITED", "RANGE ROVER EVOQUE", "Land Rover"),
        ("VOLKSWAGEN, VW", "CADDY", "Volkswagen"),
        ("PÖSSL", "CAMPSTER", "Pössl"),
    ],
)
def test_brands(label: str, model: str, expected: str) -> None:
    found = BRANDS.match(label, model)
    assert found.value == expected
    assert found.rule.startswith("marque:")


def test_unknown_brand_is_kept_and_flagged() -> None:
    assert BRANDS.match("NOUVELLE MARQUE").rule == TIDIED
    assert BRANDS.match(None).rule == EMPTY


@pytest.mark.parametrize(
    ("brand", "label", "year", "expected"),
    [
        ("Toyota", "TOYOTA YARIS", 2022, "Yaris"),
        ("Toyota", "YARIS HYBRID", 2015, "Yaris"),
        ("Toyota", "TOYOTA YARIS CROSS", 2022, "Yaris Cross"),
        ("Renault", "CLIO E-TECH HYBRID", 2023, "Clio"),
        ("Renault", "MEGANE SCENIC", 2012, "Scénic"),
        ("Hyundai", "I 20", 2014, "i20"),
        ("Hyundai", "I20", 2023, "i20"),
        ("Volkswagen", "ID.3 PRO 150 KW", 2021, "ID.3"),
        ("BMW", "118D", 2015, "Série 1"),
        ("BMW", "X1", 2015, "X1"),
        ("Mercedes-Benz", "A 180 D", 2021, "Classe A"),
        ("Mercedes-Benz", "CLASSE A", 2015, "Classe A"),
        ("Mercedes-Benz", "GLA 250 E", 2021, "GLA"),
        ("Mercedes-Benz", "SPRINTER", 2021, "Sprinter"),
        ("Audi", "A3 SPORTBACK", 2015, "A3"),
        ("Audi", "Q4 45 E-TRON", 2023, "Q4 e-tron"),
        ("Mazda", "3", 2015, "Mazda3"),
        ("Peugeot", "3008", 2015, "3008"),
        ("Peugeot", "308", 2015, "308"),
        ("Peugeot", "206+", 2011, "206+"),
    ],
)
def test_models(brand: str, label: str, year: int, expected: str) -> None:
    assert MODELS.match(brand, brand, label, year).value == expected


def test_same_label_for_two_vehicles_is_split_by_year() -> None:
    city_car = MODELS.match("DS", "DS", "DS 3", 2016)
    renamed_suv = MODELS.match("DS", "DS", "DS 3", 2024)
    assert (city_car.value, renamed_suv.value) == ("DS 3", "DS 3 Crossback")
    assert city_car.rule != renamed_suv.rule


@pytest.mark.parametrize(
    ("brand", "left", "right"),
    [
        ("Renault", "MEGANE", "MEGANE E-TECH ELECTRIC"),
        ("Volkswagen", "GOLF", "GOLF SPORTSVAN"),
        ("Opel", "ZAFIRA", "ZAFIRA LIFE"),
        ("Ford", "MUSTANG", "MUSTANG MACH-E"),
        ("Citroën", "C4", "C4 CACTUS"),
    ],
)
def test_distinct_vehicles_are_never_merged(brand: str, left: str, right: str) -> None:
    found = {MODELS.match(brand, brand, label, 2020).value for label in (left, right)}
    assert len(found) == 2


def test_label_without_rule_is_only_tidied() -> None:
    match = MODELS.match("Renault", "RENAULT", "RENAULT PROTOTYPE X9", 2020)
    assert (match.value, match.rule) == ("Prototype X9", TIDIED)


@pytest.mark.parametrize("label", ["", None, "UNKNOWN", "Non renseignÃš"])
def test_missing_model_name(label: str | None) -> None:
    assert MODELS.match("Mia", "MIA", label, 2013).rule == EMPTY


@pytest.mark.parametrize(
    ("energy", "mode", "year", "expected"),
    [
        ("petrol", "M", 2018, "ESSENCE_ND"),
        ("Petrol", "M", 2019, "ESSENCE"),
        ("PETROL", "H", 2022, "ESSENCE_HYB"),
        ("diesel", "M", 2010, "DIESEL_ND"),
        ("petrol/electric", "P", 2022, "HYB_RECH"),
        ("electric", "E", 2022, "ELECTRIQUE"),
        ("lpg", "B", 2022, "GAZ_ND"),
        ("vapeur", "M", 2022, None),
    ],
)
def test_energies(energy: str, mode: str, year: int, expected: str | None) -> None:
    assert ENERGIES.match("aee_co2", energy, mode, year) == expected


def test_reference_tables_are_consistent() -> None:
    rules = CONFIG.table("model_mapping.csv")
    brands = {row["marque"] for row in CONFIG.table("marques.csv")}
    codes = {row["code_motorisation"] for row in CONFIG.table("motorisations.csv")}
    assert len({row["regle"] for row in rules}) == len(rules)
    assert {row["marque"] for row in rules} <= brands
    assert {row["code_motorisation"] for row in CONFIG.table("energies.csv")} <= codes
    assert all(re.compile(row["motif"]) for row in rules)
    departments = CONFIG.table("departements.csv")
    assert len({row["code_departement"] for row in departments}) == len(departments) == 101


def test_clean_accepts_anything() -> None:
    assert clean(" Mégane \u00a0 Scénic ") == "MEGANE SCENIC"
    assert clean(None) == clean(float("nan")) == ""
