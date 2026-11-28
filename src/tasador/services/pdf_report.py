"""Generación de informe ejecutivo de tasación inmobiliaria en PDF."""

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fpdf import FPDF

from tasador.schemas import AppraisalResponse

_FONT_CANDIDATES: list[tuple[Path, Path]] = [
    (Path(r"C:\Windows\Fonts\segoeui.ttf"), Path(r"C:\Windows\Fonts\segoeuib.ttf")),
    (Path(r"C:\Windows\Fonts\arial.ttf"), Path(r"C:\Windows\Fonts\arialbd.ttf")),
    (
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ),
    (
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ),
]

# Paleta oficial CalCasa
PINE = (52, 78, 65)        # #344E41
FOREST = (58, 90, 64)      # #3A5A40
FERN = (88, 129, 87)       # #588157
SAGE = (163, 177, 138)     # #A3B18A
STONE = (218, 215, 205)    # #DAD7CD
CREAM = (246, 245, 240)    # #F6F5F0
ALT_ROW = (250, 249, 246)
RULE = (231, 228, 220)
WHITE = (255, 255, 255)
INK = (30, 41, 59)
BODY = (51, 65, 85)
MUTED = (100, 116, 139)

POS_BG = (237, 244, 235)
POS_BORDER = (163, 177, 138)
NEG_TEXT = (185, 58, 66)
NEG_BG = (254, 242, 242)
NEG_BORDER = (244, 199, 204)
AMBER = (196, 132, 34)
AMBER_BG = (255, 249, 237)
AMBER_BORDER = (240, 212, 155)


def _fmt_eur(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " €"


def _now_madrid() -> datetime:
    try:
        return datetime.now(ZoneInfo("Europe/Madrid"))
    except Exception:
        return datetime.now()


class _AppraisalPDF(FPDF):
    """Documento A4 editorial con soporte Unicode automático y fallback seguro."""

    def __init__(self) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.unicode_font = False
        self.font_family_name = "Helvetica"
        self._configure_fonts()
        self.set_auto_page_break(auto=False)
        self.set_margins(14, 14, 14)
        self.set_title("Informe de Tasación Inmobiliaria - CalCasa Madrid")
        self.set_author("Rubén García Núñez")
        self.set_creator("CalCasa - Tasador Inmobiliario Multimodal")
        self.set_subject("Estimación orientativa del valor de mercado en Madrid")

    def _configure_fonts(self) -> None:
        for regular_path, bold_path in _FONT_CANDIDATES:
            if regular_path.exists() and bold_path.exists():
                try:
                    self.add_font("AppFont", "", str(regular_path))
                    self.add_font("AppFont", "B", str(bold_path))
                    self.unicode_font = True
                    self.font_family_name = "AppFont"
                    return
                except Exception:
                    continue

    def txt(self, value: str) -> str:
        """Garantiza compatibilidad de caracteres si no hay fuente TTF Unicode."""
        if self.unicode_font:
            return value
        normalized = (
            value.replace("€", "EUR")
            .replace("–", "-")
            .replace("—", "-")
            .replace("·", "|")
            .replace("±", "+/-")
            .replace("…", "...")
        )
        return normalized.encode("latin-1", errors="replace").decode("latin-1")


def _draw_calcasa_icon(pdf: _AppraisalPDF, x: float, y: float, size: float) -> None:
    """Dibuja el isotipo vectorial de 3 fachadas Ámsterdam de CalCasa."""
    s = size / 64.0
    pdf.set_fill_color(*STONE)
    pdf.rect(x, y, size, size, style="F", round_corners=True, corner_radius=size * 0.22)

    # Fachada izquierda (#588157)
    pdf.set_fill_color(*FERN)
    pdf.rect(x + 7 * s, y + 28.5 * s, 16 * s, 3 * s, style="F")
    pdf.rect(x + 8 * s, y + 31 * s, 14 * s, 21 * s, style="F")
    pdf.set_fill_color(*STONE)
    for wx, wy in ((10.5, 34.5), (16, 34.5), (10.5, 42.5), (16, 42.5)):
        pdf.rect(x + wx * s, y + wy * s, 3.5 * s, 4.8 * s, style="F")

    # Fachada central en pico (#344E41)
    pdf.set_fill_color(*PINE)
    pdf.polygon(
        [(x + 24 * s, y + 29 * s), (x + 32 * s, y + 12 * s), (x + 40 * s, y + 29 * s)],
        style="F",
    )
    pdf.rect(x + 24 * s, y + 29 * s, 16 * s, 23 * s, style="F")
    pdf.set_fill_color(*STONE)
    pdf.polygon(
        [(x + 32 * s, y + 18 * s), (x + 29.2 * s, y + 24 * s), (x + 34.8 * s, y + 24 * s)],
        style="F",
    )
    pdf.rect(x + 27 * s, y + 34 * s, 4 * s, 5 * s, style="F")
    pdf.rect(x + 33 * s, y + 34 * s, 4 * s, 5 * s, style="F")
    pdf.rect(x + 29.5 * s, y + 43 * s, 5 * s, 9 * s, style="F")

    # Fachada derecha (#A3B18A)
    pdf.set_fill_color(*SAGE)
    pdf.rect(x + 41 * s, y + 30.5 * s, 16 * s, 3 * s, style="F")
    pdf.rect(x + 42 * s, y + 33 * s, 14 * s, 19 * s, style="F")
    pdf.set_fill_color(*STONE)
    for wx, wy in ((44.5, 36.5), (50, 36.5), (44.5, 43.5), (50, 43.5)):
        pdf.rect(x + wx * s, y + wy * s, 3.5 * s, 4.5 * s, style="F")

    pdf.set_draw_color(*PINE)
    pdf.set_line_width(max(0.25, 2.5 * s))
    pdf.line(x + 6 * s, y + 52 * s, x + 58 * s, y + 52 * s)


def _draw_card(
    pdf: _AppraisalPDF,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: tuple[int, int, int] = WHITE,
    border: tuple[int, int, int] | None = STONE,
    radius: float = 2.6,
) -> None:
    pdf.set_fill_color(*fill)
    if border is not None:
        pdf.set_draw_color(*border)
        pdf.set_line_width(0.3)
        pdf.rect(x, y, w, h, style="DF", round_corners=True, corner_radius=radius)
    else:
        pdf.rect(x, y, w, h, style="F", round_corners=True, corner_radius=radius)


def _draw_section_header(
    pdf: _AppraisalPDF, x: float, y: float, step: int, title: str
) -> None:
    ff = pdf.font_family_name
    pdf.set_fill_color(*PINE)
    pdf.rect(x, y + 0.1, 4.4, 4.4, style="F", round_corners=True, corner_radius=2.2)
    pdf.set_xy(x, y + 0.3)
    pdf.set_font(ff, "B", 6.9)
    pdf.set_text_color(*WHITE)
    pdf.cell(4.4, 4.0, str(step), align="C")

    pdf.set_xy(x + 6.0, y + 0.1)
    pdf.set_font(ff, "B", 8.6)
    pdf.set_text_color(*PINE)
    pdf.cell(90, 4.4, pdf.txt(title))


def _truncate_to_width(pdf: _AppraisalPDF, text: str, max_w: float) -> str:
    clean = pdf.txt(" ".join(str(text).strip().split()))
    if not clean or pdf.get_string_width(clean) <= max_w:
        return clean
    ellipsis = pdf.txt("…")
    trimmed = clean
    while trimmed and pdf.get_string_width(trimmed + ellipsis) > max_w:
        trimmed = trimmed[:-1]
    return (trimmed.rstrip() + ellipsis) if trimmed else ellipsis


def _wrap_clamped(
    pdf: _AppraisalPDF,
    text: str,
    max_w: float,
    line_h: float,
    max_lines: int,
) -> list[str]:
    clean = pdf.txt(" ".join(str(text).strip().split()))
    if not clean:
        return []
    lines = pdf.multi_cell(max_w, line_h, clean, dry_run=True, output="LINES")
    if len(lines) <= max_lines:
        return list(lines)
    kept = list(lines[:max_lines])
    kept[-1] = _truncate_to_width(pdf, f"{kept[-1]}…", max_w)
    return kept


def _draw_pill(
    pdf: _AppraisalPDF,
    x: float,
    y: float,
    text: str,
    fill: tuple[int, int, int],
    text_color: tuple[int, int, int],
    border: tuple[int, int, int] | None = None,
    font_size: float = 7.0,
    pad_x: float = 2.6,
    height: float = 5.0,
) -> float:
    ff = pdf.font_family_name
    pdf.set_font(ff, "B", font_size)
    safe_txt = pdf.txt(text)
    pill_w = pdf.get_string_width(safe_txt) + pad_x * 2.0
    pdf.set_fill_color(*fill)
    if border is not None:
        pdf.set_draw_color(*border)
        pdf.set_line_width(0.28)
        pdf.rect(x, y, pill_w, height, style="DF", round_corners=True, corner_radius=2.2)
    else:
        pdf.rect(x, y, pill_w, height, style="F", round_corners=True, corner_radius=2.2)
    pdf.set_xy(x, y + 0.45)
    pdf.set_text_color(*text_color)
    pdf.cell(pill_w, height - 0.9, safe_txt, align="C")
    return pill_w


def generate_appraisal_pdf(appraisal: AppraisalResponse) -> bytes:
    """Construye un informe ejecutivo estético de 1 página A4 con identidad CalCasa."""
    pdf = _AppraisalPDF()
    pdf.add_page()

    prop = appraisal.propiedad
    val = appraisal.valoracion
    vis = appraisal.analisis_visual
    ff = pdf.font_family_name

    # 1. Cabecera corporativa full-bleed (#344E41 + línea #588157)
    pdf.set_fill_color(*PINE)
    pdf.rect(0, 0, 210, 25.2, style="F")
    pdf.set_fill_color(*FERN)
    pdf.rect(0, 25.2, 210, 1.3, style="F")

    _draw_calcasa_icon(pdf, 14, 4.6, 16.0)

    pdf.set_xy(33.5, 5.2)
    pdf.set_font(ff, "B", 15.5)
    pdf.set_text_color(*WHITE)
    title_txt = pdf.txt("CalCasa")
    title_w = pdf.get_string_width(title_txt)
    pdf.cell(title_w + 1, 7.0, title_txt)

    header_badge = "MADRID" if prop.municipio == "Madrid" else "C. DE MADRID"
    _draw_pill(
        pdf,
        33.5 + title_w + 3.0,
        6.1,
        header_badge,
        fill=FERN,
        text_color=WHITE,
        font_size=6.4,
        pad_x=2.2,
        height=4.6,
    )

    pdf.set_xy(33.5, 13.6)
    pdf.set_font(ff, "", 8.6)
    pdf.set_text_color(*STONE)
    pdf.cell(96, 5.0, pdf.txt("Informe Ejecutivo de Tasación Inmobiliaria"))

    fecha = _now_madrid().strftime("%d/%m/%Y · %H:%M")
    pdf.set_xy(130, 6.2)
    pdf.set_font(ff, "", 7.8)
    pdf.set_text_color(*STONE)
    pdf.cell(66, 4.5, pdf.txt(f"Emitido: {fecha}"), align="R")

    pdf.set_xy(130, 12.6)
    pdf.set_font(ff, "B", 8.2)
    pdf.set_text_color(*WHITE)
    pdf.cell(66, 5.0, pdf.txt("Por Rubén García Núñez"), align="R")

    # 2. Tarjeta Hero de valoración
    hero_y = 30.2
    hero_h = 37.5
    _draw_card(pdf, 14, hero_y, 182, hero_h, fill=CREAM, border=SAGE, radius=3.0)
    pdf.set_fill_color(*PINE)
    pdf.rect(14, hero_y, 3.0, hero_h, style="F", round_corners=True, corner_radius=1.5)

    pdf.set_xy(21, hero_y + 3.6)
    pdf.set_font(ff, "B", 7.4)
    pdf.set_text_color(*FERN)
    pdf.cell(72, 4.2, pdf.txt("RANGO DE VALORACIÓN ESTIMADO"))

    if val.comparativa_barrio_pct is not None and val.mediana_barrio_m2:
        sign_c = "+" if val.comparativa_barrio_pct >= 0 else ""
        ref_zone = (
            prop.micro_barrio or prop.barrio
            if prop.municipio == "Madrid"
            else prop.municipio
        )
        pdf.set_font(ff, "B", 6.9)
        comp_raw = (
            f"{sign_c}{val.comparativa_barrio_pct}% vs mediana {ref_zone} "
            f"({val.mediana_barrio_m2:,} €/m²)".replace(",", ".")
        )
        comp_str = _truncate_to_width(pdf, comp_raw, 92.0)
        comp_w = pdf.get_string_width(comp_str) + 5.2
        is_pos_comp = val.comparativa_barrio_pct >= 0
        _draw_pill(
            pdf,
            193.0 - comp_w,
            hero_y + 3.0,
            comp_str,
            fill=POS_BG if is_pos_comp else AMBER_BG,
            text_color=PINE if is_pos_comp else AMBER,
            border=POS_BORDER if is_pos_comp else AMBER_BORDER,
            font_size=6.9,
            pad_x=2.6,
            height=5.0,
        )

    pdf.set_xy(21, hero_y + 9.4)
    pdf.set_font(ff, "B", 19.5)
    pdf.set_text_color(*PINE)
    pdf.cell(168, 9.0, pdf.txt(f"{_fmt_eur(val.rango_min)} – {_fmt_eur(val.rango_max)}"))

    pdf.set_draw_color(*STONE)
    pdf.set_line_width(0.28)
    pdf.line(21, hero_y + 20.8, 191, hero_y + 20.8)

    sign_v = "+" if val.ajuste_visual_pct > 0 else ""
    market_txt = (
        f" · mercado ×{val.factor_actualizacion_mercado}"
        if val.factor_actualizacion_mercado != 1.0
        else ""
    )
    adj_color = FOREST if val.ajuste_visual_pct > 0 else NEG_TEXT if val.ajuste_visual_pct < 0 else INK

    hero_cols = [
        (
            "Estimación central",
            _fmt_eur(val.precio_ajustado),
            f"{val.precio_m2_estimado:,} €/m²".replace(",", "."),
            PINE,
        ),
        (
            "Precio base ML (XGBoost)",
            _fmt_eur(val.precio_base),
            f"{val.precio_m2_base:,} €/m²{market_txt}".replace(",", "."),
            INK,
        ),
        (
            "Ajuste visual y banda",
            f"{sign_v}{val.ajuste_visual_pct}% ({sign_v}{_fmt_eur(val.ajuste_visual_eur)})",
            f"Banda estadística ±{val.banda_incertidumbre_pct}%",
            adj_color,
        ),
    ]
    col_x = 21.0
    for lbl, big_val, sub_val, val_col in hero_cols:
        pdf.set_xy(col_x, hero_y + 22.8)
        pdf.set_font(ff, "", 7.1)
        pdf.set_text_color(*MUTED)
        pdf.cell(54, 3.6, pdf.txt(lbl))

        pdf.set_xy(col_x, hero_y + 26.6)
        pdf.set_font(ff, "B", 10.0 if col_x < 120 else 9.2)
        pdf.set_text_color(*val_col)
        pdf.cell(56, 4.8, _truncate_to_width(pdf, big_val, 55.0))

        pdf.set_xy(col_x, hero_y + 31.6)
        pdf.set_font(ff, "", 7.0)
        pdf.set_text_color(*BODY)
        pdf.cell(56, 3.8, _truncate_to_width(pdf, sub_val, 55.0))
        col_x += 57.5

    # 3. Fila media en 2 tarjetas: Ficha de la vivienda + Factores XGBoost
    mid_y = hero_y + hero_h + 4.0
    mid_h = 42.0
    card_w = 88.5

    # 3A. Ficha de la vivienda
    _draw_card(pdf, 14, mid_y, card_w, mid_h, fill=WHITE, border=STONE)
    _draw_section_header(pdf, 18, mid_y + 3.5, 1, "Ficha de la vivienda")

    pdf.set_font(ff, "B", 6.9)
    tipo_w = pdf.get_string_width(pdf.txt(prop.tipo_vivienda)) + 4.8
    _draw_pill(
        pdf,
        14 + card_w - 4.0 - tipo_w,
        mid_y + 3.2,
        prop.tipo_vivienda,
        fill=CREAM,
        text_color=FOREST,
        border=SAGE,
        font_size=6.9,
        pad_x=2.4,
        height=4.8,
    )

    if prop.municipio == "Madrid":
        ubicacion = f"{prop.micro_barrio} · {prop.barrio}" if prop.micro_barrio else prop.barrio
    else:
        ubicacion = f"{prop.municipio} · Comunidad de Madrid"
    pdf.set_xy(18, mid_y + 10.2)
    pdf.set_font(ff, "B", 9.0)
    pdf.set_text_color(*INK)
    pdf.cell(card_w - 8, 4.6, _truncate_to_width(pdf, ubicacion, card_w - 8.5))

    is_chalet = prop.tipo_vivienda == "Casa o chalet"
    fourth_kpi = (
        (
            "Parcela",
            f"{prop.metros_parcela:.0f} m²" if prop.metros_parcela > 0 else "Sin indicar",
        )
        if is_chalet
        else ("Planta", "Bajo" if prop.planta == 0 else f"{prop.planta}ª")
    )
    kpis = [
        ("Superficie", f"{prop.metros_cuadrados:.0f} m²"),
        ("Habitaciones", str(prop.habitaciones)),
        ("Baños", str(prop.banos)),
        fourth_kpi,
    ]
    tile_w = 19.0
    tile_gap = 1.5
    tile_y = mid_y + 16.4
    for idx, (klbl, kval) in enumerate(kpis):
        tx = 18.0 + idx * (tile_w + tile_gap)
        _draw_card(pdf, tx, tile_y, tile_w, 11.2, fill=CREAM, border=RULE, radius=1.8)
        pdf.set_xy(tx + 1, tile_y + 1.6)
        pdf.set_font(ff, "", 6.4)
        pdf.set_text_color(*MUTED)
        pdf.cell(tile_w - 2, 3.2, pdf.txt(klbl), align="C")
        pdf.set_xy(tx + 1, tile_y + 5.2)
        pdf.set_font(ff, "B", 8.8)
        pdf.set_text_color(*PINE)
        pdf.cell(tile_w - 2, 4.4, pdf.txt(kval), align="C")

    extra_flags: list[tuple[str, bool]] = []
    if not is_chalet:
        extra_flags.extend((("Ascensor", prop.ascensor), ("Exterior", prop.exterior)))
    extra_flags.extend(
        (
            ("Urbanización", prop.urbanizacion),
            ("Piscina", prop.piscina),
            ("Terraza", prop.terraza),
            ("Garaje", prop.garaje),
            ("Aire acond.", prop.aire_acondicionado),
            ("Trastero", prop.trastero),
        )
    )
    extras = [lbl for lbl, enabled in extra_flags if enabled]
    chip_x = 18.0
    chip_y = mid_y + 29.8
    max_chip_right = 14 + card_w - 4.0
    if extras:
        for extra_lbl in extras:
            pdf.set_font(ff, "B", 6.6)
            cw = pdf.get_string_width(pdf.txt(extra_lbl)) + 4.0
            if chip_x + cw > max_chip_right:
                chip_x = 18.0
                chip_y += 5.2
            if chip_y + 4.4 > mid_y + mid_h - 1.5:
                break
            _draw_pill(
                pdf,
                chip_x,
                chip_y,
                extra_lbl,
                fill=POS_BG,
                text_color=PINE,
                border=POS_BORDER,
                font_size=6.6,
                pad_x=2.0,
                height=4.4,
            )
            chip_x += cw + 1.5
    else:
        pdf.set_xy(18, chip_y + 1.0)
        pdf.set_font(ff, "", 7.5)
        pdf.set_text_color(*MUTED)
        pdf.cell(card_w - 8, 4.0, pdf.txt("Sin equipamiento adicional destacado"))

    # 3B. Factores clave XGBoost
    rx = 14 + card_w + 5.0
    _draw_card(pdf, rx, mid_y, card_w, mid_h, fill=WHITE, border=STONE)
    _draw_section_header(pdf, rx + 4.0, mid_y + 3.5, 2, "Factores clave (XGBoost)")

    factors = val.factores_precio_base[:5]
    if factors:
        fy = mid_y + 10.6
        for factor in factors:
            is_pos = factor.impacto_eur >= 0
            sign_f = "+" if is_pos else ""
            impact_str = f"{sign_f}{_fmt_eur(factor.impacto_eur)} ({sign_f}{factor.impacto_pct}%)"

            pdf.set_font(ff, "B", 6.7)
            pill_w = pdf.get_string_width(pdf.txt(impact_str)) + 4.0
            pill_x = rx + card_w - 4.0 - pill_w
            _draw_pill(
                pdf,
                pill_x,
                fy,
                impact_str,
                fill=POS_BG if is_pos else NEG_BG,
                text_color=PINE if is_pos else NEG_TEXT,
                border=POS_BORDER if is_pos else NEG_BORDER,
                font_size=6.7,
                pad_x=2.0,
                height=4.7,
            )

            pdf.set_xy(rx + 4.0, fy + 0.4)
            pdf.set_font(ff, "", 7.7)
            pdf.set_text_color(*BODY)
            lbl_max_w = max(24.0, pill_x - (rx + 4.0) - 2.0)
            pdf.cell(lbl_max_w, 4.0, _truncate_to_width(pdf, factor.factor, lbl_max_w))
            fy += 5.9
    else:
        pdf.set_xy(rx + 4.0, mid_y + 14.0)
        pdf.set_font(ff, "", 7.8)
        pdf.set_text_color(*MUTED)
        pdf.multi_cell(
            card_w - 8.0,
            4.0,
            pdf.txt(
                "Configuración estándar de referencia en su zona; "
                "el valor base refleja la mediana estructural."
            ),
        )

    # 4. Auditoría visual (sin exponer cadenas técnicas crudas de proveedor/modelo en el cuerpo)
    audit_y = mid_y + mid_h + 4.0
    has_comps = bool(appraisal.comparables)
    has_neighbors = (not has_comps) and bool(appraisal.municipios_vecinos)
    max_audit_bottom = 228.0 if (has_comps or has_neighbors) else 274.0

    # Preparar textos medidos con exactitud antes de dibujar la caja contenedora
    pdf.set_font(ff, "", 7.9)
    just_lines = _wrap_clamped(pdf, vis.justificacion, 170.0, 3.8, max_lines=4)
    just_box_h = 7.2 + len(just_lines) * 3.8 + 1.8

    pdf.set_font(ff, "", 7.6)
    strength_blocks = [_wrap_clamped(pdf, item, 79.0, 3.6, max_lines=2) for item in vis.puntos_fuertes[:3]]
    improve_blocks = [_wrap_clamped(pdf, item, 79.0, 3.6, max_lines=2) for item in vis.puntos_mejora[:3]]

    def _list_height(blocks: list[list[str]]) -> float:
        if not blocks:
            return 4.5
        return sum(len(b) * 3.6 + 1.5 for b in blocks)

    lists_h = max(_list_height(strength_blocks), _list_height(improve_blocks))
    raw_audit_h = 25.0 + just_box_h + 7.5 + lists_h + 3.5
    audit_h = min(raw_audit_h, max_audit_bottom - audit_y)

    _draw_card(pdf, 14, audit_y, 182, audit_h, fill=WHITE, border=STONE)
    _draw_section_header(
        pdf, 18, audit_y + 3.5, 3, f"Auditoría visual ({appraisal.fotos_analizadas} foto/s)"
    )

    score_pill_txt = f"Score {val.score_visual_ponderado} / 10"
    pdf.set_font(ff, "B", 7.1)
    score_w = pdf.get_string_width(pdf.txt(score_pill_txt)) + 5.2
    score_x = 192.0 - score_w
    _draw_pill(
        pdf,
        score_x,
        audit_y + 3.2,
        score_pill_txt,
        fill=PINE,
        text_color=WHITE,
        font_size=7.1,
        pad_x=2.6,
        height=5.0,
    )

    estado_txt = _truncate_to_width(pdf, vis.estado_general, 55.0)
    estado_w = pdf.get_string_width(estado_txt) + 5.2
    _draw_pill(
        pdf,
        score_x - estado_w - 2.0,
        audit_y + 3.2,
        estado_txt,
        fill=CREAM,
        text_color=PINE,
        border=SAGE,
        font_size=7.1,
        pad_x=2.6,
        height=5.0,
    )

    # 3 barras visuales horizontales (Reforma 45%, Calidades 30%, Luminosidad 25%)
    bars = [
        ("Reforma (45%)", vis.reforma, PINE),
        ("Calidades (30%)", vis.calidades, FERN),
        ("Luminosidad (25%)", vis.luminosidad, AMBER),
    ]
    bar_w = 55.5
    bar_y = audit_y + 11.4
    for idx, (blbl, bscore, bcol) in enumerate(bars):
        bx = 18.0 + idx * (bar_w + 3.7)
        pdf.set_xy(bx, bar_y)
        pdf.set_font(ff, "", 7.3)
        pdf.set_text_color(*BODY)
        pdf.cell(41, 3.6, pdf.txt(blbl))

        pdf.set_xy(bx + 41, bar_y)
        pdf.set_font(ff, "B", 7.5)
        pdf.set_text_color(*PINE)
        pdf.cell(bar_w - 41, 3.6, f"{bscore} / 10", align="R")

        pdf.set_fill_color(*RULE)
        pdf.rect(bx, bar_y + 4.4, bar_w, 2.6, style="F", round_corners=True, corner_radius=1.1)
        fill_w = max(2.5, (bscore / 10.0) * bar_w)
        pdf.set_fill_color(*bcol)
        pdf.rect(bx, bar_y + 4.4, fill_w, 2.6, style="F", round_corners=True, corner_radius=1.1)

    # Bloque de Justificación
    jy = audit_y + 21.8
    _draw_card(pdf, 18, jy, 174, just_box_h, fill=CREAM, border=STONE, radius=2.0)
    pdf.set_fill_color(*FERN)
    pdf.rect(18, jy, 1.8, just_box_h, style="F", round_corners=True, corner_radius=0.9)

    pdf.set_xy(22.2, jy + 1.8)
    pdf.set_font(ff, "B", 6.8)
    pdf.set_text_color(*FERN)
    pdf.cell(165, 3.4, pdf.txt("JUSTIFICACIÓN DE LA VALORACIÓN"))

    pdf.set_font(ff, "", 7.9)
    pdf.set_text_color(*BODY)
    line_y = jy + 5.8
    for line in just_lines:
        pdf.set_xy(22.2, line_y)
        pdf.cell(166, 3.8, line)
        line_y += 3.8

    # Dos columnas: Puntos fuertes | Aspectos mejorables
    cols_y = jy + just_box_h + 3.2
    bottom_limit = audit_y + audit_h - 3.0
    col_specs = [
        (18.0, "Puntos fuertes", FOREST, FERN, strength_blocks, "Sin puntos destacados adicionales."),
        (108.0, "Aspectos mejorables", AMBER, AMBER, improve_blocks, "Sin mejoras prioritarias detectadas."),
    ]
    for cx, ctitle, title_col, dot_col, blocks, empty_txt in col_specs:
        pdf.set_xy(cx, cols_y)
        pdf.set_font(ff, "B", 7.6)
        pdf.set_text_color(*title_col)
        pdf.cell(82, 4.0, pdf.txt(ctitle))

        iy = cols_y + 5.0
        pdf.set_font(ff, "", 7.6)
        pdf.set_text_color(*BODY)
        if not blocks:
            pdf.set_xy(cx, iy)
            pdf.set_text_color(*MUTED)
            pdf.cell(82, 3.8, pdf.txt(empty_txt))
            continue

        for lines in blocks:
            block_h = len(lines) * 3.6
            if iy + block_h > bottom_limit:
                break
            pdf.set_fill_color(*dot_col)
            pdf.rect(cx + 0.5, iy + 1.1, 1.6, 1.6, style="F", round_corners=True, corner_radius=0.8)
            for l_txt in lines:
                pdf.set_xy(cx + 4.0, iy)
                pdf.cell(80, 3.6, l_txt)
                iy += 3.6
            iy += 1.4

    # 5. Testigos comparables anonimizados
    if has_comps:
        comp_rows = appraisal.comparables[:4]
        comp_y = audit_y + audit_h + 4.0
        comp_h = 11.2 + 6.2 + len(comp_rows) * 5.9 + 3.5
        if comp_y + comp_h <= 277.5:
            _draw_card(pdf, 14, comp_y, 182, comp_h, fill=WHITE, border=STONE)
            _draw_section_header(pdf, 18, comp_y + 3.5, 4, "Testigos comparables reales del mercado")
            top_txt = f"Anonimizados · Top {len(comp_rows)}"
            pdf.set_font(ff, "B", 6.8)
            top_w = pdf.get_string_width(pdf.txt(top_txt)) + 4.8
            _draw_pill(
                pdf,
                192.0 - top_w,
                comp_y + 3.2,
                top_txt,
                fill=CREAM,
                text_color=FOREST,
                border=SAGE,
                font_size=6.8,
                pad_x=2.4,
                height=4.8,
            )

            col_widths = [34.0, 18.0, 23.0, 11.5, 13.5, 13.0, 23.5, 19.5, 18.0]
            headers = ["Zona", "Tipo", "Estado", "m²", "Hab/B", "Planta", "Precio est.", "€/m²", "Similitud"]
            aligns = ["L", "L", "C", "R", "C", "R", "R", "R", "C"]

            tx = 18.0
            ty = comp_y + 10.6
            pdf.set_fill_color(*CREAM)
            pdf.rect(tx, ty, sum(col_widths), 6.2, style="F")
            pdf.set_draw_color(*SAGE)
            pdf.set_line_width(0.32)
            pdf.line(tx, ty + 6.2, tx + sum(col_widths), ty + 6.2)

            cx = tx
            pdf.set_font(ff, "B", 7.3)
            pdf.set_text_color(*PINE)
            for width, hdr, al in zip(col_widths, headers, aligns, strict=True):
                pdf.set_xy(cx + 1.2, ty + 1.1)
                pdf.cell(width - 2.4, 4.0, pdf.txt(hdr), align=al)
                cx += width
            ty += 6.2

            for r_idx, comp in enumerate(comp_rows):
                if r_idx % 2 == 1:
                    pdf.set_fill_color(*ALT_ROW)
                    pdf.rect(tx, ty, sum(col_widths), 5.9, style="F")

                barrio_txt = comp.micro_barrio or comp.distrito
                estado_txt = comp.estado or "Buen estado"
                row_vals = [
                    _truncate_to_width(pdf, barrio_txt, col_widths[0] - 2.4),
                    _truncate_to_width(pdf, comp.tipo_vivienda, col_widths[1] - 2.4),
                    estado_txt,
                    f"{comp.metros_cuadrados}",
                    f"{comp.habitaciones}/{comp.banos}",
                    f"{comp.planta}ª" if comp.planta > 0 else "Bajo",
                    _fmt_eur(comp.precio_estimado),
                    f"{comp.precio_m2:,} €".replace(",", "."),
                    f"{comp.similitud_pct}%",
                ]

                cx = tx
                for c_idx, (width, cell_val, al) in enumerate(
                    zip(col_widths, row_vals, aligns, strict=True)
                ):
                    if c_idx == 2:
                        if cell_val == "Obra nueva":
                            e_fill, e_text, e_border = POS_BG, FOREST, FERN
                        elif cell_val == "A reformar":
                            e_fill, e_text, e_border = AMBER_BG, AMBER, AMBER_BORDER
                        else:
                            e_fill, e_text, e_border = CREAM, PINE, STONE
                        pdf.set_font(ff, "B", 6.2)
                        pill_w = pdf.get_string_width(pdf.txt(cell_val)) + 2.8
                        pill_x = cx + max(0.5, (width - pill_w) / 2.0)
                        _draw_pill(
                            pdf,
                            pill_x,
                            ty + 0.85,
                            cell_val,
                            fill=e_fill,
                            text_color=e_text,
                            border=e_border,
                            font_size=6.2,
                            pad_x=1.4,
                            height=4.2,
                        )
                    elif c_idx == len(col_widths) - 1:
                        pdf.set_font(ff, "B", 6.6)
                        sim_w = pdf.get_string_width(pdf.txt(cell_val)) + 3.2
                        sim_x = cx + max(0.5, (width - sim_w) / 2.0)
                        _draw_pill(
                            pdf,
                            sim_x,
                            ty + 0.85,
                            cell_val,
                            fill=POS_BG,
                            text_color=PINE,
                            border=POS_BORDER,
                            font_size=6.6,
                            pad_x=1.6,
                            height=4.2,
                        )
                    else:
                        is_bold_col = c_idx in (0, 6)
                        pdf.set_font(ff, "B" if is_bold_col else "", 7.5)
                        pdf.set_text_color(*(PINE if is_bold_col else BODY))
                        pdf.set_xy(cx + 1.2, ty + 0.95)
                        pdf.cell(width - 2.4, 4.0, pdf.txt(cell_val), align=al)
                    cx += width

                pdf.set_draw_color(*RULE)
                pdf.set_line_width(0.2)
                pdf.line(tx, ty + 5.9, tx + sum(col_widths), ty + 5.9)
                ty += 5.9

    elif has_neighbors:
        neigh_rows = appraisal.municipios_vecinos[:4]
        comp_y = audit_y + audit_h + 4.0
        comp_h = 11.2 + 6.2 + len(neigh_rows) * 5.9 + 3.5
        if comp_y + comp_h <= 277.5:
            _draw_card(pdf, 14, comp_y, 182, comp_h, fill=WHITE, border=STONE)
            _draw_section_header(pdf, 18, comp_y + 3.5, 4, "Referencia de municipios vecinos")
            conf_labels = {
                "alta": "Confianza alta",
                "media": "Híbrido municipal",
                "orientativa": "Estimación orientativa",
            }
            top_txt = conf_labels.get(val.nivel_confianza, "Híbrido municipal")
            pdf.set_font(ff, "B", 6.8)
            top_w = pdf.get_string_width(pdf.txt(top_txt)) + 4.8
            _draw_pill(
                pdf,
                192.0 - top_w,
                comp_y + 3.2,
                top_txt,
                fill=CREAM if val.nivel_confianza != "orientativa" else AMBER_BG,
                text_color=FOREST if val.nivel_confianza != "orientativa" else AMBER,
                border=SAGE if val.nivel_confianza != "orientativa" else AMBER_BORDER,
                font_size=6.8,
                pad_x=2.4,
                height=4.8,
            )

            col_widths = [50.0, 56.0, 22.0, 24.0, 22.0]
            headers = ["Municipio", "Comarca", "Distancia", "Ref. €/m²", "vs zona"]
            aligns = ["L", "L", "R", "R", "C"]

            tx = 18.0
            ty = comp_y + 10.6
            pdf.set_fill_color(*CREAM)
            pdf.rect(tx, ty, sum(col_widths), 6.2, style="F")
            pdf.set_draw_color(*SAGE)
            pdf.set_line_width(0.32)
            pdf.line(tx, ty + 6.2, tx + sum(col_widths), ty + 6.2)

            cx = tx
            pdf.set_font(ff, "B", 7.3)
            pdf.set_text_color(*PINE)
            for width, hdr, al in zip(col_widths, headers, aligns, strict=True):
                pdf.set_xy(cx + 1.2, ty + 1.1)
                pdf.cell(width - 2.4, 4.0, pdf.txt(hdr), align=al)
                cx += width
            ty += 6.2

            for r_idx, nb in enumerate(neigh_rows):
                if r_idx % 2 == 1:
                    pdf.set_fill_color(*ALT_ROW)
                    pdf.rect(tx, ty, sum(col_widths), 5.9, style="F")

                sign_n = "+" if nb.diferencia_pct > 0 else ""
                row_vals = [
                    _truncate_to_width(pdf, nb.municipio, col_widths[0] - 2.4),
                    _truncate_to_width(pdf, nb.comarca, col_widths[1] - 2.4),
                    f"{nb.distancia_km:.1f} km",
                    f"{nb.mediana_m2:,} €".replace(",", "."),
                    f"{sign_n}{nb.diferencia_pct}%",
                ]

                cx = tx
                for c_idx, (width, cell_val, al) in enumerate(
                    zip(col_widths, row_vals, aligns, strict=True)
                ):
                    if c_idx == len(col_widths) - 1:
                        is_higher = nb.diferencia_pct >= 0
                        pdf.set_font(ff, "B", 6.6)
                        pill_w = pdf.get_string_width(pdf.txt(cell_val)) + 3.2
                        pill_x = cx + max(0.5, (width - pill_w) / 2.0)
                        _draw_pill(
                            pdf,
                            pill_x,
                            ty + 0.85,
                            cell_val,
                            fill=POS_BG if is_higher else CREAM,
                            text_color=PINE if is_higher else BODY,
                            border=POS_BORDER if is_higher else STONE,
                            font_size=6.6,
                            pad_x=1.6,
                            height=4.2,
                        )
                    else:
                        is_bold_col = c_idx in (0, 3)
                        pdf.set_font(ff, "B" if is_bold_col else "", 7.5)
                        pdf.set_text_color(*(PINE if is_bold_col else BODY))
                        pdf.set_xy(cx + 1.2, ty + 0.95)
                        pdf.cell(width - 2.4, 4.0, pdf.txt(cell_val), align=al)
                    cx += width

                pdf.set_draw_color(*RULE)
                pdf.set_line_width(0.2)
                pdf.line(tx, ty + 5.9, tx + sum(col_widths), ty + 5.9)
                ty += 5.9

    # 6. Pie de página corporativo uniforme
    pdf.set_draw_color(*STONE)
    pdf.set_line_width(0.32)
    pdf.line(14, 280.2, 196, 280.2)

    r2_val = appraisal.modelo_tabular.get("r2_test", "-")
    mape_val = appraisal.modelo_tabular.get("mape_test_pct", "-")
    n_rows = appraisal.modelo_tabular.get("registros_totales") or appraisal.modelo_tabular.get(
        "registros_entrenamiento", "-"
    )
    audit_mode_label = "Modo Demo Local" if vis.mode == "demo" else "Auditoría visual IA"

    pdf.set_xy(14, 282.2)
    pdf.set_font(ff, "", 7.3)
    pdf.set_text_color(*MUTED)
    pdf.cell(
        142,
        4.0,
        _truncate_to_width(
            pdf,
            f"Modelo tabular XGBoost (R² {r2_val} · MAPE {mape_val}% · {n_rows} viviendas) · {audit_mode_label}",
            142.0,
        ),
    )

    pdf.set_xy(156, 282.2)
    pdf.set_font(ff, "B", 7.3)
    pdf.set_text_color(*FERN)
    pdf.cell(40, 4.0, pdf.txt("CalCasa · Madrid"), align="R")

    pdf.set_xy(14, 286.6)
    pdf.set_font(ff, "", 6.9)
    pdf.set_text_color(*MUTED)
    pdf.cell(
        182,
        3.8,
        pdf.txt(
            "Nota: estimación orientativa generada con fines de análisis y portfolio; no sustituye a una tasación oficial ECO."
        ),
    )

    return bytes(pdf.output())
