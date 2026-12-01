"""Pruebas unitarias de detalles libres, validación y plantilla HTML de correo CalCasa."""

import pytest
from pydantic import ValidationError

from tasador.config import Settings
from tasador.schemas import (
    AppraisalResponse,
    EmailReportRequest,
    PropertyInput,
    ValuationBreakdown,
    VisionAssessment,
)
from tasador.services.email_report import build_appraisal_email_html


def _sample_appraisal(prop: PropertyInput | None = None) -> AppraisalResponse:
    p = prop or PropertyInput(
        municipio="Rivas-Vaciamadrid",
        barrio="Rivas-Vaciamadrid",
        tipo_vivienda="Piso",
        metros_cuadrados=86.0,
        habitaciones=3,
        banos=2,
        planta=2,
        ascensor=True,
        exterior=True,
        terraza=True,
        garaje=True,
        urbanizacion=True,
        piscina=True,
        detalles_adicionales="Pista de pádel y terraza de 21 m² con barbacoa <script>alert(1)</script>",
    )
    return AppraisalResponse(
        propiedad=p,
        valoracion=ValuationBreakdown(
            precio_base=362000,
            precio_m2_base=4209,
            score_visual_ponderado=6.25,
            ajuste_visual_pct=2.5,
            ajuste_visual_eur=9000,
            precio_ajustado=371000,
            rango_min=334000,
            rango_max=408000,
            precio_m2_estimado=4314,
            precio_m2_rango_min=3884,
            precio_m2_rango_max=4744,
            banda_incertidumbre_pct=10.0,
            mediana_barrio_m2=3350,
            comparativa_barrio_pct=28.8,
            factor_actualizacion_mercado=1.5,
            nivel_confianza="media",
            modo_estimacion="hibrido_municipal",
        ),
        analisis_visual=VisionAssessment(
            reforma=6,
            luminosidad=7,
            calidades=6,
            estado_general="Buen estado",
            puntos_fuertes=["Salón exterior amplio"],
            puntos_mejora=["Actualizar cocina"],
            justificacion="Vivienda cuidada en urbanización completa.",
            mode="openrouter",
            model_used="google/gemini-3.5-flash-lite",
        ),
        fotos_analizadas=6,
        modelo_tabular={"r2_test": 0.9134, "mape_test_pct": 14.86},
    )


def test_property_input_detalles_adicionales_validation() -> None:
    p = PropertyInput(
        barrio="Retiro",
        metros_cuadrados=90.0,
        habitaciones=3,
        detalles_adicionales="   Terraza   soleada con   pista de pádel   ",
    )
    assert p.detalles_adicionales == "Terraza soleada con pista de pádel"

    empty_p = PropertyInput(
        barrio="Retiro",
        metros_cuadrados=90.0,
        habitaciones=3,
        detalles_adicionales="    ",
    )
    assert empty_p.detalles_adicionales is None

    with pytest.raises(ValidationError):
        PropertyInput(
            barrio="Retiro",
            metros_cuadrados=90.0,
            habitaciones=3,
            detalles_adicionales="x" * 301,
        )


def test_build_appraisal_email_html_includes_logo_details_and_escapes_xss() -> None:
    appraisal = _sample_appraisal()
    subject, html_body, text_body = build_appraisal_email_html(
        appraisal=appraisal,
        nombre="Rubén <Test>",
        direccion="Av. Pablo Iglesias 84",
        public_url="https://calcasa.onrender.com/",
    )

    assert "334.000 € – 408.000 €" in subject
    assert "https://calcasa.onrender.com/static/img/calcasa-logo.png" in html_body
    assert "334.000 € – 408.000 €" in html_body
    assert "Av. Pablo Iglesias 84" in html_body
    assert "Pista de pádel y terraza de 21 m² con barbacoa" in html_body
    assert "<script>" not in html_body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_body
    assert "Rubén &lt;Test&gt;" in html_body
    assert "Rivas-Vaciamadrid" in text_body


def test_build_appraisal_email_html_chalet_omits_floor_and_shows_plot() -> None:
    chalet = PropertyInput(
        municipio="Valdemaqueda",
        barrio="Valdemaqueda",
        tipo_vivienda="Casa o chalet",
        metros_cuadrados=168.0,
        metros_parcela=520.0,
        habitaciones=5,
        banos=1,
        piscina=True,
    )
    _, html_body, _ = build_appraisal_email_html(_sample_appraisal(chalet))

    assert "Parcela / jardín" in html_body
    assert "520 m²" in html_body
    assert "1 baño" in html_body
    assert "Piscina privada" in html_body
    assert "sin ascensor" not in html_body
    assert "Planta:" not in html_body


def test_email_request_and_settings_provider_detection() -> None:
    appraisal = _sample_appraisal()
    req = EmailReportRequest(email="ruben@example.com", nombre="Rubén", appraisal=appraisal)
    assert req.email == "ruben@example.com"

    with pytest.raises(ValidationError):
        EmailReportRequest(email="correo-invalido", appraisal=appraisal)

    assert Settings(_env_file=None).email_provider is None
    assert Settings(_env_file=None, brevo_api_key="xkeysib-real-123", email_from="").email_provider is None
    assert (
        Settings(
            _env_file=None,
            brevo_api_key="xkeysib-real-123",
            email_from="tasaciones@calcasa.es",
        ).email_provider
        == "brevo"
    )
    assert (
        Settings(
            _env_file=None,
            resend_api_key="re_real_123",
            email_from="tasaciones@calcasa.es",
        ).email_provider
        == "resend"
    )
