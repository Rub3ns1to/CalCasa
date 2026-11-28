"""Servicio de geocodificación y resolución espacial para toda la Comunidad de Madrid."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from tasador.config import Settings
from tasador.ml.features import MADRID_DISTRICTS, normalize_district_name
from tasador.ml.madrid_region import normalize_municipality_name
from tasador.ml.predictor import TabularPricePredictor

CARTOCIUDAD_BASE_URL = "https://www.cartociudad.es/geocoder/api/geocoder"
NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"

# Asociación de PAUs y denominaciones de Kaggle sin polígono exacto propio hacia su barrio oficial.
PAU_TO_OFFICIAL_BARRIO: dict[tuple[str, str], str] = {
    ("Fuencarral-El Pardo", "Las Tablas"): "Valverde",
    ("Fuencarral-El Pardo", "Montecarmelo"): "El Goloso",
    ("Fuencarral-El Pardo", "Arroyo del Fresno"): "Mirasierra",
    ("Hortaleza", "Sanchinarro"): "Valdefuentes",
    ("Hortaleza", "Virgen del Cortijo - Manoteras"): "Valdefuentes",
    ("Carabanchel", "Pau de Carabanchel"): "Buenavista",
    ("Vicálvaro", "Ambroz"): "Casco histórico de Vicálvaro",
}


def _norm_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", str(text))
    stripped = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return " ".join(stripped.lower().split())


@dataclass(frozen=True)
class GeoPolygonFeature:
    """Representa un polígono o multipolígono administrativo cargado en memoria."""

    distrito: str
    barrio_oficial: str | None
    micro_barrio: str | None
    centroid: tuple[float, float]
    bbox: tuple[float, float, float, float]  # min_lon, min_lat, max_lon, max_lat
    geometry_type: str
    coordinates: list[Any]
    municipio: str = "Madrid"
    comarca: str | None = None
    confianza: str | None = None
    mediana_m2: int | None = None


def _point_in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-15) + xi
        ):
            inside = not inside
        j = i
    return inside


def _point_in_polygon(lon: float, lat: float, poly: list[Any]) -> bool:
    if not poly or not _point_in_ring(lon, lat, poly[0]):
        return False
    return not any(_point_in_ring(lon, lat, hole) for hole in poly[1:])


def _point_in_feature(lat: float, lon: float, feat: GeoPolygonFeature) -> bool:
    min_lon, min_lat, max_lon, max_lat = feat.bbox
    if not (min_lon <= lon <= max_lon and min_lat <= lat <= max_lat):
        return False
    if feat.geometry_type == "Polygon":
        return _point_in_polygon(lon, lat, feat.coordinates)
    if feat.geometry_type == "MultiPolygon":
        return any(_point_in_polygon(lon, lat, poly) for poly in feat.coordinates)
    return False


def parse_wkt_midpoint(geom_wkt: str | None) -> tuple[float, float] | None:
    """Extrae un punto representativo ``(lat, lon)`` desde WKT POINT/LINESTRING/MULTILINESTRING."""
    if not geom_wkt:
        return None
    txt = str(geom_wkt).strip()
    upper = txt.upper()

    if upper.startswith("POINT"):
        match = re.search(r"POINT\s*\(\s*([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)\s*\)", txt, re.I)
        if match:
            lon, lat = float(match.group(1)), float(match.group(2))
            if lat != 0.0 or lon != 0.0:
                return lat, lon
        return None

    coord_groups = re.findall(r"\(([^()]+)\)", txt)
    best_pts: list[tuple[float, float]] = []
    for grp in coord_groups:
        pts: list[tuple[float, float]] = []
        for token in grp.split(","):
            parts = token.strip().split()
            if len(parts) >= 2:
                try:
                    lon, lat = float(parts[0]), float(parts[1])
                except ValueError:
                    continue
                if lat != 0.0 or lon != 0.0:
                    pts.append((lat, lon))
        if len(pts) > len(best_pts):
            best_pts = pts

    if not best_pts:
        return None
    return best_pts[len(best_pts) // 2]


def _format_cartociudad_label(item: dict[str, Any]) -> tuple[str, str]:
    address = " ".join(str(item.get("address") or "").strip().split())
    tip_via = " ".join(str(item.get("tip_via") or "").strip().split())
    portal = item.get("portalNumber")
    muni_raw = " ".join(str(item.get("muni") or "").strip().split())
    muni_name = normalize_municipality_name(muni_raw) if muni_raw else "Madrid"

    clean_addr = re.sub(r",\s*[^,]+$", "", address).strip() if "," in address else address
    if tip_via and tip_via.lower() not in clean_addr.lower():
        clean_addr = f"{tip_via.title()} {clean_addr}"
    if portal is not None and str(portal) not in clean_addr:
        clean_addr = f"{clean_addr} {portal}"

    # Normaliza mayúsculas tipo "PASEO DELICIAS 45" -> "Paseo Delicias 45"
    if clean_addr.isupper():
        clean_addr = clean_addr.title()

    postal = str(item.get("postalCode") or "").strip()
    first_cp = postal.split()[0] if postal else ""
    subtitle = f"{muni_name} ({first_cp})" if first_cp else muni_name
    return clean_addr or f"Dirección en {muni_name}", subtitle


class MadridGeocodingService:
    """Resuelve direcciones, calles y clics en mapa hacia cualquier municipio de la Comunidad de Madrid."""

    def __init__(
        self,
        settings: Settings,
        predictor: TabularPricePredictor,
        geo_dir: Path | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.settings = settings
        self.predictor = predictor
        self.geo_dir = Path(geo_dir or settings.geo_dir)
        self._transport = transport
        self.districts: list[GeoPolygonFeature] = []
        self.barrios: list[GeoPolygonFeature] = []
        self.municipios: list[GeoPolygonFeature] = []
        self._district_meta: dict[str, dict[str, Any]] = {}
        self._micro_meta: dict[tuple[str, str], dict[str, Any]] = {}
        self._muni_meta: dict[str, dict[str, Any]] = {}
        self._zone_index: list[dict[str, Any]] = []
        self._load_assets()

    def _load_assets(self) -> None:
        districts_path = self.geo_dir / "madrid_districts.geojson"
        barrios_path = self.geo_dir / "madrid_barrios.geojson"
        municipios_path = self.geo_dir / "madrid_municipios.geojson"

        if districts_path.exists():
            raw_d = json.loads(districts_path.read_text(encoding="utf-8"))
            for feat in raw_d.get("features", []):
                p = feat["properties"]
                geom = feat["geometry"]
                self.districts.append(
                    GeoPolygonFeature(
                        distrito=p["distrito"],
                        barrio_oficial=None,
                        micro_barrio=None,
                        centroid=(float(p["centroid"][0]), float(p["centroid"][1])),
                        bbox=tuple(float(v) for v in p["bbox"]),  # type: ignore[arg-type]
                        geometry_type=geom["type"],
                        coordinates=geom["coordinates"],
                    )
                )

        if barrios_path.exists():
            raw_b = json.loads(barrios_path.read_text(encoding="utf-8"))
            for feat in raw_b.get("features", []):
                p = feat["properties"]
                geom = feat["geometry"]
                self.barrios.append(
                    GeoPolygonFeature(
                        distrito=p["distrito"],
                        barrio_oficial=p.get("barrio_oficial"),
                        micro_barrio=p.get("micro_barrio"),
                        centroid=(float(p["centroid"][0]), float(p["centroid"][1])),
                        bbox=tuple(float(v) for v in p["bbox"]),  # type: ignore[arg-type]
                        geometry_type=geom["type"],
                        coordinates=geom["coordinates"],
                    )
                )

        if municipios_path.exists():
            raw_m = json.loads(municipios_path.read_text(encoding="utf-8"))
            for feat in raw_m.get("features", []):
                p = feat["properties"]
                geom = feat["geometry"]
                muni_name = str(p["municipio"])
                self.municipios.append(
                    GeoPolygonFeature(
                        distrito=muni_name,
                        barrio_oficial=None,
                        micro_barrio=None,
                        centroid=(float(p["centroid"][0]), float(p["centroid"][1])),
                        bbox=tuple(float(v) for v in p["bbox"]),  # type: ignore[arg-type]
                        geometry_type=geom["type"],
                        coordinates=geom["coordinates"],
                        municipio=muni_name,
                        comarca=p.get("comarca"),
                        confianza=p.get("confianza"),
                        mediana_m2=int(p["mediana_m2"]) if p.get("mediana_m2") else None,
                    )
                )

        self._rebuild_zone_index()

    def _rebuild_zone_index(self) -> None:
        """Construye índice rápido sobre 179 municipios, 21 distritos y 131 barrios."""
        self._district_meta.clear()
        self._micro_meta.clear()
        self._muni_meta.clear()
        self._zone_index.clear()

        for dist_entry in self.predictor.get_available_districts():
            dist_name = dist_entry["nombre"]
            self._district_meta[dist_name] = dist_entry
            for mb in dist_entry.get("barrios", []):
                self._micro_meta[(dist_name, mb["nombre"])] = mb

        for muni_entry in self.predictor.get_available_municipalities():
            self._muni_meta[muni_entry["nombre"]] = muni_entry

        official_by_norm: dict[tuple[str, str], GeoPolygonFeature] = {}
        micro_centroids: dict[tuple[str, str], tuple[float, float]] = {}
        for bf in self.barrios:
            if bf.barrio_oficial:
                official_by_norm[(bf.distrito, _norm_text(bf.barrio_oficial))] = bf
            if bf.micro_barrio:
                micro_centroids.setdefault((bf.distrito, bf.micro_barrio), bf.centroid)

        district_centroids = {df.distrito: df.centroid for df in self.districts}
        seen_keys: set[tuple[str, str, str]] = set()

        # 1. 126 micro-barrios del modelo (incluidos PAUs como Las Tablas / Sanchinarro)
        for (dist_name, micro_name), mb in self._micro_meta.items():
            centroid = micro_centroids.get((dist_name, micro_name))
            if centroid is None:
                alias_official = PAU_TO_OFFICIAL_BARRIO.get((dist_name, micro_name))
                if alias_official:
                    bf = official_by_norm.get((dist_name, _norm_text(alias_official)))
                    if bf:
                        centroid = bf.centroid
            if centroid is None:
                centroid = district_centroids.get(dist_name, (40.4168, -3.7038))

            key = ("barrio", dist_name, micro_name)
            seen_keys.add(key)
            self._zone_index.append(
                {
                    "kind": "barrio",
                    "label": f"{micro_name} ({dist_name})",
                    "subtitle": f"Barrio de {dist_name} · ~{mb['mediana_m2']:,} €/m²".replace(",", "."),
                    "distrito": dist_name,
                    "municipio": "Madrid",
                    "comarca": "Madrid capital",
                    "confianza": "alta",
                    "micro_barrio": micro_name,
                    "barrio_oficial": micro_name,
                    "mediana_m2": mb["mediana_m2"],
                    "muestras": mb.get("muestras", 0),
                    "lat": centroid[0],
                    "lon": centroid[1],
                    "_search_key": _norm_text(micro_name),
                    "_full_key": _norm_text(f"{micro_name} {dist_name}"),
                }
            )

        # 2. Barrios oficiales adicionales (ej. San Blas-Canillejas, Atocha, Aeropuerto, El Goloso)
        for bf in self.barrios:
            if not bf.barrio_oficial:
                continue
            micro_name = bf.micro_barrio
            if micro_name and (bf.distrito, micro_name) in self._micro_meta:
                if _norm_text(bf.barrio_oficial) == _norm_text(micro_name):
                    continue
            dist_mediana = self._district_meta.get(bf.distrito, {}).get(
                "mediana_m2", MADRID_DISTRICTS.get(bf.distrito, 0)
            )
            mb_info = self._micro_meta.get((bf.distrito, micro_name or ""), {})
            mediana = mb_info.get("mediana_m2", dist_mediana)
            muestras = mb_info.get("muestras", 0)
            dedup = ("barrio", bf.distrito, bf.barrio_oficial)
            if dedup in seen_keys:
                continue
            seen_keys.add(dedup)
            self._zone_index.append(
                {
                    "kind": "barrio",
                    "label": f"{bf.barrio_oficial} ({bf.distrito})",
                    "subtitle": f"Barrio de {bf.distrito} · ~{mediana:,} €/m²".replace(",", "."),
                    "distrito": bf.distrito,
                    "municipio": "Madrid",
                    "comarca": "Madrid capital",
                    "confianza": "alta" if bf.distrito in self._district_meta else "media",
                    "micro_barrio": micro_name,
                    "barrio_oficial": bf.barrio_oficial,
                    "mediana_m2": mediana,
                    "muestras": muestras,
                    "lat": bf.centroid[0],
                    "lon": bf.centroid[1],
                    "_search_key": _norm_text(bf.barrio_oficial),
                    "_full_key": _norm_text(f"{bf.barrio_oficial} {bf.distrito}"),
                }
            )

        # 3. Los 21 distritos oficiales de Madrid capital
        for dist_name in sorted(set(MADRID_DISTRICTS.keys()) | set(self._district_meta.keys())):
            mediana = self._district_meta.get(dist_name, {}).get(
                "mediana_m2", MADRID_DISTRICTS.get(dist_name, 0)
            )
            centroid = district_centroids.get(dist_name, (40.4168, -3.7038))
            self._zone_index.append(
                {
                    "kind": "distrito",
                    "label": f"Distrito {dist_name}",
                    "subtitle": f"Madrid capital · ~{mediana:,} €/m²".replace(",", "."),
                    "distrito": dist_name,
                    "municipio": "Madrid",
                    "comarca": "Madrid capital",
                    "confianza": "alta" if dist_name in self._district_meta else "media",
                    "micro_barrio": None,
                    "barrio_oficial": None,
                    "mediana_m2": mediana,
                    "muestras": None,
                    "lat": centroid[0],
                    "lon": centroid[1],
                    "_search_key": _norm_text(dist_name),
                    "_full_key": _norm_text(f"distrito {dist_name}"),
                }
            )

        # 4. Los 178 municipios restantes de la Comunidad de Madrid (+ Madrid capital)
        for mf in self.municipios:
            muni_name = mf.municipio
            if muni_name == "Madrid":
                continue
            mediana = mf.mediana_m2 or self._muni_meta.get(muni_name, {}).get("mediana_m2", 2400)
            comarca = mf.comarca or "Comunidad de Madrid"
            confianza = mf.confianza or "orientativa"
            self._zone_index.append(
                {
                    "kind": "municipio",
                    "label": muni_name,
                    "subtitle": f"{comarca} · ~{mediana:,} €/m²".replace(",", "."),
                    "distrito": muni_name,
                    "municipio": muni_name,
                    "comarca": comarca,
                    "confianza": confianza,
                    "micro_barrio": None,
                    "barrio_oficial": None,
                    "mediana_m2": mediana,
                    "muestras": None,
                    "lat": mf.centroid[0],
                    "lon": mf.centroid[1],
                    "_search_key": _norm_text(muni_name),
                    "_full_key": _norm_text(f"{muni_name} {comarca}"),
                }
            )

    def _enrich_location(
        self,
        distrito: str,
        micro_barrio: str | None,
        barrio_oficial: str | None,
        lat: float,
        lon: float,
        municipio: str = "Madrid",
        comarca: str | None = None,
        confianza: str | None = None,
        muni_mediana_m2: int | None = None,
    ) -> dict[str, Any]:
        canon_muni = normalize_municipality_name(municipio)
        if canon_muni != "Madrid":
            meta_muni = self._muni_meta.get(canon_muni, {})
            mediana_val = muni_mediana_m2 or meta_muni.get("mediana_m2")
            return {
                "in_coverage": True,
                "municipio": canon_muni,
                "distrito": canon_muni,
                "micro_barrio": None,
                "barrio_oficial": None,
                "comarca": comarca or meta_muni.get("comarca") or "Comunidad de Madrid",
                "confianza": confianza or meta_muni.get("confianza") or "orientativa",
                "mediana_m2": mediana_val,
                "distrito_mediana_m2": mediana_val,
                "muestras": None,
                "lat": round(float(lat), 6),
                "lon": round(float(lon), 6),
            }

        canonical = normalize_district_name(distrito)
        dist_mediana = self._district_meta.get(canonical, {}).get(
            "mediana_m2", MADRID_DISTRICTS.get(canonical)
        )
        muestras: int | None = None
        mediana_m2 = dist_mediana
        if micro_barrio and (canonical, micro_barrio) in self._micro_meta:
            mb = self._micro_meta[(canonical, micro_barrio)]
            mediana_m2 = mb["mediana_m2"]
            muestras = mb.get("muestras")
        elif micro_barrio:
            resolved = self.predictor.get_district_median_m2(canonical, micro_barrio)
            if resolved is not None:
                mediana_m2 = resolved

        return {
            "in_coverage": True,
            "municipio": "Madrid",
            "distrito": canonical,
            "micro_barrio": micro_barrio,
            "barrio_oficial": barrio_oficial,
            "comarca": "Madrid capital",
            "confianza": "alta" if canonical in self._district_meta else "media",
            "mediana_m2": mediana_m2,
            "distrito_mediana_m2": dist_mediana,
            "muestras": muestras,
            "lat": round(float(lat), 6),
            "lon": round(float(lon), 6),
        }

    def locate_point(self, lat: float, lon: float) -> dict[str, Any]:
        """Determina municipio y (en la capital) distrito/barrio oficial para ``(lat, lon)``."""
        for feat in self.barrios:
            if _point_in_feature(lat, lon, feat):
                return self._enrich_location(
                    distrito=feat.distrito,
                    micro_barrio=feat.micro_barrio,
                    barrio_oficial=feat.barrio_oficial,
                    lat=lat,
                    lon=lon,
                    municipio="Madrid",
                )

        for feat in self.districts:
            if _point_in_feature(lat, lon, feat):
                return self._enrich_location(
                    distrito=feat.distrito,
                    micro_barrio=None,
                    barrio_oficial=None,
                    lat=lat,
                    lon=lon,
                    municipio="Madrid",
                )

        for feat in self.municipios:
            if feat.municipio != "Madrid" and _point_in_feature(lat, lon, feat):
                return self._enrich_location(
                    distrito=feat.municipio,
                    micro_barrio=None,
                    barrio_oficial=None,
                    lat=lat,
                    lon=lon,
                    municipio=feat.municipio,
                    comarca=feat.comarca,
                    confianza=feat.confianza,
                    muni_mediana_m2=feat.mediana_m2,
                )

        # Margen de tolerancia (~500 m) por simplificación de bordes
        nearest_feat: GeoPolygonFeature | None = None
        best_dist = float("inf")
        for feat in self.barrios + self.municipios:
            d = math.hypot(lat - feat.centroid[0], lon - feat.centroid[1])
            if d < best_dist:
                best_dist = d
                nearest_feat = feat

        if nearest_feat is not None and best_dist <= 0.005:
            return self._enrich_location(
                distrito=nearest_feat.distrito,
                micro_barrio=nearest_feat.micro_barrio,
                barrio_oficial=nearest_feat.barrio_oficial,
                lat=lat,
                lon=lon,
                municipio=nearest_feat.municipio,
                comarca=nearest_feat.comarca,
                confianza=nearest_feat.confianza,
                muni_mediana_m2=nearest_feat.mediana_m2,
            )

        return {
            "in_coverage": False,
            "detail": "La ubicación seleccionada está fuera de la Comunidad de Madrid.",
            "lat": round(float(lat), 6),
            "lon": round(float(lon), 6),
        }

    def search_local_zones(self, query: str, limit: int = 4) -> list[dict[str, Any]]:
        """Busca municipios, barrios, PAUs y distritos de la Comunidad de Madrid."""
        norm_q = _norm_text(query)
        if len(norm_q) < 2:
            return []

        scored: list[tuple[int, dict[str, Any]]] = []
        for item in self._zone_index:
            s_key = item["_search_key"]
            f_key = item["_full_key"]
            if s_key == norm_q:
                rank = 0
            elif s_key.startswith(norm_q):
                rank = 1
            elif norm_q in s_key:
                rank = 2
            elif norm_q in f_key:
                rank = 3
            else:
                continue

            if item["kind"] == "municipio":
                kind_order = 0
            elif item["kind"] == "barrio":
                kind_order = 1
            else:
                kind_order = 2

            scored.append((rank * 10 + kind_order, item))

        scored.sort(key=lambda pair: (pair[0], pair[1]["label"]))
        results: list[dict[str, Any]] = []
        for _, item in scored[:limit]:
            results.append({k: v for k, v in item.items() if not k.startswith("_")})
        return results

    def parse_cartociudad_candidates(
        self, raw_items: list[dict[str, Any]], limit: int = 6
    ) -> list[dict[str, Any]]:
        """Filtra y enriquece candidatos crudos de CartoCiudad restringidos a la Comunidad de Madrid."""
        preferred_types = {"portal", "callejero"}
        fallback_types = {"toponimo"}

        filtered: list[dict[str, Any]] = []
        seen_labels: set[str] = set()

        for allowed_types in (preferred_types, fallback_types):
            for item in raw_items:
                muni_code = str(item.get("muniCode") or "").strip()
                prov_code = str(item.get("provinceCode") or "").strip()
                prov_name = _norm_text(item.get("province") or "")
                muni_name = _norm_text(item.get("muni") or "")
                in_madrid_region = (
                    muni_code.startswith("28")
                    or prov_code == "28"
                    or prov_name == "madrid"
                    or muni_name == "madrid"
                )
                if not in_madrid_region:
                    continue

                item_type = str(item.get("type") or "").strip().lower()
                if item_type not in allowed_types:
                    continue

                label, subtitle = _format_cartociudad_label(item)
                norm_lbl = _norm_text(f"{label} {muni_name}")
                if norm_lbl in seen_labels:
                    continue
                seen_labels.add(norm_lbl)

                lat = float(item.get("lat") or 0.0)
                lng = float(item.get("lng") or 0.0)
                has_coords = (lat != 0.0 or lng != 0.0) and abs(lat) <= 90 and abs(lng) <= 180

                entry: dict[str, Any] = {
                    "kind": "portal" if item_type == "portal" else "street",
                    "source": "cartociudad",
                    "label": label,
                    "subtitle": subtitle,
                    "cartociudad_id": str(item.get("id") or ""),
                    "cartociudad_type": item_type,
                    "postal_code": str(item.get("postalCode") or "").strip() or None,
                    "lat": round(lat, 6) if has_coords else None,
                    "lon": round(lng, 6) if has_coords else None,
                    "municipio": normalize_municipality_name(item.get("muni") or "Madrid"),
                    "distrito": None,
                    "micro_barrio": None,
                    "barrio_oficial": None,
                    "comarca": None,
                    "confianza": None,
                    "mediana_m2": None,
                }

                if has_coords:
                    loc = self.locate_point(lat, lng)
                    if not loc.get("in_coverage"):
                        continue
                    entry.update(
                        {
                            "municipio": loc["municipio"],
                            "distrito": loc["distrito"],
                            "micro_barrio": loc["micro_barrio"],
                            "barrio_oficial": loc["barrio_oficial"],
                            "comarca": loc.get("comarca"),
                            "confianza": loc.get("confianza"),
                            "mediana_m2": loc["mediana_m2"],
                        }
                    )
                    if loc["municipio"] == "Madrid":
                        zone_txt = loc["micro_barrio"] or loc["barrio_oficial"] or loc["distrito"]
                        context_txt = f"{zone_txt} · {loc['distrito']}"
                    else:
                        context_txt = f"{loc['municipio']} · {loc.get('comarca') or 'Comunidad de Madrid'}"
                    if loc.get("mediana_m2"):
                        entry["subtitle"] = (
                            f"{context_txt} · ~{loc['mediana_m2']:,} €/m²".replace(",", ".")
                        )
                    else:
                        entry["subtitle"] = context_txt

                filtered.append(entry)
                if len(filtered) >= limit:
                    return filtered

        return filtered

    def parse_nominatim_results(
        self, raw_items: list[dict[str, Any]], limit: int = 5
    ) -> list[dict[str, Any]]:
        """Convierte resultados de Nominatim en sugerencias geolocalizadas de Madrid."""
        results: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in raw_items:
            try:
                lat = float(item["lat"])
                lon = float(item["lon"])
            except (KeyError, TypeError, ValueError):
                continue

            loc = self.locate_point(lat, lon)
            if not loc.get("in_coverage"):
                continue

            addr = item.get("address") or {}
            road = addr.get("road") or addr.get("pedestrian") or ""
            house = addr.get("house_number") or ""
            if road and house:
                label = f"{road} {house}"
            elif road:
                label = road
            else:
                label = str(item.get("display_name", "")).split(",")[0].strip()

            norm_lbl = _norm_text(label)
            if not norm_lbl or norm_lbl in seen:
                continue
            seen.add(norm_lbl)

            if loc["municipio"] == "Madrid":
                zone_txt = loc["micro_barrio"] or loc["barrio_oficial"] or loc["distrito"]
                context_txt = f"{zone_txt} · {loc['distrito']}"
            else:
                context_txt = f"{loc['municipio']} · {loc.get('comarca') or 'Comunidad de Madrid'}"
            mediana = loc.get("mediana_m2")
            subtitle = (
                f"{context_txt} · ~{mediana:,} €/m²".replace(",", ".")
                if mediana
                else context_txt
            )
            results.append(
                {
                    "kind": "portal" if house else "street",
                    "source": "nominatim",
                    "label": label,
                    "subtitle": subtitle,
                    "cartociudad_id": None,
                    "cartociudad_type": None,
                    "postal_code": addr.get("postcode"),
                    "lat": loc["lat"],
                    "lon": loc["lon"],
                    "municipio": loc["municipio"],
                    "distrito": loc["distrito"],
                    "micro_barrio": loc["micro_barrio"],
                    "barrio_oficial": loc["barrio_oficial"],
                    "comarca": loc.get("comarca"),
                    "confianza": loc.get("confianza"),
                    "mediana_m2": mediana,
                }
            )
            if len(results) >= limit:
                break
        return results

    def resolve_cartociudad_payload(
        self, payload: dict[str, Any], fallback_label: str = ""
    ) -> dict[str, Any]:
        """Resuelve un JSON de `/find` de CartoCiudad a distrito/barrio mediante PIP."""
        lat = float(payload.get("lat") or 0.0)
        lng = float(payload.get("lng") or 0.0)
        if lat == 0.0 and lng == 0.0:
            midpoint = parse_wkt_midpoint(payload.get("geom"))
            if midpoint is None:
                raise ValueError("CartoCiudad no devolvió coordenadas para esa dirección.")
            lat, lng = midpoint

        loc = self.locate_point(lat, lng)
        if not loc.get("in_coverage"):
            raise ValueError(loc.get("detail") or "Ubicación fuera de la Comunidad de Madrid.")

        label, _ = _format_cartociudad_label(payload)
        return {
            **loc,
            "address": fallback_label or label,
            "postal_code": str(payload.get("postalCode") or "").strip() or None,
        }

    def _make_http_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=self.settings.geocoder_timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": "CalCasa/1.0 (https://calcasa.onrender.com)"},
            transport=self._transport,
        )

    async def search_addresses(self, query: str, limit: int = 6) -> list[dict[str, Any]]:
        """Combina búsqueda instantánea de zonas con CartoCiudad y respaldo Nominatim."""
        clean_q = " ".join(query.strip().split())
        if len(clean_q) < 2:
            return []

        has_digits = any(ch.isdigit() for ch in clean_q)
        local_hits = self.search_local_zones(clean_q, limit=3)

        cc_query = clean_q
        street_hits: list[dict[str, Any]] = []
        try:
            async with self._make_http_client() as client:
                res = await client.get(
                    f"{CARTOCIUDAD_BASE_URL}/candidates",
                    params={"q": cc_query, "limit": 15},
                )
                if res.status_code == 200 and isinstance(res.json(), list):
                    street_hits = self.parse_cartociudad_candidates(res.json(), limit=limit)
        except Exception:
            street_hits = []

        # Respaldo silencioso a Nominatim si CartoCiudad no devolvió portales/vías útiles
        if not any(h["kind"] in ("portal", "street") for h in street_hits) and (
            has_digits or not local_hits
        ):
            nom_query = clean_q if "madrid" in _norm_text(clean_q) else f"{clean_q}, Comunidad de Madrid"
            try:
                async with self._make_http_client() as client:
                    nom_res = await client.get(
                        NOMINATIM_SEARCH_URL,
                        params={
                            "q": nom_query,
                            "format": "jsonv2",
                            "addressdetails": 1,
                            "limit": 5,
                            "countrycodes": "es",
                            "viewbox": "-4.58,41.17,-3.05,39.88",
                            "bounded": 1,
                        },
                    )
                    if nom_res.status_code == 200 and isinstance(nom_res.json(), list):
                        street_hits = self.parse_nominatim_results(nom_res.json(), limit=limit)
            except Exception:
                pass

        if has_digits:
            combined = street_hits + local_hits
        else:
            exact_zones = [z for z in local_hits if _norm_text(z["label"]).startswith(_norm_text(clean_q))]
            other_zones = [z for z in local_hits if z not in exact_zones]
            combined = exact_zones + street_hits + other_zones

        deduped: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in combined:
            k = _norm_text(f"{item['kind']}:{item['label']}")
            if k in seen:
                continue
            seen.add(k)
            deduped.append(item)
            if len(deduped) >= limit:
                break
        return deduped

    async def resolve_cartociudad_candidate(
        self, cand_id: str, cand_type: str = "callejero", label: str = ""
    ) -> dict[str, Any]:
        """Obtiene la geometría de un candidato `callejero` en CartoCiudad y la ubica en Madrid."""
        clean_id = cand_id.strip()
        if not clean_id:
            raise ValueError("Identificador de dirección vacío.")

        async with self._make_http_client() as client:
            res = await client.get(
                f"{CARTOCIUDAD_BASE_URL}/find",
                params={"id": clean_id, "type": cand_type.strip() or "callejero"},
            )
            res.raise_for_status()
            payload = res.json()

        return self.resolve_cartociudad_payload(payload, fallback_label=label)
