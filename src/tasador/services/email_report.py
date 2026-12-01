"""Generación y envío de informes de tasación por correo vía API HTTPS."""

import html
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

from tasador.config import Settings
from tasador.schemas import AppraisalResponse, EmailReportRequest, EmailReportResponse


class EmailDeliveryError(Exception):
    """Error al enviar el informe de tasación por correo electrónico."""


class EmailNotConfiguredError(EmailDeliveryError):
    """Error cuando el servidor aún no tiene credenciales de envío de correo."""


def _fmt_eur(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " €"


def _now_madrid_str() -> str:
    try:
        now = datetime.now(ZoneInfo("Europe/Madrid"))
    except Exception:
        now = datetime.now()
    return now.strftime("%d/%m/%Y · %H:%M")


def _extract_http_error_detail(response: httpx.Response, secret: str = "") -> str:
    detail = f"HTTP {response.status_code}"
    try:
        payload = response.json()
        if isinstance(payload, dict):
            msg = payload.get("message") or payload.get("error") or payload.get("detail")
            if isinstance(msg, dict):
                msg = msg.get("message") or ""
            if msg:
                detail = f"HTTP {response.status_code} ({str(msg)[:120]})"
    except Exception:
        pass
    if secret:
        detail = detail.replace(secret, "***")
    return detail


def build_appraisal_email_html(
    appraisal: AppraisalResponse,
    nombre: str | None = None,
    direccion: str | None = None,
    public_url: str = "https://calcasa.onrender.com",
) -> tuple[str, str, str]:
    """Construye el asunto, HTML editorial con logo CalCasa y texto plano del correo."""
    prop = appraisal.propiedad
    val = appraisal.valoracion
    vis = appraisal.analisis_visual
    is_chalet = prop.tipo_vivienda == "Casa o chalet"

    if prop.municipio == "Madrid":
        zona_txt = f"{prop.micro_barrio} ({prop.barrio})" if prop.micro_barrio else prop.barrio
    else:
        zona_txt = f"{prop.municipio} · Comunidad de Madrid"

    ubicacion_completa = f"{direccion} · {zona_txt}" if direccion else zona_txt
    clean_base_url = public_url.rstrip("/") or "https://calcasa.onrender.com"
    logo_url = f"{clean_base_url}/static/img/calcasa-logo.png"

    subject = (
        f"Tu valoración CalCasa: {_fmt_eur(val.rango_min)} – {_fmt_eur(val.rango_max)} "
        f"({prop.tipo_vivienda} en {prop.micro_barrio or (prop.barrio if prop.municipio == 'Madrid' else prop.municipio)})"
    )

    extras: list[str] = []
    if not is_chalet:
        if prop.ascensor:
            extras.append("Ascensor")
        if prop.exterior:
            extras.append("Exterior")
    if prop.urbanizacion:
        extras.append("Urbanización")
    if prop.piscina:
        extras.append("Piscina privada" if is_chalet and not prop.urbanizacion else "Piscina")
    if prop.terraza:
        extras.append("Terraza")
    if prop.garaje:
        extras.append("Garaje")
    if prop.aire_acondicionado:
        extras.append("Aire acondicionado")
    if prop.trastero:
        extras.append("Trastero")
    extras_str = ", ".join(extras) if extras else "Configuración estándar"

    banos_lbl = "baño" if prop.banos == 1 else "baños"
    greeting = f"Estimado/a {html.escape(nombre)}," if nombre else "Hola,"

    bullets: list[tuple[str, str]] = [
        ("Tipo de propiedad", prop.tipo_vivienda),
        ("Superficie construida", f"{prop.metros_cuadrados:.0f} m²"),
    ]
    if is_chalet and prop.metros_parcela > 0:
        bullets.append(("Parcela / jardín", f"{prop.metros_parcela:.0f} m²"))
    bullets.append(("Distribución", f"{prop.habitaciones} hab · {prop.banos} {banos_lbl}"))
    if not is_chalet:
        planta_txt = "Bajo" if prop.planta == 0 else f"Planta {prop.planta}"
        asc_txt = "con ascensor" if prop.ascensor else "sin ascensor"
        bullets.append(("Planta", f"{planta_txt} ({asc_txt})"))
    bullets.extend(
        [
            ("Características", extras_str),
            (
                "Auditoría visual IA",
                f"{vis.estado_general} · Score {val.score_visual_ponderado}/10 "
                f"(Reforma {vis.reforma}/10, Calidades {vis.calidades}/10, Luminosidad {vis.luminosidad}/10)",
            ),
        ]
    )
    if prop.detalles_adicionales:
        bullets.append(("Detalles adicionales", prop.detalles_adicionales))

    bullets_html = "".join(
        (
            '<tr><td style="padding:5px 0;font-size:14px;line-height:1.45;color:#334155;">'
            '<span style="color:#588157;font-weight:bold;padding-right:8px;">&bull;</span>'
            f'<span style="color:#64748B;">{html.escape(label)}:</span> '
            f'<strong style="color:#1E293B;font-weight:600;">{html.escape(value)}</strong>'
            "</td></tr>"
        )
        for label, value in bullets
    )

    vis_sign = "+" if val.ajuste_visual_pct > 0 else ""
    issued_at = _now_madrid_str()
    esc_range = html.escape(f"{_fmt_eur(val.rango_min)} – {_fmt_eur(val.rango_max)}")
    esc_central = html.escape(_fmt_eur(val.precio_ajustado))
    esc_m2 = html.escape(f"{val.precio_m2_estimado:,} €/m²".replace(",", "."))
    esc_base = html.escape(_fmt_eur(val.precio_base))
    esc_vis = html.escape(f"{vis_sign}{val.ajuste_visual_pct}% ({vis_sign}{_fmt_eur(val.ajuste_visual_eur)})")
    esc_band = html.escape(f"±{val.banda_incertidumbre_pct}%")
    esc_ubicacion = html.escape(ubicacion_completa)
    esc_just = html.escape(vis.justificacion)

    html_body = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(subject)}</title>
</head>
<body style="margin:0;padding:0;background-color:#F6F5F0;font-family:'Segoe UI',Helvetica,Arial,sans-serif;color:#1E293B;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#F6F5F0;padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="600" cellspacing="0" cellpadding="0" border="0" style="max-width:600px;width:100%;background-color:#FFFFFF;border:1px solid #DAD7CD;border-radius:16px;overflow:hidden;">
          <!-- Cabecera con Logo CalCasa -->
          <tr>
            <td align="center" style="padding:22px 24px 16px 24px;background-color:#FFFFFF;border-bottom:1px solid #EBE8DF;">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0">
                <tr>
                  <td valign="middle" style="padding-right:10px;">
                    <img src="{html.escape(logo_url)}" width="42" height="42" alt="CalCasa" style="display:block;border:0;border-radius:10px;" />
                  </td>
                  <td valign="middle" align="left">
                    <div style="font-size:20px;font-weight:700;color:#344E41;letter-spacing:-0.02em;line-height:1.1;">CalCasa</div>
                    <div style="font-size:11px;font-weight:600;color:#588157;margin-top:2px;">Comunidad de Madrid · Tasador Multimodal</div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Banner editorial verde pino -->
          <tr>
            <td style="padding:20px 24px 0 24px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#344E41;border-radius:12px;">
                <tr>
                  <td align="center" style="padding:22px 20px;">
                    <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="background-color:#F6F5F0;border-radius:8px;max-width:360px;width:100%;">
                      <tr>
                        <td align="center" style="padding:14px 18px;">
                          <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:#588157;">Informe Digital</div>
                          <div style="font-size:18px;font-weight:700;color:#344E41;margin-top:4px;line-height:1.25;">Tu valoración inmobiliaria</div>
                        </td>
                      </tr>
                    </table>
                    <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#A3B18A;font-weight:700;margin-top:18px;">Rango de valoración estimado</div>
                    <div style="font-size:28px;font-weight:700;color:#FFFFFF;margin-top:4px;letter-spacing:-0.02em;">{esc_range}</div>
                    <div style="font-size:13px;color:#DAD7CD;margin-top:6px;">
                      Estimación central: <strong style="color:#FFFFFF;">{esc_central}</strong> ({esc_m2})
                    </div>
                    <div style="font-size:12px;color:#A3B18A;margin-top:8px;">{esc_ubicacion}</div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Saludo y resumen en viñetas -->
          <tr>
            <td style="padding:24px 28px 12px 28px;font-size:14px;line-height:1.55;color:#334155;">
              <p style="margin:0 0 12px 0;color:#1E293B;font-weight:600;">{greeting}</p>
              <p style="margin:0 0 14px 0;">
                Gracias por utilizar <strong style="color:#344E41;">CalCasa</strong>. Aquí tienes el detalle completo de tu valoración estimada, calculada con nuestro modelo XGBoost calibrado y la auditoría visual de tus fotografías:
              </p>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:4px 0 16px 0;">
                {bullets_html}
              </table>
            </td>
          </tr>

          <!-- Tarjeta de desglose y justificación IA -->
          <tr>
            <td style="padding:0 28px 20px 28px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#F6F5F0;border:1px solid #DAD7CD;border-radius:12px;">
                <tr>
                  <td style="padding:14px 16px;">
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">
                      <tr>
                        <td width="33%" style="padding-right:8px;vertical-align:top;">
                          <div style="font-size:11px;color:#64748B;">Precio base ML</div>
                          <div style="font-size:14px;font-weight:700;color:#344E41;margin-top:2px;">{esc_base}</div>
                        </td>
                        <td width="34%" style="padding:0 6px;vertical-align:top;">
                          <div style="font-size:11px;color:#64748B;">Ajuste visual IA</div>
                          <div style="font-size:14px;font-weight:700;color:#3A5A40;margin-top:2px;">{esc_vis}</div>
                        </td>
                        <td width="33%" style="padding-left:8px;vertical-align:top;">
                          <div style="font-size:11px;color:#64748B;">Banda estadística</div>
                          <div style="font-size:14px;font-weight:700;color:#344E41;margin-top:2px;">{esc_band}</div>
                        </td>
                      </tr>
                    </table>
                    <div style="margin-top:12px;padding-top:10px;border-top:1px solid #DAD7CD;font-size:12px;line-height:1.5;color:#475569;">
                      <strong style="color:#344E41;">Diagnóstico visual:</strong> {esc_just}
                    </div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Pie legal y firma -->
          <tr>
            <td style="padding:14px 28px 22px 28px;background-color:#FAF9F6;border-top:1px solid #EBE8DF;font-size:11px;line-height:1.5;color:#64748B;">
              <p style="margin:0 0 6px 0;">
                Estimación orientativa generada el {html.escape(issued_at)} con fines informativos; no sustituye a una tasación oficial ECO ni a una visita presencial.
              </p>
              <p style="margin:0;color:#344E41;font-weight:600;">
                CalCasa · Comunidad de Madrid · Por Rubén García Núñez
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

    text_lines = [
        "CalCasa · Tasador Inmobiliario Multimodal (Comunidad de Madrid)",
        f"Emitido: {issued_at}",
        "",
        f"Rango estimado: {_fmt_eur(val.rango_min)} – {_fmt_eur(val.rango_max)}",
        f"Estimación central: {_fmt_eur(val.precio_ajustado)} ({val.precio_m2_estimado:,} €/m²)".replace(",", "."),
        f"Ubicación: {ubicacion_completa}",
        "",
        *[f"- {lbl}: {v}" for lbl, v in bullets],
        "",
        f"Desglose: Base ML {_fmt_eur(val.precio_base)} | Ajuste visual {vis_sign}{val.ajuste_visual_pct}% | Banda ±{val.banda_incertidumbre_pct}%",
        f"Diagnóstico visual: {vis.justificacion}",
        "",
        "Nota: estimación orientativa, no sustituye a una tasación oficial ECO.",
    ]
    return subject, html_body, "\n".join(text_lines)


async def send_appraisal_email(
    settings: Settings,
    req: EmailReportRequest,
    base_url_override: str | None = None,
) -> EmailReportResponse:
    """Envía el informe HTML de tasación mediante la API HTTP de Brevo o Resend."""
    provider = settings.email_provider
    if provider is None:
        raise EmailNotConfiguredError(
            "El envío automático por correo aún no está activado en este servidor "
            "(configura BREVO_API_KEY y EMAIL_FROM). Puedes usar 'Ver vista previa' para comprobar cómo queda."
        )

    public_url = (base_url_override or settings.app_public_url).strip() or "https://calcasa.onrender.com"
    subject, html_body, text_body = build_appraisal_email_html(
        appraisal=req.appraisal,
        nombre=req.nombre,
        direccion=req.direccion,
        public_url=public_url,
    )

    timeout = settings.email_timeout_seconds
    async with httpx.AsyncClient(timeout=timeout) as client:
        if provider == "brevo":
            api_key = settings.brevo_api_key.strip()
            payload = {
                "sender": {
                    "name": settings.email_from_name.strip() or "CalCasa · Tasador Inmobiliario",
                    "email": settings.email_from.strip(),
                },
                "to": [
                    {
                        "email": req.email,
                        **({"name": req.nombre} if req.nombre else {}),
                    }
                ],
                "subject": subject,
                "htmlContent": html_body,
                "textContent": text_body,
            }
            response = await client.post(
                "https://api.brevo.com/v3/smtp/email",
                headers={
                    "accept": "application/json",
                    "content-type": "application/json",
                    "api-key": api_key,
                },
                json=payload,
            )
            if response.status_code >= 400:
                reason = _extract_http_error_detail(response, secret=api_key)
                raise EmailDeliveryError(f"No se pudo enviar el correo vía Brevo ({reason}).")
        else:
            api_key = settings.resend_api_key.strip()
            sender_name = settings.email_from_name.strip() or "CalCasa · Tasador Inmobiliario"
            payload = {
                "from": f"{sender_name} <{settings.email_from.strip()}>",
                "to": [req.email],
                "subject": subject,
                "html": html_body,
                "text": text_body,
            }
            response = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            if response.status_code >= 400:
                reason = _extract_http_error_detail(response, secret=api_key)
                raise EmailDeliveryError(f"No se pudo enviar el correo vía Resend ({reason}).")

    return EmailReportResponse(status="sent", provider=provider, recipient=req.email)
