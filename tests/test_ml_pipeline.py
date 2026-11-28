"""Pruebas de coherencia económica y explicabilidad del modelo tabular entrenado."""

from pathlib import Path

from tasador.config import Settings, _resolve_base_dir
from tasador.ml.predictor import TabularPricePredictor
from tasador.schemas import PropertyInput


def _load_predictor() -> TabularPricePredictor:
    settings = Settings(_env_file=None)
    predictor = TabularPricePredictor(
        model_path=settings.model_path,
        metadata_path=settings.metadata_path,
    )
    predictor.load()
    return predictor


def test_trained_model_exists_and_loads() -> None:
    predictor = _load_predictor()
    assert predictor.is_loaded
    meta = predictor.get_metadata()
    assert meta["metrics"]["test_r2"] >= 0.85


def test_district_hierarchy_salamanca_above_vallecas() -> None:
    predictor = _load_predictor()
    salamanca = PropertyInput(
        barrio="Salamanca",
        metros_cuadrados=90.0,
        habitaciones=3,
        banos=2,
        planta=3,
        ascensor=True,
    )
    vallecas = salamanca.model_copy(update={"barrio": "Puente de Vallecas"})

    price_salamanca, _ = predictor.predict_base_price(salamanca)
    price_vallecas, _ = predictor.predict_base_price(vallecas)

    assert price_salamanca > price_vallecas * 2.0


def test_micro_barrio_hierarchy_recoletos_above_guindalera() -> None:
    predictor = _load_predictor()
    recoletos = PropertyInput(
        barrio="Salamanca",
        micro_barrio="Recoletos",
        tipo_vivienda="Piso",
        metros_cuadrados=106.0,
        habitaciones=2,
        banos=2,
        planta=3,
        ascensor=True,
        exterior=False,
    )
    guindalera = recoletos.model_copy(update={"micro_barrio": "Guindalera"})
    vallecas = recoletos.model_copy(update={"barrio": "Puente de Vallecas", "micro_barrio": None})

    p_recoletos, _ = predictor.predict_base_price(recoletos)
    p_guindalera, _ = predictor.predict_base_price(guindalera)
    p_vallecas, _ = predictor.predict_base_price(vallecas)

    assert p_recoletos > p_guindalera * 1.3 > p_vallecas


def test_property_type_atico_above_piso() -> None:
    predictor = _load_predictor()
    piso = PropertyInput(
        barrio="Salamanca",
        micro_barrio="Recoletos",
        tipo_vivienda="Piso",
        metros_cuadrados=106.0,
        habitaciones=2,
        banos=2,
        planta=3,
        ascensor=True,
        exterior=False,
    )
    atico = piso.model_copy(update={"tipo_vivienda": "Ático"})

    p_piso, _ = predictor.predict_base_price(piso)
    p_atico, _ = predictor.predict_base_price(atico)

    assert p_atico > p_piso


def test_explain_base_price_returns_factors() -> None:
    predictor = _load_predictor()
    prop = PropertyInput(
        barrio="Salamanca",
        micro_barrio="Recoletos",
        tipo_vivienda="Piso",
        metros_cuadrados=106.0,
        habitaciones=2,
        banos=2,
        planta=3,
        ascensor=True,
        exterior=False,
    )
    base_price, _ = predictor.predict_base_price(prop)
    factors = predictor.explain_base_price(prop, base_price)

    assert len(factors) >= 1
    assert any("Recoletos" in f.factor and f.impacto_eur > 0 for f in factors)


def test_area_monotonicity() -> None:
    predictor = _load_predictor()
    small = PropertyInput(
        barrio="Arganzuela",
        metros_cuadrados=55.0,
        habitaciones=1,
        banos=1,
        planta=2,
        ascensor=True,
    )
    large = PropertyInput(
        barrio="Arganzuela",
        metros_cuadrados=120.0,
        habitaciones=3,
        banos=2,
        planta=2,
        ascensor=True,
    )

    p_small, _ = predictor.predict_base_price(small)
    p_large, _ = predictor.predict_base_price(large)

    assert p_large > p_small * 1.6


def test_elevator_impact_on_high_floor() -> None:
    predictor = _load_predictor()
    with_lift = PropertyInput(
        barrio="Chamberí",
        metros_cuadrados=85.0,
        habitaciones=2,
        banos=1,
        planta=5,
        ascensor=True,
    )
    without_lift = with_lift.model_copy(update={"ascensor": False})

    p_lift, _ = predictor.predict_base_price(with_lift)
    p_no_lift, _ = predictor.predict_base_price(without_lift)

    assert p_lift > p_no_lift


def test_district_normalization_handles_missing_accent() -> None:
    predictor = _load_predictor()
    p1, _ = predictor.predict_base_price(
        PropertyInput(barrio="Chamberí", metros_cuadrados=80.0, habitaciones=2, planta=2, ascensor=True)
    )
    p2, _ = predictor.predict_base_price(
        PropertyInput(barrio="chamberi", metros_cuadrados=80.0, habitaciones=2, planta=2, ascensor=True)
    )
    assert abs(p1 - p2) < 1e-6


def test_find_comparables_returns_similar_recoletos_witnesses() -> None:
    predictor = _load_predictor()
    prop = PropertyInput(
        barrio="Salamanca",
        micro_barrio="Recoletos",
        tipo_vivienda="Piso",
        metros_cuadrados=106.0,
        habitaciones=2,
        banos=2,
        planta=3,
        ascensor=True,
        exterior=False,
    )
    comparables = predictor.find_comparables(prop, limit=4)
    assert len(comparables) == 4
    assert all(c.micro_barrio == "Recoletos" for c in comparables)
    assert all(c.estado in {"Obra nueva", "Buen estado", "A reformar"} for c in comparables)
    assert all(c.precio_m2 > 0 and 55 <= c.similitud_pct <= 99 for c in comparables)


def test_positive_amenities_never_reduce_price() -> None:
    predictor = _load_predictor()
    cases = [
        PropertyInput(
            barrio="Ciudad Lineal",
            micro_barrio="Concepción",
            tipo_vivienda="Piso",
            metros_cuadrados=76.0,
            habitaciones=2,
            banos=1,
            planta=5,
            ascensor=False,
            exterior=False,
            terraza=False,
            garaje=False,
            aire_acondicionado=False,
            trastero=False,
        ),
        PropertyInput(
            barrio="Salamanca",
            micro_barrio="Recoletos",
            tipo_vivienda="Piso",
            metros_cuadrados=95.0,
            habitaciones=3,
            banos=2,
            planta=3,
            ascensor=False,
            exterior=False,
            terraza=False,
            garaje=False,
            aire_acondicionado=False,
            trastero=False,
        ),
    ]
    positive_fields = (
        "terraza",
        "garaje",
        "aire_acondicionado",
        "trastero",
        "ascensor",
        "exterior",
        "urbanizacion",
    )
    for base_prop in cases:
        price_without, _ = predictor.predict_base_price(base_prop)
        for field in positive_fields:
            with_amenity = base_prop.model_copy(update={field: True})
            price_with, _ = predictor.predict_base_price(with_amenity)
            assert price_with >= price_without - 1e-6, (
                f"{field} redujo el precio en {base_prop.micro_barrio}: "
                f"{price_with} < {price_without}"
            )
        with_urb = base_prop.model_copy(update={"urbanizacion": True, "piscina": False})
        p_urb, _ = predictor.predict_base_price(with_urb)
        with_urb_pool = with_urb.model_copy(update={"piscina": True})
        p_urb_pool, _ = predictor.predict_base_price(with_urb_pool)
        assert p_urb_pool >= p_urb - 1e-6, (
            f"piscina en urbanización redujo el precio en {base_prop.micro_barrio}: "
            f"{p_urb_pool} < {p_urb}"
        )


def test_find_comparables_aligns_with_renovated_visual_score() -> None:
    predictor = _load_predictor()
    prop = PropertyInput(
        barrio="Ciudad Lineal",
        micro_barrio="Concepción",
        tipo_vivienda="Piso",
        metros_cuadrados=76.0,
        habitaciones=2,
        banos=1,
        planta=5,
        ascensor=True,
        exterior=True,
        terraza=True,
        aire_acondicionado=True,
    )
    comparables = predictor.find_comparables(
        prop,
        limit=4,
        visual_score=8.0,
        reference_price_m2=5400,
    )
    assert len(comparables) == 4
    assert all(c.micro_barrio == "Concepción" for c in comparables)
    assert all(c.estado != "A reformar" for c in comparables)
    assert min(c.precio_m2 for c in comparables) >= 3800


def test_explain_base_price_hides_negative_barrio_but_keeps_structural_drawbacks() -> None:
    predictor = _load_predictor()
    concepcion = PropertyInput(
        barrio="Ciudad Lineal",
        micro_barrio="Concepción",
        tipo_vivienda="Piso",
        metros_cuadrados=76.0,
        habitaciones=2,
        banos=1,
        planta=5,
        ascensor=True,
        exterior=True,
        terraza=True,
        aire_acondicionado=True,
    )
    base_price, _ = predictor.predict_base_price(concepcion)
    factors = predictor.explain_base_price(concepcion, base_price)
    assert factors
    assert all(f.impacto_eur > 0 for f in factors)
    assert not any(f.factor.startswith("Barrio ") and f.impacto_eur < 0 for f in factors)

    sin_ascensor = PropertyInput(
        barrio="Chamberí",
        tipo_vivienda="Piso",
        metros_cuadrados=85.0,
        habitaciones=2,
        banos=1,
        planta=5,
        ascensor=False,
        exterior=False,
    )
    base_no_lift, _ = predictor.predict_base_price(sin_ascensor)
    drawback_factors = predictor.explain_base_price(sin_ascensor, base_no_lift)
    assert any(
        ("Sin ascensor" in f.factor or "Orientación interior" in f.factor) and f.impacto_eur < 0
        for f in drawback_factors
    )


def test_comunidad_madrid_hybrid_valuation_and_neighbors() -> None:
    predictor = _load_predictor()
    assert len(predictor.get_available_municipalities()) == 179

    pozuelo = PropertyInput(
        municipio="Pozuelo de Alarcón",
        barrio="Pozuelo de Alarcón",
        tipo_vivienda="Piso",
        metros_cuadrados=95.0,
        habitaciones=3,
        banos=2,
        planta=2,
        ascensor=True,
        exterior=True,
        terraza=True,
        garaje=True,
    )
    rivas = pozuelo.model_copy(update={"municipio": "Rivas-Vaciamadrid", "barrio": "Rivas-Vaciamadrid"})
    valdemaqueda = PropertyInput(
        municipio="Valdemaqueda",
        barrio="Valdemaqueda",
        tipo_vivienda="Casa o chalet",
        metros_cuadrados=140.0,
        habitaciones=3,
        banos=2,
        planta=0,
        ascensor=False,
        exterior=True,
        terraza=True,
        garaje=True,
    )

    p_pozuelo, band_pozuelo = predictor.predict_base_price(pozuelo)
    p_rivas, band_rivas = predictor.predict_base_price(rivas)
    p_valde, band_valde = predictor.predict_base_price(valdemaqueda)

    assert p_pozuelo > p_rivas > 220000
    assert 150000 < p_valde < p_pozuelo
    assert band_pozuelo == 0.10
    assert band_rivas == 0.10
    assert band_valde == 0.125

    assert predictor.find_comparables(rivas, limit=4) == []
    rivas_neighbors = predictor.find_neighbor_municipalities("Rivas-Vaciamadrid", limit=4)
    valde_neighbors = predictor.find_neighbor_municipalities("Valdemaqueda", limit=4)
    assert len(rivas_neighbors) == 4
    assert len(valde_neighbors) == 4
    assert all(n.distancia_km > 0 for n in rivas_neighbors + valde_neighbors)
    assert any(
        n.municipio in ("Robledo de Chavela", "Santa María de la Alameda", "Navalagamella")
        for n in valde_neighbors
    )

    rivas_factors = predictor.explain_base_price(rivas, p_rivas)
    assert rivas_factors
    assert all(f.impacto_eur > 0 for f in rivas_factors)


def test_chalet_invariants_plot_monotonicity_and_rivas_anchor_calibration() -> None:
    predictor = _load_predictor()

    # En Piso: metros_parcela se fuerza a 0 y piscina sin urbanizacion se fuerza a False
    piso = PropertyInput(
        municipio="Madrid",
        barrio="Salamanca",
        micro_barrio="Recoletos",
        tipo_vivienda="Piso",
        metros_cuadrados=90.0,
        habitaciones=3,
        banos=2,
        planta=3,
        ascensor=True,
        exterior=True,
        urbanizacion=False,
        piscina=True,
        metros_parcela=400.0,
    )
    assert piso.metros_parcela == 0.0
    assert piso.piscina is False

    # En Casa o chalet: planta=0, ascensor=False, exterior=True fijos y sin impactos de orientacion/ascensor
    chalet_a = PropertyInput(
        municipio="Valdemaqueda",
        barrio="Valdemaqueda",
        tipo_vivienda="Casa o chalet",
        metros_cuadrados=168.0,
        habitaciones=5,
        banos=2,
        planta=4,
        ascensor=True,
        exterior=False,
        garaje=True,
        trastero=True,
        metros_parcela=0.0,
    )
    chalet_b = chalet_a.model_copy(update={"planta": 0, "ascensor": False, "exterior": True})
    assert chalet_a.planta == 0
    assert chalet_a.ascensor is False
    assert chalet_a.exterior is True

    pa, _ = predictor.predict_base_price(chalet_a)
    pb, _ = predictor.predict_base_price(chalet_b)
    assert abs(pa - pb) < 1e-6

    factors_chalet = predictor.explain_base_price(chalet_a, pa)
    factor_labels = [f.factor for f in factors_chalet]
    assert not any("exterior" in lbl.lower() or "interior" in lbl.lower() or "ascensor" in lbl.lower() for lbl in factor_labels)

    p_250, _ = predictor.predict_base_price(chalet_a.model_copy(update={"metros_parcela": 250.0}))
    p_600, _ = predictor.predict_base_price(chalet_a.model_copy(update={"metros_parcela": 600.0}))
    assert p_600 >= p_250 >= pa - 1e-6

    # Calibracion del ancla hibrida en Rivas-Vaciamadrid
    rivas_std = PropertyInput(
        municipio="Rivas-Vaciamadrid",
        barrio="Rivas-Vaciamadrid",
        tipo_vivienda="Piso",
        metros_cuadrados=90.0,
        habitaciones=3,
        banos=2,
        planta=2,
        ascensor=True,
        exterior=True,
    )
    p_rivas_std, _ = predictor.predict_base_price(rivas_std)
    expected_rivas = 90.0 * 3350.0
    assert abs(p_rivas_std - expected_rivas) / expected_rivas <= 0.03

    rivas_144 = PropertyInput(
        municipio="Rivas-Vaciamadrid",
        barrio="Rivas-Vaciamadrid",
        tipo_vivienda="Piso",
        metros_cuadrados=144.0,
        habitaciones=4,
        banos=2,
        planta=1,
        ascensor=True,
        exterior=True,
        terraza=True,
        garaje=True,
        aire_acondicionado=True,
        trastero=True,
        urbanizacion=True,
        piscina=True,
    )
    p_rivas_144, _ = predictor.predict_base_price(rivas_144)
    assert p_rivas_144 >= 480000.0


def test_resolve_base_dir_falls_back_to_cwd_for_wheel_install(tmp_path: Path) -> None:
    fake_site_pkg = tmp_path / "venv" / "lib" / "python3.11" / "site-packages" / "tasador" / "config.py"
    fake_site_pkg.parent.mkdir(parents=True)
    fake_site_pkg.write_text("", encoding="utf-8")

    app_dir = tmp_path / "app"
    (app_dir / "models").mkdir(parents=True)

    resolved = _resolve_base_dir(module_file=fake_site_pkg, cwd=app_dir)
    assert resolved == app_dir.resolve()
