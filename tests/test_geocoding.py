"""Pruebas unitarias de geocodificación y resolución espacial en Madrid capital."""

from pathlib import Path

import pytest

from tasador.config import Settings
from tasador.ml.predictor import TabularPricePredictor
from tasador.services.geocoding_service import (
    MadridGeocodingService,
    parse_wkt_midpoint,
)

BASE_DIR = Path(__file__).resolve().parents[1]


def _build_geocoder() -> MadridGeocodingService:
    settings = Settings(_env_file=None)
    predictor = TabularPricePredictor(
        model_path=settings.model_path,
        metadata_path=settings.metadata_path,
        comparables_path=settings.comparables_path,
    )
    predictor.load()
    return MadridGeocodingService(settings=settings, predictor=predictor)


def test_locate_point_resolves_madrid_landmarks_and_san_blas() -> None:
    geocoder = _build_geocoder()

    sol = geocoder.locate_point(40.4168, -3.7038)
    assert sol["in_coverage"] is True
    assert sol["distrito"] == "Centro"
    assert sol["micro_barrio"] == "Sol"
    assert sol["mediana_m2"] > 0

    delicias = geocoder.locate_point(40.3955, -3.6928)
    assert delicias["in_coverage"] is True
    assert delicias["distrito"] == "Arganzuela"
    assert delicias["micro_barrio"] == "Delicias"

    serrano = geocoder.locate_point(40.4275, -3.6872)
    assert serrano["in_coverage"] is True
    assert serrano["distrito"] == "Salamanca"
    assert serrano["micro_barrio"] in ("Recoletos", "Castellana")

    san_blas = geocoder.locate_point(40.4415, -3.6237)
    assert san_blas["in_coverage"] is True
    assert san_blas["distrito"] == "San Blas-Canillejas"
    assert san_blas["mediana_m2"] > 0


def test_locate_point_rejects_outside_madrid_capital() -> None:
    geocoder = _build_geocoder()
    barcelona = geocoder.locate_point(41.3874, 2.1686)
    assert barcelona["in_coverage"] is False
    assert "Madrid" in barcelona["detail"]


def test_search_local_zones_finds_barrios_paus_and_san_blas() -> None:
    geocoder = _build_geocoder()

    recoletos = geocoder.search_local_zones("Recoletos", limit=4)
    assert any(r["distrito"] == "Salamanca" and r["micro_barrio"] == "Recoletos" for r in recoletos)

    chueca = geocoder.search_local_zones("Chueca", limit=4)
    assert any(r["distrito"] == "Centro" and r["micro_barrio"] == "Chueca-Justicia" for r in chueca)

    las_tablas = geocoder.search_local_zones("Las Tablas", limit=4)
    assert any(
        r["distrito"] == "Fuencarral-El Pardo" and r["micro_barrio"] == "Las Tablas"
        for r in las_tablas
    )

    san_blas = geocoder.search_local_zones("San Blas", limit=4)
    assert any(r["distrito"] == "San Blas-Canillejas" for r in san_blas)


def test_parse_wkt_midpoint_supports_point_linestring_and_multilinestring() -> None:
    assert parse_wkt_midpoint("POINT(-3.6935 40.4032)") == (40.4032, -3.6935)
    assert parse_wkt_midpoint("LINESTRING(-3.70 40.41, -3.69 40.42, -3.68 40.43)") == (
        40.42,
        -3.69,
    )
    assert parse_wkt_midpoint(
        "MULTILINESTRING((-3.688 40.420,-3.687 40.425,-3.686 40.430),(-3.685 40.432))"
    ) == (40.425, -3.687)
    assert parse_wkt_midpoint("") is None


def test_parse_cartociudad_candidates_filters_madrid_and_resolves_portals() -> None:
    geocoder = _build_geocoder()
    raw_items = [
        {
            "id": "EXT_08059",
            "muni": "Benidorm",
            "muniCode": "03031",
            "type": "callejero",
            "address": "PASEO CASTELLANA, Benidorm",
            "postalCode": "03502",
            "lat": 0.0,
            "lng": 0.0,
        },
        {
            "id": "CMT_1",
            "muni": "Madrid",
            "muniCode": "28079",
            "type": "expendeduria",
            "address": "Estanco Delicias",
            "postalCode": "28045",
            "lat": 40.3955,
            "lng": -3.6928,
        },
        {
            "id": "13.PV.MUN_280790002350",
            "muni": "Madrid",
            "muniCode": "28079",
            "type": "portal",
            "tip_via": "PASEO",
            "portalNumber": 95,
            "address": "PASEO DELICIAS 95, Madrid",
            "postalCode": "28045",
            "lat": 40.3955,
            "lng": -3.6928,
        },
        {
            "id": "280790006094",
            "muni": "Madrid",
            "muniCode": "28079",
            "type": "callejero",
            "tip_via": "CALLE",
            "address": "CALLE SERRANO, Madrid",
            "postalCode": "28001 28006",
            "lat": 0.0,
            "lng": 0.0,
        },
    ]

    parsed = geocoder.parse_cartociudad_candidates(raw_items, limit=6)
    labels = [p["label"] for p in parsed]
    assert "Estanco Delicias" not in labels
    assert not any("Benidorm" in lbl for lbl in labels)
    assert len(parsed) == 2

    portal_hit = parsed[0]
    assert portal_hit["kind"] == "portal"
    assert portal_hit["distrito"] == "Arganzuela"
    assert portal_hit["micro_barrio"] == "Delicias"
    assert portal_hit["mediana_m2"] > 0

    street_hit = parsed[1]
    assert street_hit["kind"] == "street"
    assert street_hit["cartociudad_id"] == "280790006094"
    assert street_hit["lat"] is None


def test_resolve_cartociudad_payload_handles_callejero_wkt() -> None:
    geocoder = _build_geocoder()
    resolved = geocoder.resolve_cartociudad_payload(
        {
            "id": "280790006094",
            "type": "callejero",
            "address": "SERRANO",
            "tip_via": "CALLE",
            "postalCode": "28001 28006",
            "lat": 0.0,
            "lng": 0.0,
            "geom": "MULTILINESTRING((-3.6880 40.4240,-3.6872 40.4275,-3.6865 40.4310))",
        },
        fallback_label="Calle Serrano",
    )
    assert resolved["in_coverage"] is True
    assert resolved["distrito"] == "Salamanca"
    assert resolved["address"] == "Calle Serrano"

    with pytest.raises(ValueError, match="fuera de Madrid capital"):
        geocoder.resolve_cartociudad_payload(
            {
                "type": "portal",
                "address": "BARCELONA",
                "lat": 41.3874,
                "lng": 2.1686,
            }
        )


def test_parse_nominatim_results_filters_by_madrid_geojson() -> None:
    geocoder = _build_geocoder()
    parsed = geocoder.parse_nominatim_results(
        [
            {
                "lat": "40.4168",
                "lon": "-3.7038",
                "address": {"road": "Puerta del Sol", "house_number": "1", "postcode": "28013"},
            },
            {
                "lat": "41.3874",
                "lon": "2.1686",
                "address": {"road": "Las Ramblas"},
            },
        ]
    )
    assert len(parsed) == 1
    assert parsed[0]["distrito"] == "Centro"
    assert parsed[0]["micro_barrio"] == "Sol"
    assert parsed[0]["source"] == "nominatim"
