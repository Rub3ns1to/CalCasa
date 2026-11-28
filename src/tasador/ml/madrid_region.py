"""Referencia territorial, precios base y utilidades geográficas de la Comunidad de Madrid."""

from __future__ import annotations

import math
import re
import unicodedata
from typing import Any

COMARCA_DEFAULTS: dict[str, int] = {
    "Madrid capital": 5400,
    "Área Metropolitana Noroeste": 3850,
    "Área Metropolitana Norte": 3200,
    "Corredor del Henares y Sureste": 2600,
    "Área Metropolitana Sur": 2650,
    "Sierra de Guadarrama": 2450,
    "Sierra Oeste": 1480,
    "Sierra Norte": 1550,
    "Las Vegas y Comarca Sur": 1520,
}

# Catálogo calibrado (mediana orientativa €/m², comarca, nivel de confianza) para la Comunidad de Madrid.
MUNICIPALITY_CATALOG: dict[str, tuple[int, str, str]] = {
    "Madrid": (5400, "Madrid capital", "alta"),
    "Pozuelo de Alarcón": (5090, "Área Metropolitana Noroeste", "media"),
    "Majadahonda": (5100, "Área Metropolitana Noroeste", "media"),
    "Las Rozas de Madrid": (4650, "Área Metropolitana Noroeste", "media"),
    "Alcobendas": (4450, "Área Metropolitana Norte", "media"),
    "Boadilla del Monte": (4300, "Área Metropolitana Noroeste", "media"),
    "Tres Cantos": (4180, "Área Metropolitana Norte", "media"),
    "San Sebastián de los Reyes": (3950, "Área Metropolitana Norte", "media"),
    "Alcorcón": (3600, "Área Metropolitana Sur", "media"),
    "Villaviciosa de Odón": (3550, "Área Metropolitana Noroeste", "media"),
    "Leganés": (3420, "Área Metropolitana Sur", "media"),
    "Getafe": (3360, "Área Metropolitana Sur", "media"),
    "Rivas-Vaciamadrid": (3350, "Corredor del Henares y Sureste", "media"),
    "Coslada": (3260, "Corredor del Henares y Sureste", "media"),
    "Colmenar Viejo": (3190, "Área Metropolitana Norte", "media"),
    "Villanueva de la Cañada": (3150, "Área Metropolitana Noroeste", "media"),
    "Móstoles": (3050, "Área Metropolitana Sur", "media"),
    "Paracuellos de Jarama": (3050, "Área Metropolitana Norte", "media"),
    "Torrejón de Ardoz": (3030, "Corredor del Henares y Sureste", "media"),
    "Alcalá de Henares": (3010, "Corredor del Henares y Sureste", "media"),
    "Fuenlabrada": (3000, "Área Metropolitana Sur", "media"),
    "Torrelodones": (2980, "Sierra de Guadarrama", "media"),
    "Pinto": (2940, "Área Metropolitana Sur", "media"),
    "Valdemorillo": (2920, "Sierra de Guadarrama", "orientativa"),
    "San Lorenzo de El Escorial": (2890, "Sierra de Guadarrama", "media"),
    "Villanueva del Pardillo": (2880, "Área Metropolitana Noroeste", "media"),
    "Collado Villalba": (2850, "Sierra de Guadarrama", "media"),
    "El Escorial": (2800, "Sierra de Guadarrama", "media"),
    "Galapagar": (2790, "Sierra de Guadarrama", "media"),
    "Hoyo de Manzanares": (2780, "Sierra de Guadarrama", "orientativa"),
    "Arganda del Rey": (2710, "Corredor del Henares y Sureste", "media"),
    "San Fernando de Henares": (2660, "Corredor del Henares y Sureste", "media"),
    "Alpedrete": (2650, "Sierra de Guadarrama", "media"),
    "Brunete": (2620, "Área Metropolitana Noroeste", "orientativa"),
    "Arroyomolinos": (2620, "Área Metropolitana Sur", "media"),
    "Valdemoro": (2580, "Área Metropolitana Sur", "media"),
    "Soto del Real": (2560, "Sierra de Guadarrama", "orientativa"),
    "Manzanares el Real": (2520, "Sierra de Guadarrama", "orientativa"),
    "San Agustín del Guadalix": (2520, "Área Metropolitana Norte", "orientativa"),
    "Cobeña": (2450, "Área Metropolitana Norte", "orientativa"),
    "Navalcarnero": (2440, "Área Metropolitana Sur", "media"),
    "Aranjuez": (2420, "Las Vegas y Comarca Sur", "media"),
    "Navacerrada": (2420, "Sierra de Guadarrama", "orientativa"),
    "Parla": (2390, "Área Metropolitana Sur", "media"),
    "Algete": (2380, "Área Metropolitana Norte", "media"),
    "Moralzarzal": (2360, "Sierra de Guadarrama", "media"),
    "Velilla de San Antonio": (2350, "Corredor del Henares y Sureste", "orientativa"),
    "Daganzo de Arriba": (2340, "Corredor del Henares y Sureste", "orientativa"),
    "El Boalo": (2340, "Sierra de Guadarrama", "orientativa"),
    "Guadarrama": (2320, "Sierra de Guadarrama", "media"),
    "Mejorada del Campo": (2320, "Corredor del Henares y Sureste", "media"),
    "Sevilla la Nueva": (2320, "Sierra Oeste", "orientativa"),
    "Becerril de la Sierra": (2290, "Sierra de Guadarrama", "orientativa"),
    "Collado Mediano": (2290, "Sierra de Guadarrama", "orientativa"),
    "Ajalvir": (2280, "Corredor del Henares y Sureste", "orientativa"),
    "Miraflores de la Sierra": (2280, "Sierra de Guadarrama", "orientativa"),
    "Ciempozuelos": (2260, "Área Metropolitana Sur", "media"),
    "Meco": (2260, "Corredor del Henares y Sureste", "media"),
    "Fuente el Saz de Jarama": (2250, "Área Metropolitana Norte", "orientativa"),
    "Cercedilla": (2220, "Sierra de Guadarrama", "orientativa"),
    "Griñón": (2220, "Área Metropolitana Sur", "orientativa"),
    "Camarma de Esteruelas": (2200, "Corredor del Henares y Sureste", "orientativa"),
    "Humanes de Madrid": (2180, "Área Metropolitana Sur", "media"),
    "Moraleja de Enmedio": (2180, "Área Metropolitana Sur", "orientativa"),
    "Los Molinos": (2150, "Sierra de Guadarrama", "orientativa"),
    "Cubas de la Sagra": (2150, "Área Metropolitana Sur", "orientativa"),
    "Torrejón de la Calzada": (2140, "Área Metropolitana Sur", "orientativa"),
    "Pedrezuela": (2120, "Sierra Norte", "orientativa"),
    "Venturada": (2100, "Sierra Norte", "orientativa"),
    "Loeches": (2080, "Corredor del Henares y Sureste", "orientativa"),
    "Torrejón de Velasco": (2080, "Área Metropolitana Sur", "orientativa"),
    "El Molar": (2060, "Sierra Norte", "orientativa"),
    "San Martín de la Vega": (2050, "Área Metropolitana Sur", "media"),
    "Guadalix de la Sierra": (2050, "Sierra Norte", "orientativa"),
    "Quijorna": (2050, "Sierra Oeste", "orientativa"),
    "Torres de la Alameda": (2040, "Corredor del Henares y Sureste", "orientativa"),
    "Campo Real": (1960, "Las Vegas y Comarca Sur", "orientativa"),
    "Rascafría": (1950, "Sierra Norte", "orientativa"),
    "El Álamo": (1920, "Área Metropolitana Sur", "orientativa"),
    "La Cabrera": (1920, "Sierra Norte", "orientativa"),
    "Nuevo Baztán": (1920, "Las Vegas y Comarca Sur", "orientativa"),
    "Navalagamella": (1850, "Sierra Oeste", "orientativa"),
    "Torrelaguna": (1750, "Sierra Norte", "orientativa"),
    "Chinchón": (1720, "Las Vegas y Comarca Sur", "orientativa"),
    "Morata de Tajuña": (1680, "Las Vegas y Comarca Sur", "orientativa"),
    "Villamantilla": (1680, "Sierra Oeste", "orientativa"),
    "Zarzalejo": (1650, "Sierra Oeste", "orientativa"),
    "Buitrago del Lozoya": (1580, "Sierra Norte", "orientativa"),
    "Colmenar del Arroyo": (1560, "Sierra Oeste", "orientativa"),
    "Fresnedillas de la Oliva": (1560, "Sierra Oeste", "orientativa"),
    "Valdilecha": (1540, "Las Vegas y Comarca Sur", "orientativa"),
    "Chapinería": (1520, "Sierra Oeste", "orientativa"),
    "Villamanta": (1520, "Sierra Oeste", "orientativa"),
    "Villarejo de Salvanés": (1520, "Las Vegas y Comarca Sur", "orientativa"),
    "Navas del Rey": (1480, "Sierra Oeste", "orientativa"),
    "Perales de Tajuña": (1480, "Las Vegas y Comarca Sur", "orientativa"),
    "Santa María de la Alameda": (1480, "Sierra Oeste", "orientativa"),
    "Colmenar de Oreja": (1460, "Las Vegas y Comarca Sur", "orientativa"),
    "Pelayos de la Presa": (1460, "Sierra Oeste", "orientativa"),
    "Valdemaqueda": (1450, "Sierra Oeste", "orientativa"),
    "Aldea del Fresno": (1420, "Sierra Oeste", "orientativa"),
    "Robledo de Chavela": (1420, "Sierra Oeste", "orientativa"),
    "Tielmes": (1420, "Las Vegas y Comarca Sur", "orientativa"),
    "Carabaña": (1380, "Las Vegas y Comarca Sur", "orientativa"),
    "San Martín de Valdeiglesias": (1380, "Sierra Oeste", "orientativa"),
    "Orusco de Tajuña": (1350, "Las Vegas y Comarca Sur", "orientativa"),
    "Villa del Prado": (1320, "Sierra Oeste", "orientativa"),
    "Villaconejos": (1320, "Las Vegas y Comarca Sur", "orientativa"),
    "Belmonte de Tajo": (1280, "Las Vegas y Comarca Sur", "orientativa"),
    "Estremera": (1250, "Las Vegas y Comarca Sur", "orientativa"),
    "Fuentidueña de Tajo": (1240, "Las Vegas y Comarca Sur", "orientativa"),
    "Rozas de Puerto Real": (1220, "Sierra Oeste", "orientativa"),
    "Cadalso de los Vidrios": (1180, "Sierra Oeste", "orientativa"),
    "Cenicientos": (1150, "Sierra Oeste", "orientativa"),
}

_INE_TRAILING_ARTICLE_RE = re.compile(r"^(.+?),\s*(El|La|Los|Las)\s*$", re.IGNORECASE)


def strip_accents(text: str) -> str:
    """Elimina signos diacríticos manteniendo los caracteres base."""
    normalized = unicodedata.normalize("NFKD", str(text))
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def norm_key(text: str) -> str:
    """Clave normalizada en minúsculas sin tildes ni espacios duplicados."""
    return " ".join(strip_accents(text).lower().split())


def format_ine_municipality_name(raw: str) -> str:
    """Convierte denominaciones tipo ``'Rozas de Madrid, Las'`` a ``'Las Rozas de Madrid'``."""
    clean = " ".join(str(raw).strip().split())
    match = _INE_TRAILING_ARTICLE_RE.match(clean)
    if match:
        base, article = match.group(1).strip(), match.group(2).strip()
        return f"{article.capitalize()} {base}"
    return clean


_CATALOG_LOOKUP: dict[str, str] = {norm_key(name): name for name in MUNICIPALITY_CATALOG}


def normalize_municipality_name(value: str) -> str:
    """Devuelve el nombre canónico del municipio si consta en el catálogo."""
    formatted = format_ine_municipality_name(value)
    return _CATALOG_LOOKUP.get(norm_key(formatted), formatted)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia aproximada en kilómetros sobre la esfera terrestre."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(dlambda / 2.0) ** 2)
    )
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def infer_municipality_profile(
    name: str,
    centroid_lat: float,
    centroid_lon: float,
    known_centroids: dict[str, tuple[float, float]],
) -> dict[str, Any]:
    """Asigna mediana €/m², comarca y nivel de confianza a cualquiera de los 179 municipios."""
    canonical = normalize_municipality_name(name)
    if canonical in MUNICIPALITY_CATALOG:
        mediana_m2, comarca, confianza = MUNICIPALITY_CATALOG[canonical]
        return {
            "municipio": canonical,
            "mediana_m2": mediana_m2,
            "comarca": comarca,
            "confianza": confianza,
        }

    # Para los municipios rurales pequeños no listados explícitamente, interpolamos IDW
    # usando los 3 municipios catalogados más cercanos (excluida la capital salvo falta de vecinos).
    neighbors: list[tuple[float, str, int, str]] = []
    for ref_name, (ref_lat, ref_lon) in known_centroids.items():
        if ref_name not in MUNICIPALITY_CATALOG or ref_name == "Madrid":
            continue
        med, comarca, _ = MUNICIPALITY_CATALOG[ref_name]
        dist_km = haversine_km(centroid_lat, centroid_lon, ref_lat, ref_lon)
        neighbors.append((dist_km, ref_name, med, comarca))

    neighbors.sort(key=lambda item: item[0])
    top_k = neighbors[:3]
    if not top_k:
        default_comarca = "Sierra Norte" if centroid_lat >= 40.7 else "Sierra Oeste"
        return {
            "municipio": canonical,
            "mediana_m2": COMARCA_DEFAULTS[default_comarca],
            "comarca": default_comarca,
            "confianza": "orientativa",
        }

    nearest_comarca = top_k[0][3]
    weights = [1.0 / max(dist_km, 1.0) ** 1.4 for dist_km, _, _, _ in top_k]
    weighted_m2 = sum(w * med for w, (_, _, med, _) in zip(weights, top_k, strict=True)) / sum(
        weights
    )
    mediana_rounded = int(round(weighted_m2 / 10.0) * 10)
    return {
        "municipio": canonical,
        "mediana_m2": max(1050, mediana_rounded),
        "comarca": nearest_comarca,
        "confianza": "orientativa",
    }
