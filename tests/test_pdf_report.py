"""Pruebas unitarias para la generación del informe ejecutivo en PDF."""

from tasador.schemas import (
    AppraisalResponse,
    ComparableProperty,
    NeighborMunicipality,
    PropertyInput,
    TabularFactor,
    ValuationBreakdown,
    VisionAssessment,
)
from tasador.services.pdf_report import _now_madrid, generate_appraisal_pdf


def test_pdf_report_delicias_openrouter_single_page() -> None:
    appraisal = AppraisalResponse(
        propiedad=PropertyInput(
            barrio="Arganzuela",
            micro_barrio="Delicias",
            tipo_vivienda="Piso",
            metros_cuadrados=149.0,
            habitaciones=3,
            banos=2,
            planta=2,
            ascensor=True,
            exterior=True,
            terraza=True,
            aire_acondicionado=True,
        ),
        valoracion=ValuationBreakdown(
            precio_base=752000,
            precio_m2_base=5047,
            score_visual_ponderado=7.75,
            ajuste_visual_pct=7.5,
            ajuste_visual_eur=56500,
            precio_ajustado=808500,
            rango_min=739500,
            rango_max=877000,
            precio_m2_estimado=5426,
            precio_m2_rango_min=4963,
            precio_m2_rango_max=5886,
            banda_incertidumbre_pct=8.5,
            mediana_barrio_m2=5229,
            comparativa_barrio_pct=3.8,
            factor_actualizacion_mercado=1.35,
            factores_precio_base=[
                TabularFactor(factor="Con ascensor", impacto_eur=101500, impacto_pct=15.6),
                TabularFactor(factor="Barrio Delicias", impacto_eur=-34500, impacto_pct=-4.4),
                TabularFactor(factor="Aire acondicionado", impacto_eur=15500, impacto_pct=2.1),
                TabularFactor(factor="Vivienda exterior", impacto_eur=13500, impacto_pct=1.8),
            ],
        ),
        analisis_visual=VisionAssessment(
            reforma=8,
            luminosidad=7,
            calidades=8,
            estado_general="Reformado",
            puntos_fuertes=[
                "Cocina amplia con isla central y electrodomésticos integrados de estilo clásico actualizado",
                "Carpintería exterior de PVC con rotura de puente térmico y doble acristalamiento",
            ],
            puntos_mejora=[
                "Diseño de papeles pintados en baños y dormitorios muy personal que puede requerir adaptación",
                "Distribución de zonas de paso y almacenaje orientada a optimización del espacio",
            ],
            justificacion=(
                "El inmueble presenta una reforma integral reciente de muy buen gusto, destacando la cocina "
                "abierta con isla y acabados cuidados en baños y suelos de tarima. La luminosidad es notable."
            ),
            mode="openrouter",
            model_used="google/gemini-3.5-flash-lite",
        ),
        fotos_analizadas=10,
        modelo_tabular={"r2_test": 0.9101, "mape_test_pct": 14.42, "registros_totales": 21551},
        comparables=[
            ComparableProperty(
                distrito="Arganzuela",
                micro_barrio="Delicias",
                tipo_vivienda="Piso",
                metros_cuadrados=151,
                habitaciones=3,
                banos=2,
                planta=2,
                ascensor=True,
                exterior=True,
                estado="Buen estado",
                precio_estimado=646500,
                precio_m2=4281,
                similitud_pct=97,
            ),
            ComparableProperty(
                distrito="Arganzuela",
                micro_barrio="Delicias",
                tipo_vivienda="Piso",
                metros_cuadrados=150,
                habitaciones=3,
                banos=2,
                planta=1,
                ascensor=True,
                exterior=True,
                estado="Obra nueva",
                precio_estimado=918000,
                precio_m2=6120,
                similitud_pct=94,
            ),
            ComparableProperty(
                distrito="Arganzuela",
                micro_barrio="Delicias",
                tipo_vivienda="Piso",
                metros_cuadrados=142,
                habitaciones=3,
                banos=2,
                planta=3,
                ascensor=True,
                exterior=True,
                estado="A reformar",
                precio_estimado=590000,
                precio_m2=4155,
                similitud_pct=89,
            ),
        ],
    )
    pdf_bytes = generate_appraisal_pdf(appraisal)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 5000
    assert pdf_bytes.count(b"/Type /Page") - pdf_bytes.count(b"/Type /Pages") == 1
    assert b"/URI" not in pdf_bytes
    assert b"/Annot" not in pdf_bytes
    assert b"onrender.com" not in pdf_bytes


def test_pdf_report_handles_long_strings_negative_values_and_no_comparables() -> None:
    appraisal = AppraisalResponse(
        propiedad=PropertyInput(
            barrio="Chamberí",
            micro_barrio="Nuevos Ministerios-Ríos Rosas",
            tipo_vivienda="Casa o chalet",
            metros_cuadrados=245.0,
            habitaciones=5,
            banos=4,
            planta=0,
            ascensor=False,
            exterior=False,
            terraza=True,
            garaje=True,
            aire_acondicionado=True,
            trastero=True,
        ),
        valoracion=ValuationBreakdown(
            precio_base=980000,
            precio_m2_base=4000,
            score_visual_ponderado=3.1,
            ajuste_visual_pct=-11.5,
            ajuste_visual_eur=-112500,
            precio_ajustado=867500,
            rango_min=793500,
            rango_max=941500,
            precio_m2_estimado=3541,
            precio_m2_rango_min=3239,
            precio_m2_rango_max=3843,
            banda_incertidumbre_pct=8.5,
            mediana_barrio_m2=7181,
            comparativa_barrio_pct=-50.7,
            factor_actualizacion_mercado=1.35,
            factores_precio_base=[
                TabularFactor(factor="Plaza de garaje", impacto_eur=45000, impacto_pct=4.8),
                TabularFactor(
                    factor="Barrio Nuevos Ministerios-Ríos Rosas",
                    impacto_eur=110000,
                    impacto_pct=12.6,
                ),
                TabularFactor(factor="Orientación interior", impacto_eur=-32000, impacto_pct=-3.2),
                TabularFactor(factor="Terraza amplia", impacto_eur=22000, impacto_pct=2.3),
                TabularFactor(factor="Trastero incluido", impacto_eur=9500, impacto_pct=1.0),
            ],
        ),
        analisis_visual=VisionAssessment(
            reforma=2,
            luminosidad=4,
            calidades=3,
            estado_general="A reformar",
            puntos_fuertes=[
                "Gran potencial de redistribución diáfana gracias a estructura de pilares en salón y pasillo principal",
                "Altura de techos superior a la media del entorno clásico de Chamberí",
                "Terraza privada tranquila orientada a patio de manzana amplio con acceso desde dos estancias",
            ],
            puntos_mejora=[
                "Actualización integral de cocina, fontanería, cuadro eléctrico y alicatados antiguos de ambos baños",
                "Sustitución completa de carpinterías de madera originales por ventanas térmicas y acústicas",
                "Acuchillado o cambio completo de pavimento y aislamiento de paredes perimetrales",
            ],
            justificacion=" ".join(
                [
                    "Vivienda en estado original que requiere reforma integral completa de instalaciones,",
                    "cocina y baños, así como mejora del aislamiento térmico y luminosidad artificial",
                    "en las estancias interiores para alcanzar el potencial del entorno prime de Chamberí.",
                ]
                * 2
            ),
            mode="demo",
            model_used="heuristica-local-pillow",
        ),
        fotos_analizadas=6,
        modelo_tabular={"r2_test": 0.9101, "mape_test_pct": 14.42, "registros_totales": 21551},
        comparables=[],
    )
    pdf_bytes = generate_appraisal_pdf(appraisal)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 5000
    assert pdf_bytes.count(b"/Type /Page") - pdf_bytes.count(b"/Type /Pages") == 1
    assert b"/URI" not in pdf_bytes
    assert b"/Annot" not in pdf_bytes
    assert b"onrender.com" not in pdf_bytes


def test_pdf_timestamp_uses_madrid_timezone() -> None:
    now_madrid = _now_madrid()
    assert getattr(now_madrid.tzinfo, "key", None) == "Europe/Madrid"


def test_pdf_report_comunidad_madrid_municipality_with_neighbors_single_page() -> None:
    appraisal = AppraisalResponse(
        propiedad=PropertyInput(
            municipio="Rivas-Vaciamadrid",
            barrio="Rivas-Vaciamadrid",
            tipo_vivienda="Piso",
            metros_cuadrados=98.0,
            habitaciones=3,
            banos=2,
            planta=2,
            ascensor=True,
            exterior=True,
            terraza=True,
            garaje=True,
        ),
        valoracion=ValuationBreakdown(
            precio_base=328000,
            precio_m2_base=3347,
            score_visual_ponderado=7.8,
            ajuste_visual_pct=7.67,
            ajuste_visual_eur=25000,
            precio_ajustado=353000,
            rango_min=317500,
            rango_max=388500,
            precio_m2_estimado=3602,
            precio_m2_rango_min=3240,
            precio_m2_rango_max=3964,
            banda_incertidumbre_pct=10.0,
            mediana_barrio_m2=3350,
            comparativa_barrio_pct=7.5,
            factor_actualizacion_mercado=1.50,
            nivel_confianza="media",
            modo_estimacion="hibrido_municipal",
            nota_cobertura="Estimación híbrida para Rivas-Vaciamadrid.",
            factores_precio_base=[
                TabularFactor(factor="Plaza de garaje", impacto_eur=22000, impacto_pct=7.2),
                TabularFactor(factor="Terraza", impacto_eur=8500, impacto_pct=2.7),
            ],
        ),
        analisis_visual=VisionAssessment(
            reforma=8,
            luminosidad=8,
            calidades=7,
            estado_general="Muy buen estado",
            puntos_fuertes=["Salón luminoso con salida a terraza", "Garaje incluido en finca"],
            puntos_mejora=["Actualización menor de pintura"],
            justificacion="Vivienda familiar en urbanización consolidada de Rivas-Vaciamadrid.",
            mode="openrouter",
            model_used="google/gemini-3.5-flash-lite",
        ),
        fotos_analizadas=5,
        modelo_tabular={"r2_test": 0.9082, "mape_test_pct": 15.06, "registros_totales": 21551},
        comparables=[],
        municipios_vecinos=[
            NeighborMunicipality(municipio="Mejorada del Campo", comarca="Corredor del Henares y Sureste", mediana_m2=2320, distancia_km=6.2, diferencia_pct=-30.7),
            NeighborMunicipality(municipio="Velilla de San Antonio", comarca="Corredor del Henares y Sureste", mediana_m2=2350, distancia_km=6.8, diferencia_pct=-29.9),
            NeighborMunicipality(municipio="Arganda del Rey", comarca="Corredor del Henares y Sureste", mediana_m2=2710, distancia_km=8.5, diferencia_pct=-19.1),
            NeighborMunicipality(municipio="Coslada", comarca="Corredor del Henares y Sureste", mediana_m2=3260, distancia_km=9.1, diferencia_pct=-2.7),
        ],
    )
    pdf_bytes = generate_appraisal_pdf(appraisal)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 5000
    assert pdf_bytes.count(b"/Type /Page") - pdf_bytes.count(b"/Type /Pages") == 1
    assert b"/URI" not in pdf_bytes
    assert b"/Annot" not in pdf_bytes
    assert b"onrender.com" not in pdf_bytes


def test_pdf_report_chalet_valdemaqueda_with_plot_and_pool_single_page() -> None:
    appraisal = AppraisalResponse(
        propiedad=PropertyInput(
            municipio="Valdemaqueda",
            barrio="Valdemaqueda",
            tipo_vivienda="Casa o chalet",
            metros_cuadrados=168.0,
            metros_parcela=500.0,
            habitaciones=5,
            banos=2,
            urbanizacion=True,
            piscina=True,
            terraza=True,
            garaje=True,
            trastero=True,
        ),
        valoracion=ValuationBreakdown(
            precio_base=275000,
            precio_m2_base=1637,
            score_visual_ponderado=7.5,
            ajuste_visual_pct=6.67,
            ajuste_visual_eur=18500,
            precio_ajustado=293500,
            rango_min=257000,
            rango_max=330000,
            precio_m2_estimado=1747,
            precio_m2_rango_min=1530,
            precio_m2_rango_max=1964,
            banda_incertidumbre_pct=12.5,
            mediana_barrio_m2=1450,
            comparativa_barrio_pct=20.5,
            factor_actualizacion_mercado=1.50,
            nivel_confianza="orientativa",
            modo_estimacion="hibrido_municipal",
            nota_cobertura="Estimación orientativa para Valdemaqueda (Sierra Oeste).",
            factores_precio_base=[
                TabularFactor(factor="Parcela (500 m²)", impacto_eur=19500, impacto_pct=7.6),
                TabularFactor(factor="Urbanización con piscina", impacto_eur=14000, impacto_pct=5.4),
                TabularFactor(factor="Plaza de garaje", impacto_eur=12000, impacto_pct=4.6),
            ],
        ),
        analisis_visual=VisionAssessment(
            reforma=8,
            luminosidad=8,
            calidades=7,
            estado_general="Reformado",
            puntos_fuertes=["Parcela ajardinada con piscina", "Salón amplio luminoso"],
            puntos_mejora=["Renovar pérgola exterior"],
            justificacion="Chalet independiente en buen estado con parcela y piscina en Valdemaqueda.",
            mode="demo",
            model_used="heuristica-local-pillow",
        ),
        fotos_analizadas=4,
        modelo_tabular={"r2_test": 0.9134, "mape_test_pct": 14.86, "registros_totales": 21551},
        comparables=[],
        municipios_vecinos=[
            NeighborMunicipality(municipio="Robledo de Chavela", comarca="Sierra Oeste", mediana_m2=1420, distancia_km=6.4, diferencia_pct=-2.1),
            NeighborMunicipality(municipio="Santa María de la Alameda", comarca="Sierra Oeste", mediana_m2=1480, distancia_km=8.1, diferencia_pct=2.1),
        ],
    )
    pdf_bytes = generate_appraisal_pdf(appraisal)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 5000
    assert pdf_bytes.count(b"/Type /Page") - pdf_bytes.count(b"/Type /Pages") == 1
    assert b"/URI" not in pdf_bytes
    assert b"/Annot" not in pdf_bytes
    assert b"onrender.com" not in pdf_bytes
