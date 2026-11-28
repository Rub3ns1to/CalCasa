"""Descarga, reproyecta, simplifica y valida los límites GeoJSON de la Comunidad de Madrid."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

import httpx

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR / "src"))

from tasador.ml.features import normalize_district_name  # noqa: E402
from tasador.ml.madrid_region import (  # noqa: E402
    MUNICIPALITY_CATALOG,
    format_ine_municipality_name,
    infer_municipality_profile,
    norm_key,
)

DISTRICTS_URL = (
    "https://raw.githubusercontent.com/codeforgermany/click_that_hood/main/public/data/madrid-districts.geojson"
)
BARRIOS_URL = "https://raw.githubusercontent.com/ribanezu/ribanezu.github.io/main/barrios.geojson"
MUNICIPIOS_URLS = (
    "https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/georef-spain-municipio/exports/geojson?where=prov_code%3D%2228%22",
    "https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/georef-spain-municipio/exports/geojson?refine=prov_code%3A%2228%22",
    "https://raw.githubusercontent.com/codeforspain/ds-limites-administrativos/master/data/municipios.geojson",
)

BARRIO_ALIASES: dict[str, str] = {
    "corralejos": "Campo de las Naciones-Corralejos",
    "buenavista": "Buena Vista",
    "justicia": "Chueca-Justicia",
    "cortes": "Huertas-Cortes",
    "embajadores": "Lavapiés-Embajadores",
    "universidad": "Malasaña-Universidad",
    "hispanoamerica": "Bernabéu-Hispanoamérica",
    "rios rosas": "Nuevos Ministerios-Ríos Rosas",
    "fuentelareina": "Fuentelarreina",
    "valverde": "Tres Olivos - Valverde",
    "piovera": "Conde Orgaz-Piovera",
    "valdefuentes": "Valdebebas - Valdefuentes",
    "carmenes": "Los Cármenes",
    "castillejos": "Cuzco-Castillejos",
    "almenara": "Ventilla-Almenara",
    "orcasur": "12 de Octubre-Orcasur",
    "el canaveral": "El Cañaveral - Los Berrocales",
    "valdebernardo": "Valdebernardo - Valderribas",
    "valderrivas": "Valdebernardo - Valderribas",
    "ensanche de vallecas": "Ensanche de Vallecas - La Gavia",
    "villaverde alto, casco historico de villaverde": "San Andrés",
    "san cristobal": "San Cristóbal",
    "los angeles": "Los Ángeles",
    "aguilas": "Águilas",
    "apostol santiago": "Apóstol Santiago",
    "puerta del angel": "Puerta del Ángel",
    "palomeras sureste": "Palomeras sureste",
    "casco historico de vicalvaro": "Casco Histórico de Vicálvaro",
}


def _strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _norm_key(text: str) -> str:
    return " ".join(_strip_accents(text).lower().split())


def utm30n_to_wgs84(easting: float, northing: float) -> list[float]:
    """Convierte coordenadas ETRS89 UTM Huso 30N (EPSG:25830) a [lon, lat] WGS84."""
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    lon0 = math.radians(-3.0)

    x = easting - 500000.0
    y = northing

    m = y / k0
    mu = m / (
        a
        * (
            1.0
            - e2 / 4.0
            - 3.0 * (e2**2) / 64.0
            - 5.0 * (e2**3) / 256.0
        )
    )
    e1 = (1.0 - math.sqrt(1.0 - e2)) / (1.0 + math.sqrt(1.0 - e2))

    phi1 = (
        mu
        + (3.0 * e1 / 2.0 - 27.0 * (e1**3) / 32.0) * math.sin(2.0 * mu)
        + (21.0 * (e1**2) / 16.0 - 55.0 * (e1**4) / 32.0) * math.sin(4.0 * mu)
        + (151.0 * (e1**3) / 96.0) * math.sin(6.0 * mu)
        + (1097.0 * (e1**4) / 512.0) * math.sin(8.0 * mu)
    )

    sin_phi1 = math.sin(phi1)
    cos_phi1 = math.cos(phi1)
    tan_phi1 = math.tan(phi1)

    n1 = a / math.sqrt(1.0 - e2 * (sin_phi1**2))
    t1 = tan_phi1**2
    c1 = ep2 * (cos_phi1**2)
    r1 = a * (1.0 - e2) / ((1.0 - e2 * (sin_phi1**2)) ** 1.5)
    d = x / (n1 * k0)

    lat = phi1 - (n1 * tan_phi1 / r1) * (
        (d**2) / 2.0
        - (5.0 + 3.0 * t1 + 10.0 * c1 - 4.0 * (c1**2) - 9.0 * ep2) * (d**4) / 24.0
        + (
            61.0
            + 90.0 * t1
            + 298.0 * c1
            + 45.0 * (t1**2)
            - 252.0 * ep2
            - 3.0 * (c1**2)
        )
        * (d**6)
        / 720.0
    )
    lon = lon0 + (
        d
        - (1.0 + 2.0 * t1 + c1) * (d**3) / 6.0
        + (5.0 - 2.0 * c1 + 28.0 * t1 - 3.0 * (c1**2) + 8.0 * ep2 + 24.0 * (t1**2))
        * (d**5)
        / 120.0
    ) / cos_phi1

    return [round(math.degrees(lon), 5), round(math.degrees(lat), 5)]


def _perpendicular_distance(
    pt: list[float], start: list[float], end: list[float]
) -> float:
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    if dx == 0.0 and dy == 0.0:
        return math.hypot(pt[0] - start[0], pt[1] - start[1])
    num = abs(dy * pt[0] - dx * pt[1] + end[0] * start[1] - end[1] * start[0])
    return num / math.hypot(dx, dy)


def _douglas_peucker(points: list[list[float]], epsilon: float) -> list[list[float]]:
    if len(points) <= 2:
        return points
    max_dist = 0.0
    split_idx = 0
    for i in range(1, len(points) - 1):
        dist = _perpendicular_distance(points[i], points[0], points[-1])
        if dist > max_dist:
            max_dist = dist
            split_idx = i
    if max_dist > epsilon:
        left = _douglas_peucker(points[: split_idx + 1], epsilon)
        right = _douglas_peucker(points[split_idx:], epsilon)
        return left[:-1] + right
    return [points[0], points[-1]]


def simplify_ring(
    ring: list[list[float]], epsilon: float = 0.00012, utm30n: bool = False
) -> list[list[float]]:
    """Convierte opcionalmente de UTM 30N, simplifica con Douglas-Peucker y redondea."""
    pts = [utm30n_to_wgs84(p[0], p[1]) if utm30n else [round(p[0], 5), round(p[1], 5)] for p in ring]
    if len(pts) < 4:
        return pts

    open_pts = pts[:-1] if pts[0] == pts[-1] else pts
    simplified = _douglas_peucker(open_pts, epsilon)
    if len(simplified) < 3:
        simplified = open_pts[:3]

    closed = [[round(p[0], 5), round(p[1], 5)] for p in simplified]
    if closed[0] != closed[-1]:
        closed.append(list(closed[0]))
    if len(closed) < 4 and len(pts) >= 4:
        return pts
    return closed


def transform_geometry(
    geometry: dict[str, Any], epsilon: float = 0.00012, utm30n: bool = False
) -> dict[str, Any]:
    """Reproyecta (si aplica) y simplifica una geometría Polygon o MultiPolygon."""
    gtype = geometry.get("type")
    coords = geometry.get("coordinates", [])
    if gtype == "Polygon":
        return {
            "type": "Polygon",
            "coordinates": [simplify_ring(r, epsilon=epsilon, utm30n=utm30n) for r in coords],
        }
    if gtype == "MultiPolygon":
        return {
            "type": "MultiPolygon",
            "coordinates": [
                [simplify_ring(r, epsilon=epsilon, utm30n=utm30n) for r in poly]
                for poly in coords
            ],
        }
    raise ValueError(f"Tipo de geometría no soportado: {gtype}")


def _ring_area_and_centroid(ring: list[list[float]]) -> tuple[float, list[float]]:
    if len(ring) < 3:
        return 0.0, [0.0, 0.0]
    area2 = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(len(ring) - 1):
        x0, y0 = ring[i]
        x1, y1 = ring[i + 1]
        cross = x0 * y1 - x1 * y0
        area2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    area = area2 / 2.0
    if abs(area) < 1e-12:
        avg_lon = sum(p[0] for p in ring) / len(ring)
        avg_lat = sum(p[1] for p in ring) / len(ring)
        return 0.0, [round(avg_lat, 5), round(avg_lon, 5)]
    return abs(area), [round(cy / (3.0 * area2), 5), round(cx / (3.0 * area2), 5)]


def compute_bbox_and_centroid(
    geometry: dict[str, Any],
) -> tuple[list[float], list[float]]:
    """Calcula bbox ``[min_lon, min_lat, max_lon, max_lat]`` y centroide ``[lat, lon]``."""
    gtype = geometry["type"]
    polys = [geometry["coordinates"]] if gtype == "Polygon" else geometry["coordinates"]

    min_lon = min_lat = float("inf")
    max_lon = max_lat = float("-inf")
    best_area = -1.0
    best_centroid = [40.4168, -3.7038]

    for poly in polys:
        if not poly:
            continue
        outer = poly[0]
        area, centroid = _ring_area_and_centroid(outer)
        if area > best_area:
            best_area = area
            best_centroid = centroid
        for ring in poly:
            for lon, lat in ring:
                min_lon = min(min_lon, lon)
                min_lat = min(min_lat, lat)
                max_lon = max(max_lon, lon)
                max_lat = max(max_lat, lat)

    bbox = [round(min_lon, 5), round(min_lat, 5), round(max_lon, 5), round(max_lat, 5)]
    return bbox, best_centroid


def _point_in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-15) + xi):
            inside = not inside
        j = i
    return inside


def _point_in_geometry(lat: float, lon: float, geometry: dict[str, Any]) -> bool:
    polys = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    for poly in polys:
        if not poly or not _point_in_ring(lon, lat, poly[0]):
            continue
        if any(_point_in_ring(lon, lat, hole) for hole in poly[1:]):
            continue
        return True
    return False


def _clean_district(raw_name: str) -> str:
    compact = re.sub(r"\s*-\s*", "-", " ".join(str(raw_name).strip().split()))
    return normalize_district_name(compact)


def _first_str(val: Any) -> str:
    if isinstance(val, list):
        return str(val[0]).strip() if val else ""
    if val is None:
        return ""
    return str(val).strip()


def build_municipios_geojson(output_dir: Path | None = None) -> Path:
    """Descarga y simplifica los 179 municipios oficiales de la Comunidad de Madrid."""
    meta_path = BASE_DIR / "models" / "model_metadata.json"
    madrid_mediana_m2 = 5400
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        dist_meds = list((meta.get("district_median_m2") or {}).values())
        if dist_meds:
            dist_meds_sorted = sorted(float(v) for v in dist_meds)
            madrid_mediana_m2 = int(round(dist_meds_sorted[len(dist_meds_sorted) // 2]))

    target_dir = output_dir or (BASE_DIR / "static" / "geo")
    target_dir.mkdir(parents=True, exist_ok=True)

    raw_features: list[dict[str, Any]] = []
    last_error: Exception | None = None
    with httpx.Client(
        timeout=35.0,
        follow_redirects=True,
        headers={"User-Agent": "CalCasa/1.0"},
    ) as client:
        for url in MUNICIPIOS_URLS:
            try:
                res = client.get(url)
                res.raise_for_status()
                payload = res.json()
                feats = payload.get("features", [])
                madrid_only = []
                for feat in feats:
                    props = feat.get("properties") or {}
                    prov_code = _first_str(
                        props.get("prov_code")
                        or props.get("cpro")
                        or props.get("CODPROV")
                        or props.get("provincia_codigo")
                    )
                    ine = _first_str(
                        props.get("mun_code")
                        or props.get("NATCODE")
                        or props.get("CODIGOINE")
                        or props.get("cod_mun")
                    )
                    if ine.startswith("28") or (not ine and prov_code == "28"):
                        madrid_only.append(feat)
                if len(madrid_only) >= 175:
                    raw_features = madrid_only
                    break
            except Exception as exc:
                last_error = exc
                continue

    if not raw_features:
        raise RuntimeError(
            f"No se pudieron descargar los 179 municipios de Madrid: {last_error}"
        )

    parsed_geoms: list[dict[str, Any]] = []
    known_centroids: dict[str, tuple[float, float]] = {}
    catalog_keys = {norm_key(k): k for k in MUNICIPALITY_CATALOG}

    for feat in raw_features:
        props = feat.get("properties") or {}
        raw_name = _first_str(
            props.get("mun_name")
            or props.get("name")
            or props.get("NAMEUNIT")
            or props.get("nombre")
        )
        if not raw_name:
            continue
        formatted = format_ine_municipality_name(raw_name)
        canonical = catalog_keys.get(norm_key(formatted), formatted)
        ine_code = _first_str(
            props.get("mun_code")
            or props.get("cod_mun")
            or props.get("CODIGOINE")
            or props.get("NATCODE")
        )
        geom = transform_geometry(feat["geometry"], epsilon=0.00055, utm30n=False)
        bbox, centroid = compute_bbox_and_centroid(geom)
        parsed_geoms.append(
            {
                "municipio": canonical,
                "ine_code": ine_code,
                "bbox": bbox,
                "centroid": centroid,
                "geometry": geom,
            }
        )
        if canonical in MUNICIPALITY_CATALOG:
            known_centroids[canonical] = (float(centroid[0]), float(centroid[1]))

    muni_features: list[dict[str, Any]] = []
    for item in parsed_geoms:
        profile = infer_municipality_profile(
            name=item["municipio"],
            centroid_lat=float(item["centroid"][0]),
            centroid_lon=float(item["centroid"][1]),
            known_centroids=known_centroids,
        )
        mediana_m2 = madrid_mediana_m2 if item["municipio"] == "Madrid" else profile["mediana_m2"]
        muni_features.append(
            {
                "type": "Feature",
                "properties": {
                    "municipio": item["municipio"],
                    "ine_code": item["ine_code"],
                    "comarca": profile["comarca"],
                    "mediana_m2": mediana_m2,
                    "confianza": profile["confianza"],
                    "centroid": item["centroid"],
                    "bbox": item["bbox"],
                },
                "geometry": item["geometry"],
            }
        )

    muni_features.sort(key=lambda f: f["properties"]["municipio"])
    assert len(muni_features) == 179, f"Esperados 179 municipios, obtenidos {len(muni_features)}"

    municipios_path = target_dir / "madrid_municipios.geojson"
    municipios_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": muni_features}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    def _find_muni(lat: float, lon: float) -> str | None:
        for feat in muni_features:
            if _point_in_geometry(lat, lon, feat["geometry"]):
                return feat["properties"]["municipio"]
        return None

    checks = {
        "Madrid": (40.4168, -3.7038),
        "Rivas-Vaciamadrid": (40.3522, -3.5419),
        "Valdemaqueda": (40.5114, -4.2962),
        "Pozuelo de Alarcón": (40.4352, -3.8134),
        "Alcalá de Henares": (40.4819, -3.3635),
        "Aranjuez": (40.0311, -3.6025),
        "Buitrago del Lozoya": (40.9949, -3.6352),
    }
    for expected, (lat, lon) in checks.items():
        got = _find_muni(lat, lon)
        assert got == expected, f"PIP municipio unexpected para {expected}: {got}"

    print(
        f"GeoJSON municipios OK -> {municipios_path.name}: {len(muni_features)} municipios "
        f"({municipios_path.stat().st_size // 1024} KB)"
    )
    return municipios_path


def build_geojson_assets(output_dir: Path | None = None) -> tuple[Path, Path]:
    """Descarga y construye los GeoJSON ligeros de distritos y barrios de Madrid."""
    meta_path = BASE_DIR / "models" / "model_metadata.json"
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    model_neighborhoods: dict[str, dict[str, str]] = {}
    for dist, items in metadata.get("neighborhoods_by_district", {}).items():
        model_neighborhoods[dist] = {_norm_key(it["nombre"]): it["nombre"] for it in items}

    target_dir = output_dir or (BASE_DIR / "static" / "geo")
    target_dir.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=25.0, follow_redirects=True, headers={"User-Agent": "CalCasa/1.0"}) as client:
        dist_raw = client.get(DISTRICTS_URL)
        dist_raw.raise_for_status()
        barrios_raw = client.get(BARRIOS_URL)
        barrios_raw.raise_for_status()

    dist_features: list[dict[str, Any]] = []
    for feat in dist_raw.json().get("features", []):
        dist_name = _clean_district(feat["properties"]["name"])
        geom = transform_geometry(feat["geometry"], epsilon=0.00014, utm30n=False)
        bbox, centroid = compute_bbox_and_centroid(geom)
        dist_features.append(
            {
                "type": "Feature",
                "properties": {
                    "distrito": dist_name,
                    "centroid": centroid,
                    "bbox": bbox,
                },
                "geometry": geom,
            }
        )

    barrio_features: list[dict[str, Any]] = []
    for feat in barrios_raw.json().get("features", []):
        props = feat["properties"]
        dist_name = _clean_district(props["NOMDIS"])
        barrio_oficial = " ".join(str(props["NOMBRE"]).strip().split())
        key = _norm_key(barrio_oficial)
        dist_lookup = model_neighborhoods.get(dist_name, {})

        micro_barrio: str | None = dist_lookup.get(key)
        if micro_barrio is None and key in BARRIO_ALIASES:
            alias_target = BARRIO_ALIASES[key]
            micro_barrio = dist_lookup.get(_norm_key(alias_target), alias_target)

        geom = transform_geometry(feat["geometry"], epsilon=0.00012, utm30n=True)
        bbox, centroid = compute_bbox_and_centroid(geom)
        barrio_features.append(
            {
                "type": "Feature",
                "properties": {
                    "barrio_oficial": barrio_oficial,
                    "distrito": dist_name,
                    "micro_barrio": micro_barrio,
                    "centroid": centroid,
                    "bbox": bbox,
                },
                "geometry": geom,
            }
        )

    districts_path = target_dir / "madrid_districts.geojson"
    barrios_path = target_dir / "madrid_barrios.geojson"

    districts_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": dist_features}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    barrios_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": barrio_features}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    # Autoverificación de hitos conocidos en Madrid capital
    def _find_barrio(lat: float, lon: float) -> dict[str, Any] | None:
        for feat in barrio_features:
            if _point_in_geometry(lat, lon, feat["geometry"]):
                return feat["properties"]
        return None

    sol = _find_barrio(40.4168, -3.7038)
    assert sol and sol["distrito"] == "Centro" and sol["micro_barrio"] == "Sol", f"Sol unexpected: {sol}"

    delicias_norte = _find_barrio(40.4032, -3.6935)
    assert delicias_norte and delicias_norte["distrito"] == "Arganzuela", f"Delicias 45 unexpected: {delicias_norte}"

    delicias_centro = _find_barrio(40.3955, -3.6928)
    assert delicias_centro and delicias_centro["distrito"] == "Arganzuela" and delicias_centro["micro_barrio"] == "Delicias", f"Delicias centro unexpected: {delicias_centro}"

    serrano = _find_barrio(40.4275, -3.6872)
    assert serrano and serrano["distrito"] == "Salamanca" and serrano["micro_barrio"] in ("Recoletos", "Castellana"), f"Serrano unexpected: {serrano}"

    alcala_520 = _find_barrio(40.4415, -3.6237)
    assert alcala_520 and alcala_520["distrito"] == "San Blas-Canillejas", f"Alcala 520 unexpected: {alcala_520}"

    print(
        f"GeoJSON generados OK -> {districts_path.name}: {len(dist_features)} distritos ({districts_path.stat().st_size // 1024} KB) | "
        f"{barrios_path.name}: {len(barrio_features)} barrios ({barrios_path.stat().st_size // 1024} KB)"
    )
    return districts_path, barrios_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Genera los GeoJSON de la Comunidad de Madrid.")
    parser.add_argument(
        "--only-municipios",
        action="store_true",
        help="Genera únicamente madrid_municipios.geojson (179 municipios).",
    )
    args = parser.parse_args()
    if args.only_municipios:
        build_municipios_geojson()
    else:
        build_geojson_assets()
        build_municipios_geojson()
