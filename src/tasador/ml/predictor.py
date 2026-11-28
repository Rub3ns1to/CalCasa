"""Carga e inferencia del modelo tabular de valoración inmobiliaria."""

import gzip
import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from tasador.ml.features import (
    MADRID_DISTRICTS,
    build_feature_dataframe,
    normalize_district_name,
    normalize_micro_barrio,
)
from tasador.ml.madrid_region import (
    MUNICIPALITY_CATALOG,
    haversine_km,
    norm_key,
    normalize_municipality_name,
)
from tasador.schemas import (
    ComparableProperty,
    NeighborMunicipality,
    PropertyInput,
    TabularFactor,
)

_HYBRID_ANCHOR_DISTRICT = "Hortaleza"


class TabularPricePredictor:
    """Envuelve el pipeline XGBoost entrenado, metadatos, municipios y testigos comparables."""

    def __init__(
        self,
        model_path: Path,
        metadata_path: Path,
        comparables_path: Path | None = None,
        geo_dir: Path | None = None,
    ) -> None:
        self.model_path = Path(model_path)
        self.metadata_path = Path(metadata_path)
        self.comparables_path = (
            Path(comparables_path)
            if comparables_path is not None
            else self.model_path.parent / "comparables_index.json.gz"
        )
        self.geo_dir = (
            Path(geo_dir)
            if geo_dir is not None
            else self.model_path.parent.parent / "static" / "geo"
        )
        self._pipeline: Any = None
        self._metadata: dict[str, Any] = {}
        self._comparables_index: dict[str, Any] = {}
        self._municipalities: dict[str, dict[str, Any]] = {}
        self._muni_lookup: dict[str, str] = {}
        self._anchor_piso_m2: float | None = None
        self._anchor_chalet_m2: float | None = None

    def _load_municipalities(self) -> None:
        self._municipalities.clear()
        self._muni_lookup.clear()
        muni_path = self.geo_dir / "madrid_municipios.geojson"
        if muni_path.exists():
            raw = json.loads(muni_path.read_text(encoding="utf-8"))
            for feat in raw.get("features", []):
                p = feat.get("properties") or {}
                name = str(p.get("municipio") or "").strip()
                if not name:
                    continue
                centroid = p.get("centroid") or [40.4168, -3.7038]
                self._municipalities[name] = {
                    "nombre": name,
                    "ine_code": str(p.get("ine_code") or ""),
                    "comarca": str(p.get("comarca") or "Comunidad de Madrid"),
                    "mediana_m2": int(round(float(p.get("mediana_m2") or 2000))),
                    "confianza": str(p.get("confianza") or "orientativa"),
                    "centroid": [float(centroid[0]), float(centroid[1])],
                }
                self._muni_lookup[norm_key(name)] = name

        # Respaldo sobre el catálogo si algún entorno solo carga los modelos
        for name, (mediana, comarca, confianza) in MUNICIPALITY_CATALOG.items():
            if name not in self._municipalities:
                self._municipalities[name] = {
                    "nombre": name,
                    "ine_code": "",
                    "comarca": comarca,
                    "mediana_m2": mediana,
                    "confianza": confianza,
                    "centroid": [40.4168, -3.7038],
                }
                self._muni_lookup[norm_key(name)] = name

    def load(self) -> None:
        """Carga el modelo serializado, metadatos, catálogo municipal e índice de comparables."""
        if self.model_path.exists():
            self._pipeline = joblib.load(self.model_path)
        else:
            self._pipeline = None

        if self.metadata_path.exists():
            self._metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        else:
            self._metadata = {}

        if self.comparables_path.exists():
            with gzip.open(self.comparables_path, "rt", encoding="utf-8") as gz_file:
                self._comparables_index = json.load(gz_file)
        else:
            self._comparables_index = {}

        self._load_municipalities()
        self._calibrate_hybrid_anchors()

    def _calibrate_hybrid_anchors(self) -> None:
        """Calcula el €/m² real del distrito ancla para piso y chalet estándar."""
        if self._pipeline is None:
            self._anchor_piso_m2 = None
            self._anchor_chalet_m2 = None
            return

        anchor_rows = [
            {
                "municipio": "Madrid",
                "barrio": _HYBRID_ANCHOR_DISTRICT,
                "micro_barrio": None,
                "tipo_vivienda": "Piso",
                "metros_cuadrados": 90.0,
                "habitaciones": 3,
                "banos": 2,
                "planta": 2,
                "ascensor": True,
                "exterior": True,
                "terraza": False,
                "garaje": False,
                "aire_acondicionado": False,
                "trastero": False,
                "urbanizacion": False,
                "piscina": False,
                "metros_parcela": 0.0,
                "necesita_reforma": False,
                "obra_nueva": False,
            },
            {
                "municipio": "Madrid",
                "barrio": _HYBRID_ANCHOR_DISTRICT,
                "micro_barrio": None,
                "tipo_vivienda": "Casa o chalet",
                "metros_cuadrados": 160.0,
                "habitaciones": 4,
                "banos": 2,
                "planta": 0,
                "ascensor": False,
                "exterior": True,
                "terraza": False,
                "garaje": False,
                "aire_acondicionado": False,
                "trastero": False,
                "urbanizacion": False,
                "piscina": False,
                "metros_parcela": 0.0,
                "necesita_reforma": False,
                "obra_nueva": False,
            },
        ]
        preds = self._pipeline.predict(build_feature_dataframe(pd.DataFrame(anchor_rows)))
        factor = self.market_update_factor
        self._anchor_piso_m2 = max((float(preds[0]) * factor) / 90.0, 500.0)
        self._anchor_chalet_m2 = max((float(preds[1]) * factor) / 160.0, 500.0)

    @property
    def is_loaded(self) -> bool:
        """Indica si el pipeline tabular está listo para realizar predicciones."""
        return self._pipeline is not None

    @property
    def market_update_factor(self) -> float:
        """Factor de actualización temporal aplicado sobre la predicción base."""
        return float(self._metadata.get("market_update_factor", 1.0))

    def get_metadata(self) -> dict[str, Any]:
        """Devuelve una copia de los metadatos del modelo tabular."""
        return dict(self._metadata)

    def _resolve_municipality_info(self, municipio: str) -> dict[str, Any]:
        canon = normalize_municipality_name(municipio)
        if canon in self._municipalities:
            return self._municipalities[canon]
        mapped = self._muni_lookup.get(norm_key(canon))
        if mapped and mapped in self._municipalities:
            return self._municipalities[mapped]
        return {
            "nombre": canon,
            "ine_code": "",
            "comarca": "Comunidad de Madrid",
            "mediana_m2": 2400,
            "confianza": "orientativa",
            "centroid": [40.4168, -3.7038],
        }

    def get_available_municipalities(self) -> list[dict[str, Any]]:
        """Lista los 179 municipios ordenados alfabéticamente con su referencia €/m²."""
        return sorted(self._municipalities.values(), key=lambda item: item["nombre"])

    def get_district_median_m2(
        self,
        barrio: str,
        micro_barrio: str | None = None,
        municipio: str = "Madrid",
    ) -> int | None:
        """Devuelve la mediana de €/m² del micro-barrio, distrito o municipio."""
        if normalize_municipality_name(municipio) != "Madrid":
            return int(self._resolve_municipality_info(municipio)["mediana_m2"])

        canonical = normalize_district_name(barrio)
        if micro_barrio:
            clean_micro = normalize_micro_barrio(micro_barrio)
            neighborhoods = self._metadata.get("neighborhoods_by_district", {}).get(canonical, [])
            for item in neighborhoods:
                if item.get("nombre", "").lower() == clean_micro.lower():
                    return int(round(float(item["mediana_m2"])))

        medians = self._metadata.get("district_median_m2", {})
        if canonical in medians:
            return int(round(float(medians[canonical])))
        if canonical in MADRID_DISTRICTS:
            base_val = float(MADRID_DISTRICTS[canonical])
            return int(round(base_val * (self.market_update_factor / 1.35)))
        return None

    def get_zone_context(self, prop: PropertyInput) -> dict[str, Any]:
        """Determina si aplica XGBoost directo o transferencia híbrida municipal."""
        medape_pct = self._metadata.get("metrics", {}).get("test_medape_pct")
        direct_band = (
            0.06
            if medape_pct is None
            else max(0.045, min(0.085, float(medape_pct) / 100.0))
        )

        canon_muni = normalize_municipality_name(prop.municipio)
        medians = self._metadata.get("district_median_m2", {})
        fallback_anchor = float(medians.get(_HYBRID_ANCHOR_DISTRICT, 5757))
        if prop.tipo_vivienda == "Casa o chalet":
            anchor_mediana = self._anchor_chalet_m2 or fallback_anchor
        else:
            anchor_mediana = self._anchor_piso_m2 or fallback_anchor

        if canon_muni == "Madrid":
            canon_dist = normalize_district_name(prop.barrio)
            if canon_dist in medians:
                ref_m2 = self.get_district_median_m2(canon_dist, prop.micro_barrio, "Madrid")
                return {
                    "direct_ml": True,
                    "anchor_dist": canon_dist,
                    "anchor_mediana_m2": anchor_mediana,
                    "ref_m2": float(ref_m2 or medians[canon_dist]),
                    "comarca": "Madrid capital",
                    "nivel_confianza": "alta",
                    "modo_estimacion": "modelo_directo",
                    "uncertainty_band": round(direct_band, 4),
                    "nota_cobertura": None,
                }

            ref_m2 = float(self.get_district_median_m2(canon_dist, None, "Madrid") or 3950)
            return {
                "direct_ml": False,
                "anchor_dist": _HYBRID_ANCHOR_DISTRICT,
                "anchor_mediana_m2": anchor_mediana,
                "ref_m2": ref_m2,
                "comarca": "Madrid capital",
                "nivel_confianza": "media",
                "modo_estimacion": "hibrido_municipal",
                "uncertainty_band": 0.10,
                "nota_cobertura": (
                    f"Estimación híbrida para {canon_dist} ({int(round(ref_m2)):,} €/m²): "
                    f"calibrada con el modelo estructural XGBoost y la auditoría visual IA."
                ).replace(",", "."),
            }

        info = self._resolve_municipality_info(canon_muni)
        ref_m2 = float(info["mediana_m2"])
        confianza = str(info.get("confianza") or "orientativa")
        if confianza not in ("alta", "media", "orientativa"):
            confianza = "orientativa"
        comarca = str(info.get("comarca") or "Comunidad de Madrid")
        muni_label = str(info["nombre"])

        if confianza == "media":
            nota = (
                f"Estimación híbrida para {muni_label} ({comarca}): referencia municipal "
                f"({int(round(ref_m2)):,} €/m²) ajustada con la estructura aprendida por XGBoost y la auditoría visual IA."
            ).replace(",", ".")
            band = 0.10
        else:
            nota = (
                f"Estimación orientativa para {muni_label} ({comarca}): municipio de menor volumen "
                f"calibrado con referencia municipal/comarcal ({int(round(ref_m2)):,} €/m²), ajuste estructural XGBoost y auditoría visual IA."
            ).replace(",", ".")
            band = 0.125

        return {
            "direct_ml": False,
            "anchor_dist": _HYBRID_ANCHOR_DISTRICT,
            "anchor_mediana_m2": anchor_mediana,
            "ref_m2": ref_m2,
            "comarca": comarca,
            "nivel_confianza": confianza,
            "modo_estimacion": "hibrido_municipal",
            "uncertainty_band": band,
            "nota_cobertura": nota,
        }

    def get_available_districts(self) -> list[dict[str, Any]]:
        """Lista distritos ordenados alfabéticamente con su mediana €/m² y barrios."""
        medians = self._metadata.get("district_median_m2", {})
        neighborhoods_map = self._metadata.get("neighborhoods_by_district", {})
        district_names = sorted(set(MADRID_DISTRICTS.keys()) | set(medians.keys()))
        return [
            {
                "nombre": name,
                "mediana_m2": int(round(float(self.get_district_median_m2(name) or 0))),
                "barrios": neighborhoods_map.get(name, []),
            }
            for name in district_names
        ]

    @staticmethod
    def _to_row_dict(prop: PropertyInput, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        row = prop.model_dump()
        # Baseline en estado estándar para no duplicar el ajuste visual de reforma
        row["necesita_reforma"] = False
        row["obra_nueva"] = False
        if overrides:
            row.update(overrides)
        return row

    def predict_base_price(self, prop: PropertyInput) -> tuple[float, float]:
        """Predice el precio base (EUR) y la banda de incertidumbre relativa."""
        if not self.is_loaded:
            raise RuntimeError(
                f"El modelo tabular no está cargado. Ejecuta 'python scripts/train_model.py' "
                f"para generar {self.model_path}."
            )

        ctx = self.get_zone_context(prop)
        if ctx["direct_ml"]:
            raw_df = pd.DataFrame([self._to_row_dict(prop)])
            features_df = build_feature_dataframe(raw_df)
            raw_predicted = float(self._pipeline.predict(features_df)[0])
            predicted_price = max(raw_predicted * self.market_update_factor, 25000.0)
            return predicted_price, float(ctx["uncertainty_band"])

        anchor_overrides = {"barrio": ctx["anchor_dist"], "micro_barrio": None}
        raw_df = pd.DataFrame([self._to_row_dict(prop, anchor_overrides)])
        features_df = build_feature_dataframe(raw_df)
        anchor_raw = float(self._pipeline.predict(features_df)[0])
        scale = float(ctx["ref_m2"]) / max(float(ctx["anchor_mediana_m2"]), 1.0)
        predicted_price = max(anchor_raw * self.market_update_factor * scale, 25000.0)
        return predicted_price, float(ctx["uncertainty_band"])

    def explain_base_price(self, prop: PropertyInput, base_price: float) -> list[TabularFactor]:
        """Estima la contribución local de cada característica clave por contrafactuales."""
        if not self.is_loaded:
            return []

        ctx = self.get_zone_context(prop)
        is_direct = bool(ctx["direct_ml"])
        base_overrides: dict[str, Any] = (
            {} if is_direct else {"barrio": ctx["anchor_dist"], "micro_barrio": None}
        )
        scale = 1.0 if is_direct else float(ctx["ref_m2"]) / max(float(ctx["anchor_mediana_m2"]), 1.0)

        is_chalet = prop.tipo_vivienda == "Casa o chalet"
        scenarios: list[tuple[str, dict[str, Any], bool]] = []
        if is_direct and prop.micro_barrio:
            scenarios.append((f"Barrio {prop.micro_barrio}", {"micro_barrio": None}, False))
        if prop.tipo_vivienda != "Piso" and not (not is_direct and is_chalet):
            scenarios.append((f"Tipología: {prop.tipo_vivienda}", {"tipo_vivienda": "Piso"}, False))

        if not is_chalet:
            scenarios.append(
                (
                    "Vivienda exterior" if prop.exterior else "Orientación interior",
                    {"exterior": not prop.exterior},
                    not prop.exterior,
                )
            )
        if prop.planta >= 2 and not is_chalet:
            scenarios.append(
                (
                    "Con ascensor" if prop.ascensor else f"Sin ascensor (planta {prop.planta})",
                    {"ascensor": not prop.ascensor},
                    not prop.ascensor,
                )
            )
        if is_chalet and prop.metros_parcela > 0:
            scenarios.append(
                (
                    f"Parcela ({int(round(prop.metros_parcela))} m²)",
                    {"metros_parcela": 0.0},
                    False,
                )
            )
        if prop.urbanizacion and prop.piscina:
            scenarios.append(
                (
                    "Urbanización con piscina",
                    {"urbanizacion": False, "piscina": False},
                    False,
                )
            )
        elif prop.urbanizacion:
            scenarios.append(("Urbanización", {"urbanizacion": False}, False))
        elif prop.piscina:
            scenarios.append(
                (
                    "Piscina privada" if is_chalet else "Piscina",
                    {"piscina": False},
                    False,
                )
            )
        if prop.terraza:
            scenarios.append(("Terraza", {"terraza": False}, False))
        if prop.garaje:
            scenarios.append(("Plaza de garaje", {"garaje": False}, False))
        if prop.aire_acondicionado:
            scenarios.append(("Aire acondicionado", {"aire_acondicionado": False}, False))
        if prop.trastero:
            scenarios.append(("Trastero", {"trastero": False}, False))

        if not scenarios:
            return []

        alt_rows = [self._to_row_dict(prop, {**base_overrides, **overrides}) for _, overrides, _ in scenarios]
        alt_features = build_feature_dataframe(pd.DataFrame(alt_rows))
        alt_preds = self._pipeline.predict(alt_features)

        factors: list[TabularFactor] = []
        factor_scale = self.market_update_factor * scale
        for (label, _, is_drawback), alt_raw in zip(scenarios, alt_preds, strict=True):
            alt_price = max(float(alt_raw) * factor_scale, 25000.0)
            diff = base_price - alt_price
            impact_eur = int(round(diff / 500.0) * 500)
            if abs(impact_eur) < 1500:
                continue
            if impact_eur < 0 and not is_drawback:
                continue
            if impact_eur > 0 and is_drawback:
                continue
            impact_pct = round((diff / max(alt_price, 1.0)) * 100.0, 1)
            factors.append(
                TabularFactor(
                    factor=label,
                    impacto_eur=impact_eur,
                    impacto_pct=impact_pct,
                )
            )

        factors.sort(key=lambda item: abs(item.impacto_eur), reverse=True)
        return factors[:5]

    def find_comparables(
        self,
        prop: PropertyInput,
        limit: int = 4,
        visual_score: float | None = None,
        reference_price_m2: float | None = None,
    ) -> list[ComparableProperty]:
        """Busca los ``limit`` testigos anonimizados más similares de Madrid capital."""
        if normalize_municipality_name(prop.municipio) != "Madrid":
            return []

        rows = self._comparables_index.get("rows")
        if not rows:
            return []

        districts: list[str] = self._comparables_index.get("districts", [])
        micro_barrios: list[str] = self._comparables_index.get("micro_barrios", [])
        tipos: list[str] = self._comparables_index.get("tipos", [])

        canonical_dist = normalize_district_name(prop.barrio)
        if canonical_dist not in districts:
            return []
        target_dist_idx = districts.index(canonical_dist)

        district_rows = [r for r in rows if r[0] == target_dist_idx]
        if not district_rows:
            return []

        candidates = district_rows
        if prop.micro_barrio:
            clean_micro = normalize_micro_barrio(prop.micro_barrio).lower()
            matching_micro_idxs = {
                idx for idx, name in enumerate(micro_barrios) if name.lower() == clean_micro
            }
            if matching_micro_idxs:
                micro_rows = [r for r in district_rows if r[1] in matching_micro_idxs]
                if len(micro_rows) >= limit:
                    candidates = micro_rows

        if visual_score is not None and visual_score >= 6.5:
            non_renewal = [r for r in candidates if not (len(r) >= 15 and r[10] == 1)]
            if len(non_renewal) >= limit:
                candidates = non_renewal

        if reference_price_m2 is not None and reference_price_m2 > 0:
            min_ratio = 0.75 if (visual_score is None or visual_score >= 6.0) else 0.60
            max_ratio = 1.38
            band_rows = [
                r
                for r in candidates
                if min_ratio * reference_price_m2
                <= (r[9] / max(r[3], 1))
                <= max_ratio * reference_price_m2
            ]
            if len(band_rows) >= limit:
                candidates = band_rows

        area_ref = max(prop.metros_cuadrados, 30.0)
        scored: list[tuple[float, list[int]]] = []
        for r in candidates:
            m2, hab, banos, planta, asc, ext, precio = r[3], r[4], r[5], r[6], r[7], r[8], r[9]
            tipo_idx = r[2]
            tipo_name = tipos[tipo_idx] if 0 <= tipo_idx < len(tipos) else "Piso"
            dist = (
                3.0 * abs(m2 - prop.metros_cuadrados) / area_ref
                + 0.55 * abs(hab - prop.habitaciones)
                + 0.35 * abs(banos - prop.banos)
                + (0.0 if tipo_name == prop.tipo_vivienda else 0.7)
                + (0.0 if bool(ext) == prop.exterior else 0.35)
                + (0.0 if bool(asc) == prop.ascensor else 0.4)
                + 0.06 * abs(planta - prop.planta)
            )
            if len(r) >= 15:
                necesita_reforma, obra_nueva, terraza, garaje, aire = r[10], r[11], r[12], r[13], r[14]
                dist += 0.0 if bool(terraza) == prop.terraza else 0.18
                dist += 0.0 if bool(garaje) == prop.garaje else 0.22
                dist += 0.0 if bool(aire) == prop.aire_acondicionado else 0.20
                if visual_score is not None:
                    if visual_score >= 6.5 and necesita_reforma:
                        dist += 1.8
                    elif visual_score <= 4.5:
                        if necesita_reforma:
                            dist = max(0.0, dist - 0.25)
                        elif obra_nueva:
                            dist += 0.6

            if reference_price_m2 is not None and reference_price_m2 > 0:
                comp_pm2 = precio / max(m2, 1)
                dist += 0.45 * abs(comp_pm2 - reference_price_m2) / reference_price_m2

            scored.append((dist, r))

        scored.sort(key=lambda item: item[0])

        results: list[ComparableProperty] = []
        seen_signatures: set[tuple[Any, ...]] = set()
        for dist, r in scored:
            micro_idx, tipo_idx, m2, hab, banos, planta, asc, ext, precio = (
                r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9]
            )
            micro_name = micro_barrios[micro_idx] if 0 <= micro_idx < len(micro_barrios) else None
            tipo_name = tipos[tipo_idx] if 0 <= tipo_idx < len(tipos) else "Piso"

            sig = (micro_name, tipo_name, m2, hab, banos, planta, precio)
            if sig in seen_signatures:
                continue
            seen_signatures.add(sig)

            similitud_pct = int(round(max(55.0, min(99.0, 100.0 / (1.0 + dist * 0.75)))))
            necesita_reforma_r = bool(r[10]) if len(r) >= 15 else False
            obra_nueva_r = bool(r[11]) if len(r) >= 15 else False
            if obra_nueva_r:
                estado_lbl = "Obra nueva"
            elif necesita_reforma_r:
                estado_lbl = "A reformar"
            else:
                estado_lbl = "Buen estado"

            results.append(
                ComparableProperty(
                    distrito=canonical_dist,
                    micro_barrio=micro_name,
                    tipo_vivienda=tipo_name,
                    metros_cuadrados=m2,
                    habitaciones=hab,
                    banos=banos,
                    planta=planta,
                    ascensor=bool(asc),
                    exterior=bool(ext),
                    estado=estado_lbl,
                    precio_estimado=precio,
                    precio_m2=round(precio / max(m2, 1)),
                    similitud_pct=similitud_pct,
                )
            )
            if len(results) >= limit:
                break

        return results

    def find_neighbor_municipalities(
        self,
        municipio: str,
        limit: int = 4,
    ) -> list[NeighborMunicipality]:
        """Devuelve los municipios más cercanos para contextualizar tasaciones fuera de la capital."""
        target_info = self._resolve_municipality_info(municipio)
        target_name = str(target_info["nombre"])
        if target_name == "Madrid" or not self._municipalities:
            return []

        t_lat, t_lon = float(target_info["centroid"][0]), float(target_info["centroid"][1])
        t_m2 = max(int(target_info["mediana_m2"]), 1)

        candidates: list[tuple[float, dict[str, Any]]] = []
        for other_name, other_info in self._municipalities.items():
            if other_name == target_name:
                continue
            o_lat, o_lon = float(other_info["centroid"][0]), float(other_info["centroid"][1])
            dist_km = haversine_km(t_lat, t_lon, o_lat, o_lon)
            candidates.append((dist_km, other_info))

        candidates.sort(key=lambda item: item[0])
        neighbors: list[NeighborMunicipality] = []
        for dist_km, info in candidates[:limit]:
            o_m2 = int(info["mediana_m2"])
            diff_pct = round(((o_m2 - t_m2) / t_m2) * 100.0, 1)
            neighbors.append(
                NeighborMunicipality(
                    municipio=str(info["nombre"]),
                    comarca=str(info["comarca"]),
                    mediana_m2=o_m2,
                    distancia_km=round(dist_km, 1),
                    diferencia_pct=diff_pct,
                )
            )
        return neighbors
