(() => {
  const HISTORY_STORAGE_KEY = "tasador_madrid_history_v1";
  const PHOTO_DB_NAME = "calcasa_history_photos_v1";
  const PHOTO_STORE_NAME = "photos";
  const MAX_HISTORY_ITEMS = 12;

  const state = {
    toggles: {
      ascensor: true,
      exterior: true,
      terraza: false,
      garaje: false,
      aire_acondicionado: false,
      trastero: false,
      urbanizacion: false,
      piscina: false,
    },
    photos: [], // [{ file, url }]
    lightboxIndex: -1,
    photoRestoreToken: 0,
    districtsData: new Map(), // nombre -> { mediana_m2, barrios: [...] }
    municipalitiesData: new Map(), // nombre -> { nombre, comarca, mediana_m2, confianza, centroid }
    geo: {
      municipios: null,
      districts: null,
      barrios: null,
    },
    location: {
      municipio: "Madrid",
      distrito: "",
      micro_barrio: "",
      barrio_oficial: "",
      comarca: "Madrid capital",
      confianza: "alta",
      address: "",
      lat: null,
      lon: null,
    },
    mapMode: "municipios", // "municipios" | "districts" | "barrios"
    focusedDistrict: null,
    search: {
      items: [],
      activeIdx: -1,
      timer: null,
      controller: null,
    },
    maxFiles: 20,
    maxSizeMb: 8,
    maxSizeBytes: 8 * 1024 * 1024,
    modelMeta: null,
    lastAppraisal: null,
    history: [],
    compareIds: [],
    compareActiveA: null,
    compareActiveB: null,
    serverVisionMode: "demo",
    serverVisionModel: "",
    serverEmailEnabled: false,
    serverHealthLoaded: false,
  };

  const els = {
    visionBadge: document.getElementById("vision-mode-badge"),
    openCompareModalBtn: document.getElementById("open-compare-modal-btn"),
    headerCompareLabel: document.getElementById("header-compare-label"),
    openModelModalBtn: document.getElementById("open-model-modal-btn"),
    footerModelModalBtn: document.getElementById("footer-model-modal-btn"),
    closeModelModalBtn: document.getElementById("close-model-modal-btn"),
    modelModal: document.getElementById("model-modal"),
    compareModal: document.getElementById("compare-modal"),
    compareCountPill: document.getElementById("compare-count-pill"),
    compareSwapBtn: document.getElementById("compare-swap-btn"),
    closeCompareModalBtn: document.getElementById("close-compare-modal-btn"),
    compareSelectA: document.getElementById("compare-select-a"),
    compareSelectB: document.getElementById("compare-select-b"),
    compareInsights: document.getElementById("compare-insights"),
    compareColumns: document.getElementById("compare-columns"),
    modalDatasetSubtitle: document.getElementById("modal-dataset-subtitle"),
    modalKpis: document.getElementById("modal-kpis"),
    modalBenchmarkBody: document.getElementById("modal-benchmark-body"),
    modalImportancesList: document.getElementById("modal-importances-list"),
    form: document.getElementById("appraisal-form"),
    municipio: document.getElementById("municipio"),
    barrio: document.getElementById("barrio"),
    microBarrio: document.getElementById("micro_barrio"),
    tipoVivienda: document.getElementById("tipo_vivienda"),
    addressInput: document.getElementById("address-search-input"),
    addressSpinner: document.getElementById("address-search-spinner"),
    addressClearBtn: document.getElementById("address-clear-btn"),
    addressSuggestions: document.getElementById("address-suggestions"),
    mapContainer: document.getElementById("madrid-map"),
    mapModeMunicipiosBtn: document.getElementById("map-mode-municipios"),
    mapModeDistrictsBtn: document.getElementById("map-mode-districts"),
    mapModeBarriosBtn: document.getElementById("map-mode-barrios"),
    mapResetBtn: document.getElementById("map-reset-btn"),
    selectedZoneTitle: document.getElementById("selected-zone-title"),
    selectedZonePrice: document.getElementById("selected-zone-price"),
    selectedZoneDetail: document.getElementById("selected-zone-detail"),
    useDistrictAvgBtn: document.getElementById("use-district-avg-btn"),
    metros: document.getElementById("metros_cuadrados"),
    plantaFieldWrap: document.getElementById("planta-field-wrap"),
    planta: document.getElementById("planta"),
    parcelaFieldWrap: document.getElementById("parcela-field-wrap"),
    metrosParcela: document.getElementById("metros_parcela"),
    habitaciones: document.getElementById("habitaciones"),
    banos: document.getElementById("banos"),
    togglesSectionLabel: document.getElementById("toggles-section-label"),
    piscinaToggleLabel: document.getElementById("piscina-toggle-label"),
    toggleBtns: document.querySelectorAll(".toggle-btn"),
    detallesAdicionales: document.getElementById("detalles_adicionales"),
    detallesCounter: document.getElementById("detalles-counter"),
    dropZone: document.getElementById("drop-zone"),
    photoInput: document.getElementById("photo-input"),
    photoLimitLabel: document.getElementById("photo-limit-label"),
    photoCounter: document.getElementById("photo-counter"),
    clearPhotosBtn: document.getElementById("clear-photos-btn"),
    previewGrid: document.getElementById("preview-grid"),
    historyPhotosHint: document.getElementById("history-photos-hint"),
    photoLightboxModal: document.getElementById("photo-lightbox-modal"),
    lightboxCaption: document.getElementById("lightbox-caption"),
    lightboxDeleteBtn: document.getElementById("lightbox-delete-btn"),
    closeLightboxBtn: document.getElementById("close-lightbox-btn"),
    lightboxStage: document.getElementById("lightbox-stage"),
    lightboxPrevBtn: document.getElementById("lightbox-prev-btn"),
    lightboxNextBtn: document.getElementById("lightbox-next-btn"),
    lightboxImage: document.getElementById("lightbox-image"),
    lightboxThumbs: document.getElementById("lightbox-thumbs"),
    byokPanel: document.getElementById("byok-panel"),
    byokStatusPill: document.getElementById("byok-status-pill"),
    byokHelperText: document.getElementById("byok-helper-text"),
    byokProvider: document.getElementById("byok-provider"),
    byokApiKey: document.getElementById("byok-api-key"),
    byokToggleVis: document.getElementById("byok-toggle-vis"),
    byokClearBtn: document.getElementById("byok-clear-btn"),
    errorBanner: document.getElementById("error-banner"),
    submitBtn: document.getElementById("submit-btn"),
    submitLabel: document.getElementById("submit-label"),
    emptyState: document.getElementById("empty-state"),
    resultsPanel: document.getElementById("results-panel"),
    warningBanner: document.getElementById("vision-warning-banner"),
    coverageNoteBanner: document.getElementById("coverage-note-banner"),
    propertySummary: document.getElementById("result-property-summary"),
    confidencePill: document.getElementById("confidence-pill"),
    comparisonPill: document.getElementById("district-comparison-pill"),
    downloadPdfBtn: document.getElementById("download-pdf-btn"),
    downloadPdfLabel: document.getElementById("download-pdf-label"),
    openEmailModalBtn: document.getElementById("open-email-modal-btn"),
    emailModal: document.getElementById("email-modal"),
    closeEmailModalBtn: document.getElementById("close-email-modal-btn"),
    emailModalSummary: document.getElementById("email-modal-summary"),
    emailReportForm: document.getElementById("email-report-form"),
    emailRecipientName: document.getElementById("email-recipient-name"),
    emailRecipientAddress: document.getElementById("email-recipient-address"),
    emailModalFeedback: document.getElementById("email-modal-feedback"),
    previewEmailBtn: document.getElementById("preview-email-btn"),
    sendEmailBtn: document.getElementById("send-email-btn"),
    sendEmailLabel: document.getElementById("send-email-label"),
    resultRange: document.getElementById("result-range"),
    resultCentral: document.getElementById("result-central"),
    resultM2: document.getElementById("result-m2"),
    resultM2Range: document.getElementById("result-m2-range"),
    stepBasePrice: document.getElementById("step-base-price"),
    stepBaseM2: document.getElementById("step-base-m2"),
    stepVisualPct: document.getElementById("step-visual-pct"),
    stepVisualEur: document.getElementById("step-visual-eur"),
    stepBandPct: document.getElementById("step-band-pct"),
    stepPhotosCount: document.getElementById("step-photos-count"),
    tabularFactorsCard: document.getElementById("tabular-factors-card"),
    tabularFactorsList: document.getElementById("tabular-factors-list"),
    visionModelCaption: document.getElementById("vision-model-caption"),
    visionEstadoPill: document.getElementById("vision-estado-pill"),
    visionWeightedScore: document.getElementById("vision-weighted-score"),
    scoreReformaVal: document.getElementById("score-reforma-val"),
    scoreCalidadesVal: document.getElementById("score-calidades-val"),
    scoreLuminosidadVal: document.getElementById("score-luminosidad-val"),
    barReforma: document.getElementById("bar-reforma"),
    barCalidades: document.getElementById("bar-calidades"),
    barLuminosidad: document.getElementById("bar-luminosidad"),
    visionJustification: document.getElementById("vision-justification"),
    strengthsList: document.getElementById("strengths-list"),
    improvementsList: document.getElementById("improvements-list"),
    comparablesCard: document.getElementById("comparables-card"),
    comparablesBody: document.getElementById("comparables-body"),
    neighborsCard: document.getElementById("neighbors-card"),
    neighborsBody: document.getElementById("neighbors-body"),
    historyCard: document.getElementById("history-card"),
    historyList: document.getElementById("history-list"),
    historyCompareBtn: document.getElementById("history-compare-btn"),
    clearHistoryBtn: document.getElementById("clear-history-btn"),
    metricsFooter: document.getElementById("model-metrics-footer"),
  };

  function formatEur(num) {
    return new Intl.NumberFormat("es-ES", {
      style: "currency",
      currency: "EUR",
      maximumFractionDigits: 0,
    }).format(num);
  }

  function showError(message) {
    els.errorBanner.textContent = message;
    els.errorBanner.classList.remove("hidden");
  }

  function clearError() {
    els.errorBanner.textContent = "";
    els.errorBanner.classList.add("hidden");
  }

  function updateDetallesCounter() {
    if (!els.detallesAdicionales || !els.detallesCounter) return;
    const len = els.detallesAdicionales.value.length;
    els.detallesCounter.textContent = `${len} / 300`;
  }

  function getByokState() {
    const rawKey = els.byokApiKey ? els.byokApiKey.value.trim() : "";
    if (!rawKey) {
      return { active: false, unrecognized: false, providerLabel: "" };
    }

    const lowered = rawKey.toLowerCase();
    const placeholders = new Set(["your_api_key", "your_key_here", "changeme", "sk-or-v1-", "sk-or-"]);
    if (
      placeholders.has(lowered) ||
      rawKey.includes("...") ||
      rawKey.includes("${") ||
      lowered.endsWith("xxx")
    ) {
      return { active: true, unrecognized: true, providerLabel: "" };
    }

    const selected = els.byokProvider ? els.byokProvider.value : "auto";
    const labels = {
      gemini: "Gemini",
      openrouter: "OpenRouter",
      anthropic: "Claude",
      openai: "OpenAI",
    };

    if (selected !== "auto" && labels[selected]) {
      return { active: true, unrecognized: false, providerLabel: labels[selected] };
    }

    if (rawKey.startsWith("AIza")) {
      return { active: true, unrecognized: false, providerLabel: "Gemini" };
    }
    if (rawKey.startsWith("sk-or-")) {
      return { active: true, unrecognized: false, providerLabel: "OpenRouter" };
    }
    if (rawKey.startsWith("sk-ant-")) {
      return { active: true, unrecognized: false, providerLabel: "Claude" };
    }
    if (rawKey.startsWith("sk-")) {
      return { active: true, unrecognized: false, providerLabel: "OpenAI" };
    }
    return { active: true, unrecognized: true, providerLabel: "" };
  }

  function renderVisionBadge(byok = getByokState()) {
    if (!els.visionBadge) return;

    els.visionBadge.replaceChildren();
    const dot = document.createElement("span");
    const label = document.createElement("span");

    if (byok.active && !byok.unrecognized) {
      els.visionBadge.className =
        "inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-900 border border-emerald-200";
      dot.className = "h-2 w-2 rounded-full bg-emerald-500";
      label.textContent = `Tu API Key activa (${byok.providerLabel})`;
    } else if (byok.active && byok.unrecognized) {
      els.visionBadge.className =
        "inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-900 border border-amber-200";
      dot.className = "h-2 w-2 rounded-full bg-amber-500";
      label.textContent = "Tu API Key (elige proveedor)";
    } else if (!state.serverHealthLoaded) {
      els.visionBadge.className =
        "inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-[#F5F4EF] text-[#344E41] border border-[#DAD7CD]";
      dot.className = "h-2 w-2 rounded-full bg-slate-400";
      label.textContent = "Comprobando motor visual...";
    } else {
      const providerLabels = {
        openrouter: "OpenRouter",
        gemini: "Gemini API",
        openai: "OpenAI",
        anthropic: "Claude",
        demo: "Modo Demo Local",
      };
      const isLive = state.serverVisionMode !== "demo";
      const providerName = providerLabels[state.serverVisionMode] || state.serverVisionMode;
      els.visionBadge.className = isLive
        ? "inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-900 border border-emerald-200"
        : "inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-[#F5F4EF] text-[#344E41] border border-[#DAD7CD]";
      dot.className = `h-2 w-2 rounded-full ${isLive ? "bg-emerald-500" : "bg-amber-500"}`;
      label.textContent = isLive
        ? `${providerName} (${state.serverVisionModel})`
        : "Modo Demo Local (sin API key)";
    }

    els.visionBadge.appendChild(dot);
    els.visionBadge.appendChild(label);
  }

  function updateByokStatus() {
    const byok = getByokState();
    if (els.byokClearBtn) {
      els.byokClearBtn.disabled = !byok.active;
    }

    if (els.byokStatusPill) {
      if (byok.active && !byok.unrecognized) {
        els.byokStatusPill.className =
          "text-[11px] font-medium px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800";
        els.byokStatusPill.textContent = `Tu clave (${byok.providerLabel})`;
      } else if (byok.active && byok.unrecognized) {
        els.byokStatusPill.className =
          "text-[11px] font-medium px-2 py-0.5 rounded-full bg-amber-100 text-amber-800";
        els.byokStatusPill.textContent = "Elige proveedor";
      } else {
        const isDemo = state.serverVisionMode === "demo";
        els.byokStatusPill.className = isDemo
          ? "text-[11px] font-medium px-2 py-0.5 rounded-full bg-amber-100 text-amber-800"
          : "text-[11px] font-medium px-2 py-0.5 rounded-full bg-slate-200/80 text-slate-600";
        els.byokStatusPill.textContent = isDemo ? "Demo local" : "Motor servidor";
      }
    }

    renderVisionBadge(byok);
  }

  const URBAN_CORE_NO_URB_DISTRICTS = new Set(["Centro", "Chamberí"]);
  const SALAMANCA_HISTORIC_BARRIOS = new Set(["Recoletos", "Goya", "Castellana", "Lista"]);

  function isZoneSupportingUrbanizacion() {
    const muni = state.location.municipio || "Madrid";
    if (muni !== "Madrid") return true;
    const dist = state.location.distrito || "";
    const micro = state.location.micro_barrio || "";
    if (URBAN_CORE_NO_URB_DISTRICTS.has(dist)) return false;
    if (dist === "Salamanca" && (!micro || SALAMANCA_HISTORIC_BARRIOS.has(micro))) {
      return false;
    }
    return true;
  }

  function syncContextualFormFields() {
    const isChalet = els.tipoVivienda?.value === "Casa o chalet";
    const allowUrbanizacion = isZoneSupportingUrbanizacion() || isChalet;

    if (els.plantaFieldWrap) {
      els.plantaFieldWrap.classList.toggle("hidden", isChalet);
    }
    if (els.planta) {
      els.planta.required = !isChalet;
    }
    if (els.parcelaFieldWrap) {
      els.parcelaFieldWrap.classList.toggle("hidden", !isChalet);
    }
    if (!isChalet && els.metrosParcela) {
      els.metrosParcela.value = "0";
    }

    if (!allowUrbanizacion) {
      state.toggles.urbanizacion = false;
    }
    const showPoolToggle = Boolean(state.toggles.urbanizacion || isChalet);
    if (!showPoolToggle) {
      state.toggles.piscina = false;
    }

    els.toggleBtns.forEach((btn) => {
      const key = btn.dataset.toggle;
      let visible = true;
      if (key === "ascensor" || key === "exterior") {
        visible = !isChalet;
      } else if (key === "urbanizacion") {
        visible = allowUrbanizacion;
      } else if (key === "piscina") {
        visible = showPoolToggle;
      }
      btn.classList.toggle("hidden", !visible);
    });

    if (els.togglesSectionLabel) {
      els.togglesSectionLabel.textContent = isChalet
        ? "Equipamiento"
        : "Equipamiento y orientación";
    }
    if (els.piscinaToggleLabel) {
      els.piscinaToggleLabel.textContent =
        isChalet && !state.toggles.urbanizacion ? "Piscina privada" : "Piscina";
    }

    renderToggles();
  }

  function renderToggles() {
    els.toggleBtns.forEach((btn) => {
      const key = btn.dataset.toggle;
      const active = Boolean(state.toggles[key]);
      btn.setAttribute("aria-pressed", String(active));
      const dot = btn.querySelector(".toggle-dot");

      if (active) {
        btn.classList.add("bg-[#344E41]", "text-white", "border-[#344E41]");
        btn.classList.remove("bg-white", "text-slate-600", "border-slate-300");
        dot.classList.add("bg-[#A3B18A]");
        dot.classList.remove("bg-slate-300");
      } else {
        btn.classList.remove("bg-[#344E41]", "text-white", "border-[#344E41]");
        btn.classList.add("bg-white", "text-slate-600", "border-slate-300");
        dot.classList.remove("bg-[#A3B18A]");
        dot.classList.add("bg-slate-300");
      }
    });
  }

  const mapState = {
    map: null,
    bgLayer: null,
    activeLayer: null,
    markerHalo: null,
    marker: null,
  };

  function getPriceColor(medianaM2) {
    if (!medianaM2) return "#74C67A";
    if (medianaM2 >= 6800) return "#D97706";
    if (medianaM2 >= 4800) return "#E2B74B";
    if (medianaM2 >= 3400) return "#74C67A";
    if (medianaM2 >= 2200) return "#40916C";
    return "#2D6A62";
  }

  function getMunicipalityInfo(municipio, featureProps = null) {
    const cached = state.municipalitiesData.get(municipio);
    if (cached) return cached;
    if (featureProps) {
      return {
        nombre: municipio,
        comarca: featureProps.comarca || "Comunidad de Madrid",
        mediana_m2: featureProps.mediana_m2 || null,
        confianza: featureProps.confianza || "orientativa",
      };
    }
    return {
      nombre: municipio,
      comarca: "Comunidad de Madrid",
      mediana_m2: null,
      confianza: "orientativa",
    };
  }

  function getZonePriceInfo(distrito, microBarrio, barrioOficial, municipio = "Madrid") {
    if (municipio && municipio !== "Madrid") {
      const mInfo = getMunicipalityInfo(municipio);
      return {
        medianaM2: mInfo.mediana_m2,
        districtMedianaM2: mInfo.mediana_m2,
        muestras: 0,
        comarca: mInfo.comarca,
        confianza: mInfo.confianza,
      };
    }

    const distInfo = state.districtsData.get(distrito);
    if (!distInfo) {
      return { medianaM2: null, districtMedianaM2: null, muestras: 0 };
    }
    const targetName = (microBarrio || barrioOficial || "").toLowerCase();
    if (targetName) {
      const match = (distInfo.barrios || []).find((b) => b.nombre.toLowerCase() === targetName);
      if (match) {
        return {
          medianaM2: match.mediana_m2,
          districtMedianaM2: distInfo.mediana_m2,
          muestras: match.muestras || 0,
        };
      }
    }
    return {
      medianaM2: distInfo.mediana_m2,
      districtMedianaM2: distInfo.mediana_m2,
      muestras: 0,
    };
  }

  function updateMapModeButtons() {
    const activeCls = "px-2 py-0.5 rounded-md bg-[#344E41] text-white transition";
    const idleCls = "px-2 py-0.5 rounded-md text-[#344E41] hover:bg-white/70 transition";
    const inBarrios = (state.mapMode === "barrios" || Boolean(state.focusedDistrict));
    const inDistricts = state.mapMode === "districts" && !state.focusedDistrict;
    const inMunicipios = !inBarrios && !inDistricts;

    if (els.mapModeMunicipiosBtn) {
      els.mapModeMunicipiosBtn.className = inMunicipios ? activeCls : idleCls;
    }
    if (els.mapModeDistrictsBtn) {
      els.mapModeDistrictsBtn.className = inDistricts ? activeCls : idleCls;
    }
    if (els.mapModeBarriosBtn) {
      els.mapModeBarriosBtn.className = inBarrios ? activeCls : idleCls;
    }
    if (els.mapResetBtn) {
      const showReset = Boolean(
        state.focusedDistrict ||
          state.mapMode !== "municipios" ||
          state.location.lat !== null ||
          (state.location.municipio && state.location.municipio !== "Madrid")
      );
      els.mapResetBtn.classList.toggle("hidden", !showReset);
    }
  }

  function updateSelectedZoneUI() {
    const { municipio, distrito, micro_barrio, barrio_oficial, address, comarca, confianza } = state.location;
    if (!distrito) {
      els.selectedZoneTitle.textContent = "Selecciona un municipio o busca una calle en la Comunidad de Madrid";
      els.selectedZonePrice.textContent = "-- €/m²";
      els.selectedZoneDetail.textContent = "";
      els.useDistrictAvgBtn.classList.add("hidden");
      return;
    }

    if (municipio && municipio !== "Madrid") {
      const mInfo = getMunicipalityInfo(municipio);
      const med = mInfo.mediana_m2;
      const confLbl =
        (confianza || mInfo.confianza) === "media"
          ? "Referencia municipal de mercado"
          : "Referencia comarcal de mercado";
      els.selectedZoneTitle.textContent = `${municipio} · ${comarca || mInfo.comarca}`;
      els.selectedZonePrice.textContent = med ? `~${med.toLocaleString("es-ES")} €/m²` : "-- €/m²";
      const details = [];
      if (address) details.push(address);
      details.push(confLbl);
      els.selectedZoneDetail.textContent = details.join(" · ");
      els.useDistrictAvgBtn.classList.add("hidden");
      return;
    }

    const displayBarrio = micro_barrio || barrio_oficial;
    const info = getZonePriceInfo(distrito, micro_barrio, barrio_oficial, "Madrid");

    els.selectedZoneTitle.textContent = displayBarrio
      ? `${displayBarrio} · ${distrito}`
      : `Distrito ${distrito} (Madrid capital)`;
    els.selectedZonePrice.textContent = info.medianaM2
      ? `~${info.medianaM2.toLocaleString("es-ES")} €/m²`
      : "-- €/m²";

    const details = [];
    if (address) {
      details.push(address);
    }
    if (displayBarrio && info.muestras > 0) {
      details.push(
        `${info.muestras} testigos · Distrito ${distrito}: ${info.districtMedianaM2.toLocaleString("es-ES")} €/m²`
      );
    } else if (displayBarrio && !micro_barrio && info.districtMedianaM2) {
      details.push(`Referencia del distrito ${distrito} (${info.districtMedianaM2.toLocaleString("es-ES")} €/m²)`);
    } else if (!displayBarrio && info.districtMedianaM2) {
      details.push(`Mediana del distrito ${distrito}`);
    }
    els.selectedZoneDetail.textContent = details.join(" · ");

    const canResetToDistrict = Boolean(displayBarrio);
    els.useDistrictAvgBtn.classList.toggle("hidden", !canResetToDistrict);
  }

  function updateMapPin(openTooltip = false) {
    if (typeof L === "undefined" || !mapState.map) return;
    const { lat, lon, address, distrito, micro_barrio, barrio_oficial } = state.location;
    if (mapState.markerHalo) {
      mapState.map.removeLayer(mapState.markerHalo);
      mapState.markerHalo = null;
    }
    if (mapState.marker) {
      mapState.map.removeLayer(mapState.marker);
      mapState.marker = null;
    }
    if (lat === null || lon === null) return;

    mapState.markerHalo = L.circleMarker([lat, lon], {
      radius: 15,
      color: "#344E41",
      weight: 1.5,
      fillColor: "#10B981",
      fillOpacity: 0.28,
      interactive: false,
    }).addTo(mapState.map);

    mapState.marker = L.circleMarker([lat, lon], {
      radius: 7.5,
      color: "#FFFFFF",
      weight: 2.8,
      fillColor: "#344E41",
      fillOpacity: 1,
    }).addTo(mapState.map);

    const tipLabel = address || micro_barrio || barrio_oficial || distrito;
    if (tipLabel) {
      mapState.marker.bindTooltip(tipLabel, {
        direction: "top",
        offset: [0, -10],
        className: "calcasa-map-tooltip",
        permanent: Boolean(openTooltip && address),
      });
    }
    mapState.markerHalo.bringToFront();
    mapState.marker.bringToFront();
  }

  function buildMapTooltipContent(title, subtitle) {
    const wrap = document.createElement("div");
    const line1 = document.createElement("div");
    line1.className = "font-semibold";
    line1.textContent = title;
    const line2 = document.createElement("div");
    line2.className = "text-[11px] opacity-85";
    line2.textContent = subtitle;
    wrap.appendChild(line1);
    wrap.appendChild(line2);
    return wrap;
  }

  function renderMapLayers(options = { fitToFocus: false }) {
    updateMapModeButtons();
    if (typeof L === "undefined" || !mapState.map) return;

    if (mapState.bgLayer) {
      mapState.map.removeLayer(mapState.bgLayer);
      mapState.bgLayer = null;
    }
    if (mapState.activeLayer) {
      mapState.map.removeLayer(mapState.activeLayer);
      mapState.activeLayer = null;
    }

    const showBarrios =
      (state.mapMode === "barrios" || Boolean(state.focusedDistrict)) &&
      Boolean(state.geo.barrios?.features?.length);
    const showDistricts = state.mapMode === "districts" && !state.focusedDistrict;

    if (!showBarrios && !showDistricts && state.geo.municipios?.features?.length) {
      mapState.activeLayer = L.geoJSON(state.geo.municipios, {
        style: (feature) => {
          const props = feature.properties;
          const muniName = props.municipio;
          const info = getMunicipalityInfo(muniName, props);
          const isSelected = muniName === state.location.municipio;
          return {
            color: isSelected ? "#1E293B" : "#FFFFFF",
            weight: isSelected ? 2.6 : 1.0,
            opacity: isSelected ? 1 : 0.85,
            fillColor: getPriceColor(info.mediana_m2),
            fillOpacity: isSelected ? 0.68 : 0.48,
          };
        },
        onEachFeature: (feature, layer) => {
          const props = feature.properties;
          const muniName = props.municipio;
          const info = getMunicipalityInfo(muniName, props);
          const priceTxt = info.mediana_m2 ? `~${info.mediana_m2.toLocaleString("es-ES")} €/m²` : "";
          const hint =
            muniName === "Madrid"
              ? "Clic para explorar 21 distritos y barrios"
              : `${info.comarca} · Clic para seleccionar`;
          layer.bindTooltip(
            buildMapTooltipContent(`${muniName} · ${priceTxt}`, hint),
            {
              sticky: true,
              className: "calcasa-map-tooltip",
            }
          );
          layer.on({
            mouseover: (e) => {
              e.target.setStyle({ weight: 2.4, color: "#1E293B", opacity: 1, fillOpacity: 0.65 });
            },
            mouseout: (e) => {
              mapState.activeLayer?.resetStyle(e.target);
            },
            click: (e) => {
              if (muniName === "Madrid") {
                if (state.location.municipio !== "Madrid") {
                  setSelectedLocation({
                    municipio: "Madrid",
                    distrito: "Salamanca",
                    micro_barrio: "Recoletos",
                    barrio_oficial: "Recoletos",
                    comarca: "Madrid capital",
                    confianza: "alta",
                    address: "",
                    lat: null,
                    lon: null,
                    focusDistrict: false,
                  });
                }
                state.focusedDistrict = null;
                state.mapMode = "districts";
                renderMapLayers({ fitToFocus: true });
                return;
              }
              const bounds = e.target.getBounds();
              setSelectedLocation({
                municipio: muniName,
                distrito: muniName,
                micro_barrio: "",
                barrio_oficial: "",
                comarca: info.comarca,
                confianza: info.confianza,
                address: "",
                lat: null,
                lon: null,
                focusDistrict: false,
                flyTo: false,
              });
              if (bounds.isValid()) {
                mapState.map.fitBounds(bounds, { padding: [22, 22], maxZoom: 13, animate: true });
              }
            },
          });
        },
      }).addTo(mapState.map);

      if (options.fitToFocus) {
        const bounds = mapState.activeLayer.getBounds();
        if (bounds.isValid()) {
          mapState.map.fitBounds(bounds, { padding: [12, 12], animate: true });
        }
      }
      return;
    }

    if (!showBarrios) {
      if (!state.geo.districts?.features?.length) return;
      mapState.activeLayer = L.geoJSON(state.geo.districts, {
        style: (feature) => {
          const distName = feature.properties.distrito;
          const info = getZonePriceInfo(distName, null, null);
          const isSelected = distName === state.location.distrito;
          return {
            color: isSelected ? "#1E293B" : "#FFFFFF",
            weight: isSelected ? 3.0 : 1.7,
            opacity: isSelected ? 1 : 0.92,
            fillColor: getPriceColor(info.medianaM2),
            fillOpacity: isSelected ? 0.66 : 0.48,
          };
        },
        onEachFeature: (feature, layer) => {
          const distName = feature.properties.distrito;
          const info = getZonePriceInfo(distName, null, null);
          const priceTxt = info.medianaM2 ? `~${info.medianaM2.toLocaleString("es-ES")} €/m²` : "";
          layer.bindTooltip(
            buildMapTooltipContent(`${distName} · ${priceTxt}`, "Clic para ver barrios"),
            {
              sticky: true,
              className: "calcasa-map-tooltip",
            }
          );
          layer.on({
            mouseover: (e) => {
              e.target.setStyle({ weight: 2.8, color: "#1E293B", opacity: 1, fillOpacity: 0.64 });
            },
            mouseout: (e) => {
              mapState.activeLayer?.resetStyle(e.target);
            },
            click: () => {
              setSelectedLocation({
                distrito: distName,
                micro_barrio: "",
                barrio_oficial: "",
                address: "",
                lat: null,
                lon: null,
                focusDistrict: true,
              });
            },
          });
        },
      }).addTo(mapState.map);

      if (options.fitToFocus) {
        const bounds = mapState.activeLayer.getBounds();
        if (bounds.isValid()) {
          mapState.map.fitBounds(bounds, { padding: [14, 14], animate: true });
        }
      }
      return;
    }

    // Fondo tenue de los límites de distrito para ubicarse visualmente
    if (state.geo.districts?.features?.length) {
      mapState.bgLayer = L.geoJSON(state.geo.districts, {
        interactive: false,
        style: (feature) => {
          const isFocus = feature.properties.distrito === state.focusedDistrict;
          return {
            color: isFocus ? "#1E293B" : "#64748B",
            weight: isFocus ? 2.2 : 1.0,
            opacity: isFocus ? 0.85 : 0.45,
            dashArray: isFocus ? null : "4 4",
            fillColor: "#94A3B8",
            fillOpacity: isFocus ? 0.0 : 0.06,
          };
        },
      }).addTo(mapState.map);
    }

    const filteredFeatures = state.focusedDistrict
      ? state.geo.barrios.features.filter((f) => f.properties.distrito === state.focusedDistrict)
      : state.geo.barrios.features;

    const selectedKey = (
      state.location.micro_barrio ||
      state.location.barrio_oficial ||
      ""
    ).toLowerCase();

    mapState.activeLayer = L.geoJSON(
      { type: "FeatureCollection", features: filteredFeatures },
      {
        style: (feature) => {
          const p = feature.properties;
          const info = getZonePriceInfo(p.distrito, p.micro_barrio, p.barrio_oficial);
          const candidateKey = (p.micro_barrio || p.barrio_oficial || "").toLowerCase();
          const isSelected =
            p.distrito === state.location.distrito &&
            Boolean(selectedKey) &&
            candidateKey === selectedKey;
          return {
            color: isSelected ? "#1E293B" : "#FFFFFF",
            weight: isSelected ? 3.0 : 1.5,
            opacity: isSelected ? 1 : 0.92,
            fillColor: getPriceColor(info.medianaM2),
            fillOpacity: isSelected ? 0.66 : 0.46,
          };
        },
        onEachFeature: (feature, layer) => {
          const p = feature.properties;
          const info = getZonePriceInfo(p.distrito, p.micro_barrio, p.barrio_oficial);
          const labelName = p.micro_barrio || p.barrio_oficial;
          const priceTxt = info.medianaM2 ? `~${info.medianaM2.toLocaleString("es-ES")} €/m²` : "";
          layer.bindTooltip(
            buildMapTooltipContent(`${labelName} (${p.distrito})`, priceTxt || "Madrid"),
            {
              sticky: true,
              className: "calcasa-map-tooltip",
            }
          );
          layer.on({
            mouseover: (e) => {
              e.target.setStyle({ weight: 2.6, color: "#1E293B", opacity: 1, fillOpacity: 0.62 });
            },
            mouseout: (e) => {
              mapState.activeLayer?.resetStyle(e.target);
            },
            click: () => {
              setSelectedLocation({
                distrito: p.distrito,
                micro_barrio: p.micro_barrio || "",
                barrio_oficial: p.barrio_oficial || "",
                address: "",
                lat: null,
                lon: null,
              });
            },
          });
        },
      }
    ).addTo(mapState.map);

    if (options.fitToFocus) {
      const bounds = mapState.activeLayer.getBounds();
      if (bounds.isValid()) {
        mapState.map.fitBounds(bounds, { padding: [18, 18], maxZoom: 14, animate: true });
      }
    }
  }

  function focusMunicipalityOnMap(municipioName) {
    if (!mapState.map || !state.geo.municipios?.features?.length) return;
    const feat = state.geo.municipios.features.find(
      (f) => f.properties.municipio === municipioName
    );
    if (!feat) return;
    const layer = L.geoJSON(feat);
    const bounds = layer.getBounds();
    if (bounds.isValid()) {
      mapState.map.fitBounds(bounds, { padding: [22, 22], maxZoom: 13, animate: true });
    }
  }

  function setSelectedLocation({
    municipio = "Madrid",
    distrito,
    micro_barrio = "",
    barrio_oficial = "",
    comarca = "",
    confianza = "",
    address = "",
    lat = null,
    lon = null,
    focusDistrict = false,
    flyTo = false,
    openPinTooltip = false,
    preserveMapMode = false,
  }) {
    const cleanMuni = municipio || "Madrid";
    const mInfo = cleanMuni === "Madrid" ? null : getMunicipalityInfo(cleanMuni);
    state.location = {
      municipio: cleanMuni,
      distrito: distrito || (cleanMuni === "Madrid" ? "" : cleanMuni),
      micro_barrio: cleanMuni === "Madrid" ? micro_barrio || "" : "",
      barrio_oficial: cleanMuni === "Madrid" ? barrio_oficial || "" : "",
      comarca: comarca || (mInfo ? mInfo.comarca : "Madrid capital"),
      confianza: confianza || (mInfo ? mInfo.confianza : "alta"),
      address: address || "",
      lat: lat !== null && lat !== undefined ? Number(lat) : null,
      lon: lon !== null && lon !== undefined ? Number(lon) : null,
    };

    if (els.municipio) {
      els.municipio.value = state.location.municipio;
    }
    els.barrio.value = state.location.distrito;
    els.microBarrio.value = state.location.micro_barrio;

    if (cleanMuni !== "Madrid") {
      state.focusedDistrict = null;
      state.mapMode = "municipios";
    } else if (!preserveMapMode && focusDistrict && state.location.distrito) {
      state.focusedDistrict = state.location.distrito;
      state.mapMode = "barrios";
    }

    updateSelectedZoneUI();
    syncContextualFormFields();
    renderMapLayers({ fitToFocus: Boolean(focusDistrict && !flyTo && cleanMuni === "Madrid") });
    updateMapPin(openPinTooltip);

    if (flyTo && state.location.lat !== null && state.location.lon !== null && mapState.map) {
      const targetZoom = state.location.address ? 16 : cleanMuni === "Madrid" ? 14 : 13;
      mapState.map.setView([state.location.lat, state.location.lon], targetZoom, {
        animate: true,
      });
    }
  }

  function hideAddressSuggestions() {
    state.search.items = [];
    state.search.activeIdx = -1;
    if (els.addressSuggestions) {
      els.addressSuggestions.classList.add("hidden");
      els.addressSuggestions.replaceChildren();
    }
  }

  function renderAddressSuggestions(items, emptyMessage = "") {
    if (!els.addressSuggestions) return;
    els.addressSuggestions.replaceChildren();
    state.search.items = items;
    state.search.activeIdx = -1;

    if (!items.length) {
      if (!emptyMessage) {
        els.addressSuggestions.classList.add("hidden");
        return;
      }
      const emptyRow = document.createElement("div");
      emptyRow.className = "px-3.5 py-2.5 text-xs text-slate-500";
      emptyRow.textContent = emptyMessage;
      els.addressSuggestions.appendChild(emptyRow);
      els.addressSuggestions.classList.remove("hidden");
      return;
    }

    const kindBadges = {
      portal: { text: "Portal", cls: "bg-[#344E41] text-white" },
      street: { text: "Calle", cls: "bg-[#588157] text-white" },
      municipio: { text: "Municipio", cls: "bg-[#3A5A40] text-white" },
      barrio: { text: "Barrio", cls: "bg-[#A3B18A]/40 text-[#344E41]" },
      distrito: { text: "Distrito", cls: "bg-[#DAD7CD] text-[#344E41]" },
    };

    items.forEach((item, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.role = "option";
      btn.dataset.idx = String(idx);
      btn.className =
        "suggestion-row w-full text-left px-3.5 py-2.5 hover:bg-[#F5F4EF] transition flex items-start justify-between gap-2.5";

      const textWrap = document.createElement("div");
      textWrap.className = "min-w-0";

      const title = document.createElement("p");
      title.className = "text-xs font-semibold text-[#344E41] truncate";
      title.textContent = item.label;

      const sub = document.createElement("p");
      sub.className = "text-[11px] text-slate-500 truncate mt-0.5";
      sub.textContent = item.subtitle || "Madrid capital";

      textWrap.appendChild(title);
      textWrap.appendChild(sub);

      const badgeCfg = kindBadges[item.kind] || kindBadges.street;
      const badge = document.createElement("span");
      badge.className = `text-[10px] font-semibold px-2 py-0.5 rounded-full shrink-0 ${badgeCfg.cls}`;
      badge.textContent = badgeCfg.text;

      btn.appendChild(textWrap);
      btn.appendChild(badge);
      btn.addEventListener("click", () => selectSearchSuggestion(item));
      els.addressSuggestions.appendChild(btn);
    });

    els.addressSuggestions.classList.remove("hidden");
  }

  async function selectSearchSuggestion(item) {
    hideAddressSuggestions();
    clearError();
    if (els.addressInput) {
      els.addressInput.value = item.label;
    }
    if (els.addressClearBtn) {
      els.addressClearBtn.classList.remove("hidden");
    }

    if (item.distrito && item.lat !== null && item.lon !== null) {
      const targetMuni = item.municipio || (item.kind === "municipio" ? item.distrito : "Madrid");
      setSelectedLocation({
        municipio: targetMuni,
        distrito: item.distrito,
        micro_barrio: targetMuni === "Madrid" ? item.micro_barrio || "" : "",
        barrio_oficial: targetMuni === "Madrid" ? item.barrio_oficial || "" : "",
        comarca: item.comarca || "",
        confianza: item.confianza || "",
        address: item.kind === "portal" || item.kind === "street" ? item.label : "",
        lat: item.lat,
        lon: item.lon,
        focusDistrict: targetMuni === "Madrid" && item.kind !== "distrito",
        flyTo: item.kind !== "municipio",
        openPinTooltip: item.kind === "portal" || item.kind === "street",
      });
      if (item.kind === "distrito") {
        state.focusedDistrict = null;
        state.mapMode = "districts";
        renderMapLayers({ fitToFocus: true });
      } else if (item.kind === "municipio") {
        focusMunicipalityOnMap(targetMuni);
      }
      return;
    }

    if (item.cartociudad_id) {
      if (els.addressSpinner) els.addressSpinner.classList.remove("hidden");
      try {
        const params = new URLSearchParams({
          id: item.cartociudad_id,
          type: item.cartociudad_type || "callejero",
          label: item.label || "",
        });
        const res = await fetch(`/api/geocode/resolve?${params.toString()}`);
        const payload = await res.json();
        if (!res.ok) {
          showError(payload.detail || "No se pudo ubicar esa calle dentro de la Comunidad de Madrid.");
          return;
        }
        const resolvedMuni = payload.municipio || "Madrid";
        setSelectedLocation({
          municipio: resolvedMuni,
          distrito: payload.distrito,
          micro_barrio: resolvedMuni === "Madrid" ? payload.micro_barrio || "" : "",
          barrio_oficial: resolvedMuni === "Madrid" ? payload.barrio_oficial || "" : "",
          comarca: payload.comarca || "",
          confianza: payload.confianza || "",
          address: payload.address || item.label,
          lat: payload.lat,
          lon: payload.lon,
          focusDistrict: resolvedMuni === "Madrid",
          flyTo: true,
          openPinTooltip: true,
        });
      } catch (_err) {
        showError("Error de red al consultar CartoCiudad para esa dirección.");
      } finally {
        if (els.addressSpinner) els.addressSpinner.classList.add("hidden");
      }
    }
  }

  async function runAddressSearch(query) {
    const clean = query.trim();
    if (els.addressClearBtn) {
      els.addressClearBtn.classList.toggle("hidden", !clean);
    }
    if (clean.length < 2) {
      hideAddressSuggestions();
      return;
    }

    if (state.search.controller) {
      state.search.controller.abort();
    }
    const controller = new AbortController();
    state.search.controller = controller;
    if (els.addressSpinner) els.addressSpinner.classList.remove("hidden");

    try {
      const res = await fetch(`/api/geocode/search?q=${encodeURIComponent(clean)}&limit=6`, {
        signal: controller.signal,
      });
      if (!res.ok) {
        renderAddressSuggestions([], "No se pudo consultar el buscador en este momento.");
        return;
      }
      const data = await res.json();
      const results = data.results || [];
      renderAddressSuggestions(
        results,
        results.length ? "" : "Sin coincidencias en Madrid capital. Prueba con otra calle o barrio."
      );
    } catch (err) {
      if (err?.name !== "AbortError") {
        hideAddressSuggestions();
      }
    } finally {
      if (state.search.controller === controller && els.addressSpinner) {
        els.addressSpinner.classList.add("hidden");
      }
    }
  }

  function initMap() {
    if (typeof L === "undefined" || !els.mapContainer) return;
    mapState.map = L.map(els.mapContainer, {
      center: [40.4168, -3.7038],
      zoom: 11,
      minZoom: 10,
      maxZoom: 17,
      zoomControl: true,
      attributionControl: false,
    });
    L.tileLayer(
      "https://www.ign.es/wmts/ign-base?layer=IGNBaseTodo&style=default&tilematrixset=GoogleMapsCompatible&Service=WMTS&Request=GetTile&Version=1.0.0&Format=image/jpeg&TileMatrix={z}&TileCol={x}&TileRow={y}",
      {
        maxZoom: 18,
      }
    ).addTo(mapState.map);
  }

  async function compressImageFile(file, maxEdge = 960, quality = 0.82) {
    try {
      let width = 0;
      let height = 0;
      let drawable = null;
      let cleanup = null;

      if (typeof createImageBitmap === "function") {
        const bitmap = await createImageBitmap(file);
        width = bitmap.width;
        height = bitmap.height;
        drawable = bitmap;
        cleanup = () => bitmap.close?.();
      } else {
        const objectUrl = URL.createObjectURL(file);
        drawable = await new Promise((resolve, reject) => {
          const img = new Image();
          img.onload = () => resolve(img);
          img.onerror = reject;
          img.src = objectUrl;
        });
        width = drawable.naturalWidth || drawable.width;
        height = drawable.naturalHeight || drawable.height;
        cleanup = () => URL.revokeObjectURL(objectUrl);
      }

      if (!width || !height) {
        cleanup?.();
        return file;
      }

      const longest = Math.max(width, height);
      const scale = longest > maxEdge ? maxEdge / longest : 1;
      const targetW = Math.max(1, Math.round(width * scale));
      const targetH = Math.max(1, Math.round(height * scale));

      const canvas = document.createElement("canvas");
      canvas.width = targetW;
      canvas.height = targetH;
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        cleanup?.();
        return file;
      }

      ctx.fillStyle = "#FFFFFF";
      ctx.fillRect(0, 0, targetW, targetH);
      ctx.drawImage(drawable, 0, 0, targetW, targetH);
      cleanup?.();

      const blob = await new Promise((resolve) =>
        canvas.toBlob(resolve, "image/jpeg", quality)
      );
      if (!blob) return file;

      const wasResized = scale < 1;
      if (!wasResized && blob.size >= file.size) {
        return file;
      }

      const baseName = (file.name || "foto").replace(/\.[^.]+$/, "");
      return new File([blob], `${baseName}.jpg`, {
        type: "image/jpeg",
        lastModified: file.lastModified || Date.now(),
      });
    } catch (_err) {
      return file;
    }
  }

  function isPhotoLightboxOpen() {
    return Boolean(els.photoLightboxModal && !els.photoLightboxModal.classList.contains("hidden"));
  }

  function closePhotoLightbox() {
    state.lightboxIndex = -1;
    if (els.lightboxImage) {
      els.lightboxImage.removeAttribute("src");
      els.lightboxImage.alt = "";
    }
    if (els.photoLightboxModal) {
      els.photoLightboxModal.classList.add("hidden");
    }
    document.body.classList.remove("overflow-hidden");
  }

  function renderPhotoLightbox() {
    if (
      !els.photoLightboxModal ||
      state.photos.length === 0 ||
      state.lightboxIndex < 0 ||
      state.lightboxIndex >= state.photos.length
    ) {
      closePhotoLightbox();
      return;
    }

    const item = state.photos[state.lightboxIndex];
    const total = state.photos.length;
    const pos = state.lightboxIndex + 1;

    if (els.lightboxImage) {
      els.lightboxImage.src = item.url;
      els.lightboxImage.alt = `Foto ${pos} de ${total}`;
    }

    if (els.lightboxCaption) {
      const fileName = item.file && item.file.name ? ` · ${item.file.name}` : "";
      els.lightboxCaption.textContent = `Foto ${pos} de ${total}${fileName}`;
    }

    const hasMultiple = total > 1;
    if (els.lightboxPrevBtn) {
      els.lightboxPrevBtn.classList.toggle("hidden", !hasMultiple);
    }
    if (els.lightboxNextBtn) {
      els.lightboxNextBtn.classList.toggle("hidden", !hasMultiple);
    }

    if (els.lightboxThumbs) {
      els.lightboxThumbs.replaceChildren();
      els.lightboxThumbs.classList.toggle("hidden", !hasMultiple);
      if (hasMultiple) {
        let activeBtn = null;
        state.photos.forEach((thumbItem, idx) => {
          const isCurrent = idx === state.lightboxIndex;
          const btn = document.createElement("button");
          btn.type = "button";
          btn.setAttribute("aria-label", `Ver foto ${idx + 1} de ${total}`);
          btn.className = isCurrent
            ? "h-12 w-12 shrink-0 rounded-lg overflow-hidden ring-2 ring-[#A3B18A] opacity-100 transition"
            : "h-12 w-12 shrink-0 rounded-lg overflow-hidden ring-1 ring-white/20 opacity-60 hover:opacity-100 transition";

          const thumbImg = document.createElement("img");
          thumbImg.src = thumbItem.url;
          thumbImg.alt = `Miniatura ${idx + 1}`;
          thumbImg.className = "w-full h-full object-cover";

          btn.appendChild(thumbImg);
          btn.addEventListener("click", () => {
            state.lightboxIndex = idx;
            renderPhotoLightbox();
          });
          if (isCurrent) {
            activeBtn = btn;
          }
          els.lightboxThumbs.appendChild(btn);
        });
        if (activeBtn && typeof activeBtn.scrollIntoView === "function") {
          activeBtn.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
        }
      }
    }
  }

  function openPhotoLightbox(index) {
    if (!els.photoLightboxModal || index < 0 || index >= state.photos.length) return;
    state.lightboxIndex = index;
    renderPhotoLightbox();
    els.photoLightboxModal.classList.remove("hidden");
    document.body.classList.add("overflow-hidden");
    if (els.closeLightboxBtn) {
      els.closeLightboxBtn.focus();
    }
  }

  function stepPhotoLightbox(delta) {
    if (state.photos.length <= 1) return;
    state.lightboxIndex = (state.lightboxIndex + delta + state.photos.length) % state.photos.length;
    renderPhotoLightbox();
  }

  function setHistoryPhotosHint(message = "") {
    if (!els.historyPhotosHint) return;
    els.historyPhotosHint.textContent = message;
    els.historyPhotosHint.classList.toggle("hidden", !message);
  }

  let _photoDbPromise = null;

  function openPhotoDb() {
    if (typeof indexedDB === "undefined") {
      return Promise.resolve(null);
    }
    if (_photoDbPromise) {
      return _photoDbPromise;
    }
    _photoDbPromise = new Promise((resolve) => {
      try {
        const req = indexedDB.open(PHOTO_DB_NAME, 1);
        req.onupgradeneeded = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(PHOTO_STORE_NAME)) {
            db.createObjectStore(PHOTO_STORE_NAME, { keyPath: "id" });
          }
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => {
          _photoDbPromise = null;
          resolve(null);
        };
      } catch (_err) {
        _photoDbPromise = null;
        resolve(null);
      }
    });
    return _photoDbPromise;
  }

  async function saveHistoryPhotos(entryId, files) {
    if (!entryId || !Array.isArray(files) || files.length === 0) return;
    try {
      const db = await openPhotoDb();
      if (!db) return;
      const items = files.map((f, idx) => ({
        name: (f && f.name) || `foto_${idx + 1}.jpg`,
        type: (f && f.type) || "image/jpeg",
        blob: f,
      }));
      await new Promise((resolve) => {
        try {
          const tx = db.transaction(PHOTO_STORE_NAME, "readwrite");
          tx.objectStore(PHOTO_STORE_NAME).put({ id: entryId, items });
          tx.oncomplete = () => resolve();
          tx.onerror = () => resolve();
          tx.onabort = () => resolve();
        } catch (_err) {
          resolve();
        }
      });
    } catch (_err) {
      // Ignora cuotas o bloqueos de IndexedDB en navegación privada
    }
  }

  async function loadHistoryPhotos(entryId) {
    if (!entryId) return [];
    try {
      const db = await openPhotoDb();
      if (!db) return [];
      const record = await new Promise((resolve) => {
        try {
          const tx = db.transaction(PHOTO_STORE_NAME, "readonly");
          const req = tx.objectStore(PHOTO_STORE_NAME).get(entryId);
          req.onsuccess = () => resolve(req.result || null);
          req.onerror = () => resolve(null);
        } catch (_err) {
          resolve(null);
        }
      });
      if (!record || !Array.isArray(record.items)) return [];
      const files = [];
      record.items.forEach((item, idx) => {
        if (!item || !item.blob) return;
        const fileName = item.name || `foto_${idx + 1}.jpg`;
        const fileType = item.type || item.blob.type || "image/jpeg";
        try {
          files.push(new File([item.blob], fileName, { type: fileType }));
        } catch (_err) {
          files.push(item.blob);
        }
      });
      return files;
    } catch (_err) {
      return [];
    }
  }

  async function deleteHistoryPhotos(entryIds) {
    const ids = Array.isArray(entryIds) ? entryIds.filter((id) => id !== null && id !== undefined) : [];
    if (!ids.length) return;
    try {
      const db = await openPhotoDb();
      if (!db) return;
      await new Promise((resolve) => {
        try {
          const tx = db.transaction(PHOTO_STORE_NAME, "readwrite");
          const store = tx.objectStore(PHOTO_STORE_NAME);
          ids.forEach((id) => store.delete(id));
          tx.oncomplete = () => resolve();
          tx.onerror = () => resolve();
          tx.onabort = () => resolve();
        } catch (_err) {
          resolve();
        }
      });
    } catch (_err) {
      // Ignora errores de limpieza en IndexedDB
    }
  }

  async function clearAllHistoryPhotos() {
    try {
      const db = await openPhotoDb();
      if (!db) return;
      await new Promise((resolve) => {
        try {
          const tx = db.transaction(PHOTO_STORE_NAME, "readwrite");
          tx.objectStore(PHOTO_STORE_NAME).clear();
          tx.oncomplete = () => resolve();
          tx.onerror = () => resolve();
          tx.onabort = () => resolve();
        } catch (_err) {
          resolve();
        }
      });
    } catch (_err) {
      // Ignora errores de limpieza en IndexedDB
    }
  }

  async function pruneOrphanHistoryPhotos(validIds) {
    try {
      const db = await openPhotoDb();
      if (!db) return;
      const keep = new Set(validIds || []);
      const allKeys = await new Promise((resolve) => {
        try {
          const tx = db.transaction(PHOTO_STORE_NAME, "readonly");
          const req = tx.objectStore(PHOTO_STORE_NAME).getAllKeys();
          req.onsuccess = () => resolve(Array.isArray(req.result) ? req.result : []);
          req.onerror = () => resolve([]);
        } catch (_err) {
          resolve([]);
        }
      });
      const orphanIds = allKeys.filter((k) => !keep.has(k));
      if (orphanIds.length > 0) {
        await deleteHistoryPhotos(orphanIds);
      }
    } catch (_err) {
      // Ignora errores de mantenimiento en IndexedDB
    }
  }

  function replaceCurrentPhotos(files = []) {
    state.photos.forEach((item) => {
      if (item && item.url) {
        URL.revokeObjectURL(item.url);
      }
    });
    closePhotoLightbox();
    state.photos = (files || []).slice(0, state.maxFiles).map((file) => ({
      file,
      url: URL.createObjectURL(file),
    }));
    clearError();
    renderPhotoPreviews();
  }

  function removePhotoAt(index) {
    if (index < 0 || index >= state.photos.length) return;
    state.photoRestoreToken += 1;
    setHistoryPhotosHint("");
    const [removed] = state.photos.splice(index, 1);
    if (removed && removed.url) {
      URL.revokeObjectURL(removed.url);
    }
    clearError();
    renderPhotoPreviews();

    if (isPhotoLightboxOpen()) {
      if (state.photos.length === 0) {
        closePhotoLightbox();
      } else {
        if (index < state.lightboxIndex) {
          state.lightboxIndex -= 1;
        }
        state.lightboxIndex = Math.min(state.lightboxIndex, state.photos.length - 1);
        renderPhotoLightbox();
      }
    }
  }

  function renderPhotoPreviews() {
    els.photoCounter.textContent = `${state.photos.length} / ${state.maxFiles} fotos`;
    els.previewGrid.replaceChildren();

    if (els.clearPhotosBtn) {
      els.clearPhotosBtn.classList.toggle("hidden", state.photos.length === 0);
    }

    if (state.photos.length === 0) {
      els.previewGrid.classList.add("hidden");
      return;
    }

    els.previewGrid.classList.remove("hidden");
    const total = state.photos.length;
    state.photos.forEach((item, index) => {
      const card = document.createElement("div");
      card.className = "relative group rounded-xl overflow-hidden border border-slate-200 aspect-square bg-slate-100";

      const zoomBtn = document.createElement("button");
      zoomBtn.type = "button";
      zoomBtn.setAttribute("aria-label", `Ampliar foto ${index + 1} de ${total}`);
      zoomBtn.title = "Clic para ampliar";
      zoomBtn.className =
        "w-full h-full block cursor-zoom-in focus:outline-none focus:ring-2 focus:ring-inset focus:ring-[#588157]";
      zoomBtn.addEventListener("click", () => openPhotoLightbox(index));

      const img = document.createElement("img");
      img.src = item.url;
      img.alt = `Foto ${index + 1}`;
      img.className = "w-full h-full object-cover group-hover:scale-105 transition duration-200";
      zoomBtn.appendChild(img);

      const zoomBadge = document.createElement("span");
      zoomBadge.setAttribute("aria-hidden", "true");
      zoomBadge.className =
        "pointer-events-none absolute bottom-1.5 left-1.5 h-6 w-6 rounded-full bg-slate-900/75 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition";
      zoomBadge.innerHTML =
        '<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="m21 21-4.35-4.35m0 0A7.5 7.5 0 1 0 6.04 6.04a7.5 7.5 0 0 0 10.61 10.61ZM10.5 7.5v6m-3-3h6" /></svg>';

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.setAttribute("aria-label", `Eliminar foto ${index + 1}`);
      removeBtn.textContent = "×";
      removeBtn.className =
        "z-10 absolute top-1.5 right-1.5 h-6 w-6 rounded-full bg-slate-900/80 text-white text-sm leading-none flex items-center justify-center hover:bg-rose-600 transition";
      removeBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        removePhotoAt(index);
      });

      card.appendChild(zoomBtn);
      card.appendChild(zoomBadge);
      card.appendChild(removeBtn);
      els.previewGrid.appendChild(card);
    });
  }

  function addFiles(fileList) {
    state.photoRestoreToken += 1;
    setHistoryPhotosHint("");
    clearError();
    const incoming = Array.from(fileList || []);
    for (const file of incoming) {
      if (state.photos.length >= state.maxFiles) {
        showError(`Solo puedes adjuntar un máximo de ${state.maxFiles} fotografías por tasación.`);
        break;
      }
      if (!file.type.startsWith("image/")) {
        showError(`El archivo "${file.name}" no parece una imagen válida.`);
        continue;
      }
      if (file.size > state.maxSizeBytes) {
        showError(`La imagen "${file.name}" supera el límite de ${state.maxSizeMb} MB.`);
        continue;
      }
      state.photos.push({
        file,
        url: URL.createObjectURL(file),
      });
    }
    renderPhotoPreviews();
  }

  function renderTagList(container, items, emptyFallback, badgeColorClass) {
    container.replaceChildren();
    const entries = items && items.length > 0 ? items : [emptyFallback];
    entries.forEach((txt) => {
      const li = document.createElement("li");
      li.className = `px-3 py-2 rounded-lg border ${badgeColorClass}`;
      li.textContent = txt;
      container.appendChild(li);
    });
  }

  function renderTabularFactors(factors) {
    els.tabularFactorsList.replaceChildren();
    if (!factors || factors.length === 0) {
      els.tabularFactorsCard.classList.add("hidden");
      return;
    }
    els.tabularFactorsCard.classList.remove("hidden");

    factors.forEach((item) => {
      const positive = item.impacto_eur >= 0;
      const sign = positive ? "+" : "";
      const pill = document.createElement("span");
      pill.className = positive
        ? "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#A3B18A] bg-[#F5F4EF] text-[#344E41] text-xs font-medium"
        : "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-rose-200 bg-rose-50 text-rose-900 text-xs font-medium";
      pill.textContent = `${item.factor}: ${sign}${formatEur(item.impacto_eur)} (${sign}${item.impacto_pct} %)`;
      els.tabularFactorsList.appendChild(pill);
    });
  }

  function renderComparables(comparables) {
    els.comparablesBody.replaceChildren();
    if (!comparables || comparables.length === 0) {
      els.comparablesCard.classList.add("hidden");
      return;
    }
    els.comparablesCard.classList.remove("hidden");

    comparables.forEach((comp) => {
      const tr = document.createElement("tr");
      tr.className = "hover:bg-[#F5F4EF]/80";

      const headCells = [
        { text: comp.micro_barrio || comp.distrito, cls: "py-2.5 pr-3 font-medium text-[#344E41]" },
        { text: comp.tipo_vivienda, cls: "py-2.5 pr-3" },
      ];
      headCells.forEach((c) => {
        const td = document.createElement("td");
        td.className = c.cls;
        td.textContent = c.text;
        tr.appendChild(td);
      });

      const estadoTd = document.createElement("td");
      estadoTd.className = "py-2.5 pr-3";
      if (comp.estado) {
        const estadoBadge = document.createElement("span");
        if (comp.estado === "Obra nueva") {
          estadoBadge.className =
            "inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200";
        } else if (comp.estado === "A reformar") {
          estadoBadge.className =
            "inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200";
        } else {
          estadoBadge.className =
            "inline-block whitespace-nowrap px-2 py-0.5 rounded-full text-[11px] font-medium bg-[#F5F4EF] text-[#344E41] border border-[#DAD7CD]";
        }
        estadoBadge.textContent = comp.estado;
        estadoTd.appendChild(estadoBadge);
      } else {
        estadoTd.className = "py-2.5 pr-3 text-slate-400";
        estadoTd.textContent = "—";
      }
      tr.appendChild(estadoTd);

      const tailCells = [
        { text: `${comp.metros_cuadrados}`, cls: "py-2.5 pr-3" },
        { text: `${comp.habitaciones}/${comp.banos}`, cls: "py-2.5 pr-3" },
        { text: `${comp.planta}`, cls: "py-2.5 pr-3" },
        { text: formatEur(comp.precio_estimado), cls: "py-2.5 pr-3 font-semibold text-[#344E41]" },
        { text: `${comp.precio_m2.toLocaleString("es-ES")} €`, cls: "py-2.5 pr-3" },
      ];

      tailCells.forEach((c) => {
        const td = document.createElement("td");
        td.className = c.cls;
        td.textContent = c.text;
        tr.appendChild(td);
      });

      const simTd = document.createElement("td");
      simTd.className = "py-2.5 text-right";
      const badge = document.createElement("span");
      badge.className =
        "inline-block px-2 py-0.5 rounded-full text-[11px] font-semibold bg-[#A3B18A]/25 text-[#344E41] border border-[#A3B18A]/70";
      badge.textContent = `${comp.similitud_pct} %`;
      simTd.appendChild(badge);
      tr.appendChild(simTd);

      els.comparablesBody.appendChild(tr);
    });
  }

  function renderNeighbors(neighbors) {
    if (!els.neighborsCard || !els.neighborsBody) return;
    els.neighborsBody.replaceChildren();
    if (!neighbors || neighbors.length === 0) {
      els.neighborsCard.classList.add("hidden");
      return;
    }
    els.neighborsCard.classList.remove("hidden");

    neighbors.forEach((nb) => {
      const tr = document.createElement("tr");
      tr.className = "hover:bg-[#F5F4EF]/80";

      const cells = [
        { text: nb.municipio, cls: "py-2.5 pr-3 font-medium text-[#344E41]" },
        { text: nb.comarca, cls: "py-2.5 pr-3 text-slate-600" },
        { text: `${nb.distancia_km.toFixed(1)} km`, cls: "py-2.5 pr-3 text-right" },
        { text: `${nb.mediana_m2.toLocaleString("es-ES")} €/m²`, cls: "py-2.5 pr-3 text-right font-semibold text-[#344E41]" },
      ];
      cells.forEach((c) => {
        const td = document.createElement("td");
        td.className = c.cls;
        td.textContent = c.text;
        tr.appendChild(td);
      });

      const diffTd = document.createElement("td");
      diffTd.className = "py-2.5 text-right";
      const badge = document.createElement("span");
      const sign = nb.diferencia_pct > 0 ? "+" : "";
      badge.className =
        nb.diferencia_pct >= 0
          ? "inline-block px-2 py-0.5 rounded-full text-[11px] font-semibold bg-[#A3B18A]/25 text-[#344E41] border border-[#A3B18A]/70"
          : "inline-block px-2 py-0.5 rounded-full text-[11px] font-medium bg-[#F5F4EF] text-slate-700 border border-[#DAD7CD]";
      badge.textContent = `${sign}${nb.diferencia_pct} %`;
      diffTd.appendChild(badge);
      tr.appendChild(diffTd);

      els.neighborsBody.appendChild(tr);
    });
  }

  function loadHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_STORAGE_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch (_err) {
      return [];
    }
  }

  function saveHistory() {
    try {
      localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(state.history));
    } catch (_err) {
      // Ignora cuotas de almacenamiento privadas
    }
  }

  function addToHistory(appraisal, photos = []) {
    const p = appraisal.propiedad;
    const v = appraisal.valoracion;
    const pMuni = p.municipio || "Madrid";
    const sameZone =
      (state.location.municipio || "Madrid") === pMuni &&
      state.location.distrito === p.barrio &&
      (!p.micro_barrio || !state.location.micro_barrio || state.location.micro_barrio === p.micro_barrio);
    const locationSnapshot = {
      municipio: pMuni,
      distrito: p.barrio,
      micro_barrio: pMuni === "Madrid" ? p.micro_barrio || "" : "",
      barrio_oficial: sameZone
        ? state.location.barrio_oficial || p.micro_barrio || ""
        : p.micro_barrio || "",
      comarca: sameZone ? state.location.comarca || "" : "",
      confianza: v.nivel_confianza || (sameZone ? state.location.confianza || "" : ""),
      address: sameZone ? state.location.address || "" : "",
      lat: sameZone && state.location.lat !== null ? Number(state.location.lat) : null,
      lon: sameZone && state.location.lon !== null ? Number(state.location.lon) : null,
    };

    const fingerprint = JSON.stringify([
      pMuni,
      p.barrio,
      p.micro_barrio || "",
      locationSnapshot.address,
      p.tipo_vivienda,
      p.metros_cuadrados,
      p.metros_parcela || 0,
      p.habitaciones,
      p.planta,
      Boolean(p.urbanizacion),
      Boolean(p.piscina),
      p.detalles_adicionales || "",
      v.precio_ajustado,
    ]);

    const photoList = Array.isArray(photos) ? photos : [];
    const removedIds = [];
    const filtered = [];
    state.history.forEach((entry) => {
      if (entry.fingerprint === fingerprint) {
        removedIds.push(entry.id);
      } else {
        filtered.push(entry);
      }
    });

    const newId = Date.now();
    filtered.unshift({
      id: newId,
      fingerprint,
      savedAt: new Date().toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" }),
      photoCount: photoList.length,
      hasSavedPhotos: photoList.length > 0,
      location: locationSnapshot,
      appraisal,
    });

    const trimmed = filtered.slice(0, MAX_HISTORY_ITEMS);
    filtered.slice(MAX_HISTORY_ITEMS).forEach((dropped) => {
      removedIds.push(dropped.id);
    });

    state.history = trimmed;
    saveHistory();
    renderHistory();

    if (removedIds.length > 0) {
      deleteHistoryPhotos(removedIds);
    }
    if (photoList.length > 0) {
      saveHistoryPhotos(newId, photoList);
    }
  }

  function restoreHistoryEntry(entry) {
    const p = entry.appraisal?.propiedad;
    if (!p) return;

    const restoreToken = ++state.photoRestoreToken;
    setHistoryPhotosHint("");
    replaceCurrentPhotos([]);

    loadHistoryPhotos(entry.id).then((restoredFiles) => {
      if (restoreToken !== state.photoRestoreToken) return;
      if (restoredFiles.length > 0) {
        replaceCurrentPhotos(restoredFiles);
      } else {
        setHistoryPhotosHint(
          "Esta tasación se guardó sin copia local de sus fotos. Sube las fotos de esta vivienda si quieres volver a tasarla."
        );
      }
    });

    if (els.tipoVivienda) els.tipoVivienda.value = p.tipo_vivienda;
    if (els.metros) els.metros.value = p.metros_cuadrados;
    if (els.metrosParcela) els.metrosParcela.value = p.metros_parcela || 0;
    if (els.habitaciones) els.habitaciones.value = p.habitaciones;
    if (els.banos) els.banos.value = p.banos;
    if (els.planta) els.planta.value = p.planta;
    if (els.detallesAdicionales) {
      els.detallesAdicionales.value = p.detalles_adicionales || "";
      updateDetallesCounter();
    }

    Object.keys(state.toggles).forEach((key) => {
      state.toggles[key] = Boolean(p[key]);
    });
    syncContextualFormFields();

    const savedLoc = entry.location || null;
    const municipio = (savedLoc && savedLoc.municipio) || p.municipio || "Madrid";
    const distrito = (savedLoc && savedLoc.distrito) || p.barrio || municipio;
    const microBarrio =
      municipio === "Madrid" ? (savedLoc ? savedLoc.micro_barrio || "" : p.micro_barrio || "") : "";
    const barrioOficial =
      municipio === "Madrid" ? (savedLoc && savedLoc.barrio_oficial) || microBarrio || "" : "";
    const address = (savedLoc && savedLoc.address) || "";
    const rawLat = savedLoc && savedLoc.lat !== null && savedLoc.lat !== undefined ? Number(savedLoc.lat) : null;
    const rawLon = savedLoc && savedLoc.lon !== null && savedLoc.lon !== undefined ? Number(savedLoc.lon) : null;
    const hasCoords = rawLat !== null && rawLon !== null && Number.isFinite(rawLat) && Number.isFinite(rawLon);

    hideAddressSuggestions();
    if (els.addressInput) {
      els.addressInput.value = address;
    }
    if (els.addressClearBtn) {
      els.addressClearBtn.classList.toggle("hidden", !address);
    }

    if (distrito) {
      setSelectedLocation({
        municipio,
        distrito,
        micro_barrio: microBarrio,
        barrio_oficial: barrioOficial,
        comarca: (savedLoc && savedLoc.comarca) || "",
        confianza: (savedLoc && savedLoc.confianza) || entry.appraisal?.valoracion?.nivel_confianza || "",
        address,
        lat: hasCoords ? rawLat : null,
        lon: hasCoords ? rawLon : null,
        focusDistrict: municipio === "Madrid",
        flyTo: hasCoords,
        openPinTooltip: hasCoords && Boolean(address),
      });
      if (municipio !== "Madrid" && !hasCoords) {
        focusMunicipalityOnMap(municipio);
      }
    }
    syncContextualFormFields();

    renderAppraisalResult(entry.appraisal, { recordHistory: false });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function renderHistory() {
    const validIds = new Set(state.history.map((e) => e.id));
    state.compareIds = state.compareIds.filter((id) => validIds.has(id));

    const canCompare = state.history.length >= 2;
    const selectedTwo = state.compareIds.length === 2;
    if (els.openCompareModalBtn) {
      els.openCompareModalBtn.classList.toggle("hidden", !canCompare);
    }
    if (els.headerCompareLabel) {
      els.headerCompareLabel.textContent = selectedTwo
        ? "Comparar A vs B"
        : `Comparar (${state.history.length})`;
    }
    if (els.historyCompareBtn) {
      els.historyCompareBtn.classList.toggle("hidden", !canCompare);
      const span = els.historyCompareBtn.querySelector("span");
      if (span) {
        span.textContent = selectedTwo ? "Comparar A vs B" : "Comparar viviendas";
      }
    }

    els.historyList.replaceChildren();
    if (!state.history.length) {
      els.historyCard.classList.add("hidden");
      return;
    }
    els.historyCard.classList.remove("hidden");

    state.history.forEach((entry, idx) => {
      const p = entry.appraisal.propiedad;
      const v = entry.appraisal.valoracion;
      const pMuni = p.municipio || "Madrid";
      const row = document.createElement("div");
      row.className =
        "flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#DAD7CD] bg-[#F5F4EF]/80 px-3.5 py-2.5 text-xs";

      const info = document.createElement("div");
      info.className = "min-w-0";
      const title = document.createElement("p");
      title.className = "font-semibold text-[#344E41]";
      const zone =
        pMuni === "Madrid"
          ? p.micro_barrio
            ? `${p.micro_barrio} (${p.barrio})`
            : p.barrio
          : pMuni;
      title.textContent = `${p.tipo_vivienda} · ${zone} · ${p.metros_cuadrados} m²`;
      info.appendChild(title);

      if (entry.location?.address) {
        const addrEl = document.createElement("p");
        addrEl.className = "text-[11px] font-medium text-[#588157] mt-0.5 truncate";
        addrEl.textContent = entry.location.address;
        info.appendChild(addrEl);
      }

      const sub = document.createElement("p");
      sub.className = "text-slate-600 mt-0.5";
      const nPhotos = entry.photoCount || v.num_fotos_analizadas || 0;
      const photosLabel = nPhotos > 0 ? ` · ${nPhotos} fotos` : "";
      sub.textContent =
        `${formatEur(v.precio_ajustado)} (${v.precio_m2_estimado.toLocaleString("es-ES")} €/m²) · ` +
        `Score ${v.score_visual_ponderado}/10${photosLabel} · ${entry.savedAt}`;

      info.appendChild(sub);

      const actions = document.createElement("div");
      actions.className = "flex items-center gap-1.5";

      if (canCompare) {
        const cmpIdx = state.compareIds.indexOf(entry.id);
        const cmpBtn = document.createElement("button");
        cmpBtn.type = "button";
        if (cmpIdx === 0) {
          cmpBtn.className =
            "px-2.5 py-1 rounded-lg bg-[#344E41] text-white font-semibold transition";
          cmpBtn.textContent = "A ✓";
        } else if (cmpIdx === 1) {
          cmpBtn.className =
            "px-2.5 py-1 rounded-lg bg-[#588157] text-white font-semibold transition";
          cmpBtn.textContent = "B ✓";
        } else {
          cmpBtn.className =
            "px-2.5 py-1 rounded-lg border border-[#DAD7CD] bg-white hover:bg-[#EDF4EB] text-[#344E41] font-medium transition";
          cmpBtn.textContent = "Comparar";
        }
        cmpBtn.addEventListener("click", () => {
          const existingIdx = state.compareIds.indexOf(entry.id);
          if (existingIdx !== -1) {
            state.compareIds.splice(existingIdx, 1);
          } else if (state.compareIds.length < 2) {
            state.compareIds.push(entry.id);
          } else {
            state.compareIds = [state.compareIds[1], entry.id];
          }
          renderHistory();
        });
        actions.appendChild(cmpBtn);
      }

      const loadBtn = document.createElement("button");
      loadBtn.type = "button";
      loadBtn.className =
        "px-2.5 py-1 rounded-lg bg-[#588157] hover:bg-[#3A5A40] text-white font-medium transition";
      loadBtn.textContent = "Ver";
      loadBtn.addEventListener("click", () => {
        restoreHistoryEntry(entry);
      });

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.setAttribute("aria-label", "Eliminar del historial");
      delBtn.className =
        "h-6 w-6 rounded-lg border border-slate-200 bg-white hover:bg-rose-50 hover:text-rose-600 text-slate-500 flex items-center justify-center transition";
      delBtn.textContent = "×";
      delBtn.addEventListener("click", () => {
        const removedId = state.history[idx]?.id;
        state.history.splice(idx, 1);
        state.compareIds = state.compareIds.filter((id) => id !== removedId);
        saveHistory();
        if (removedId !== undefined) {
          deleteHistoryPhotos([removedId]);
        }
        renderHistory();
        if (els.compareModal && !els.compareModal.classList.contains("hidden")) {
          if (state.history.length < 2) {
            closeCompareModal();
          } else {
            openCompareModal();
          }
        }
      });

      actions.appendChild(loadBtn);
      actions.appendChild(delBtn);

      row.appendChild(info);
      row.appendChild(actions);
      els.historyList.appendChild(row);
    });
  }

  function renderAppraisalResult(data, options = { recordHistory: true }) {
    state.lastAppraisal = data;
    const { propiedad: p, valoracion: v, analisis_visual: vis, fotos_analizadas: nFotos } = data;

    els.emptyState.classList.add("hidden");
    els.resultsPanel.classList.remove("hidden");

    // Banner modo demo / aviso de respaldo
    if (vis.warning || vis.mode === "demo") {
      els.warningBanner.classList.remove("hidden");
      const isLiveFailover = vis.mode !== "demo" && Boolean(vis.warning);
      els.warningBanner.className = isLiveFailover
        ? "rounded-xl border border-sky-200 bg-sky-50 text-sky-900 px-4 py-3 text-xs"
        : "rounded-xl border border-amber-200 bg-amber-50 text-amber-900 px-4 py-3 text-xs";
      els.warningBanner.textContent = vis.warning
        ? vis.warning
        : "Modo Demo Local activo: no se detectó ninguna clave API válida en .env, por lo que las puntuaciones visuales se calcularon con heurística local sobre las imágenes.";
    } else {
      els.warningBanner.classList.add("hidden");
    }

    if (els.coverageNoteBanner) {
      if (v.nota_cobertura) {
        els.coverageNoteBanner.textContent = v.nota_cobertura;
        els.coverageNoteBanner.classList.remove("hidden");
      } else {
        els.coverageNoteBanner.textContent = "";
        els.coverageNoteBanner.classList.add("hidden");
      }
    }

    const pMuni = p.municipio || "Madrid";
    const ubicacionTxt =
      pMuni === "Madrid"
        ? p.micro_barrio
          ? `${p.micro_barrio} (${p.barrio})`
          : p.barrio
        : `${pMuni} (C. de Madrid)`;
    if (p.tipo_vivienda === "Casa o chalet") {
      const parcelaTxt =
        p.metros_parcela && Number(p.metros_parcela) > 0
          ? ` · Parcela ${Math.round(Number(p.metros_parcela))} m²`
          : "";
      els.propertySummary.textContent = `${p.tipo_vivienda} · ${ubicacionTxt} · ${p.metros_cuadrados} m²${parcelaTxt} · ${p.habitaciones} hab`;
    } else {
      const ascTxt = p.ascensor ? "con ascensor" : "sin ascensor";
      els.propertySummary.textContent = `${p.tipo_vivienda} · ${ubicacionTxt} · ${p.metros_cuadrados} m² · ${p.habitaciones} hab · Planta ${p.planta} (${ascTxt})`;
    }

    if (els.confidencePill) {
      els.confidencePill.textContent = "Estimación orientativa";
      els.confidencePill.className =
        "text-xs font-semibold px-2.5 py-1 rounded-full bg-[#A3B18A]/25 text-[#F6F5F0] border border-[#A3B18A]/40";
    }

    if (v.comparativa_barrio_pct !== null && v.comparativa_barrio_pct !== undefined && v.mediana_barrio_m2) {
      els.comparisonPill.classList.remove("hidden");
      const sign = v.comparativa_barrio_pct >= 0 ? "+" : "";
      const refName = pMuni === "Madrid" ? p.micro_barrio || p.barrio : pMuni;
      els.comparisonPill.textContent = `${sign}${v.comparativa_barrio_pct} % vs mediana ${refName} (${v.mediana_barrio_m2.toLocaleString("es-ES")} €/m²)`;
      els.comparisonPill.className =
        v.comparativa_barrio_pct >= 0
          ? "text-xs font-semibold px-2.5 py-1 rounded-full bg-[#588157]/45 text-[#DAD7CD] border border-[#A3B18A]/40"
          : "text-xs font-semibold px-2.5 py-1 rounded-full bg-amber-500/20 text-amber-200";
    } else {
      els.comparisonPill.classList.add("hidden");
    }

    els.resultRange.textContent = `${formatEur(v.rango_min)} – ${formatEur(v.rango_max)}`;
    els.resultCentral.textContent = formatEur(v.precio_ajustado);
    els.resultM2.textContent = `${v.precio_m2_estimado.toLocaleString("es-ES")} €/m²`;
    els.resultM2Range.textContent = `${v.precio_m2_rango_min.toLocaleString("es-ES")} – ${v.precio_m2_rango_max.toLocaleString("es-ES")} €/m²`;

    // Pasos
    els.stepBasePrice.textContent = formatEur(v.precio_base);
    const factorSuffix =
      v.factor_actualizacion_mercado && v.factor_actualizacion_mercado !== 1
        ? ` · mercado ×${v.factor_actualizacion_mercado}`
        : "";
    els.stepBaseM2.textContent = `${v.precio_m2_base.toLocaleString("es-ES")} €/m² base${factorSuffix}`;

    const pctSign = v.ajuste_visual_pct > 0 ? "+" : "";
    const eurSign = v.ajuste_visual_eur > 0 ? "+" : "";
    els.stepVisualPct.textContent = `${pctSign}${v.ajuste_visual_pct} %`;
    els.stepVisualPct.className =
      "text-lg font-bold mt-1 " +
      (v.ajuste_visual_pct > 0
        ? "text-emerald-600"
        : v.ajuste_visual_pct < 0
        ? "text-rose-600"
        : "text-slate-900");
    els.stepVisualEur.textContent = `${eurSign}${formatEur(v.ajuste_visual_eur)} sobre base`;

    els.stepBandPct.textContent = `±${v.banda_incertidumbre_pct} %`;
    els.stepPhotosCount.textContent = `${nFotos} foto(s) analizada(s)`;

    renderTabularFactors(v.factores_precio_base);

    const providerLabels = {
      openrouter: "OpenRouter",
      gemini: "Gemini API",
      openai: "OpenAI",
      anthropic: "Claude",
      demo: "Modo Demo Local",
    };

    // Visión
    els.visionModelCaption.textContent =
      vis.mode === "demo"
        ? `Motor local: ${vis.model_used}`
        : `${providerLabels[vis.mode] || vis.mode}: ${vis.model_used}`;
    els.visionEstadoPill.textContent = vis.estado_general;
    els.visionWeightedScore.textContent = `Score ${v.score_visual_ponderado} / 10`;

    els.scoreReformaVal.textContent = `${vis.reforma} / 10`;
    els.scoreCalidadesVal.textContent = `${vis.calidades} / 10`;
    els.scoreLuminosidadVal.textContent = `${vis.luminosidad} / 10`;

    els.barReforma.style.width = `${vis.reforma * 10}%`;
    els.barCalidades.style.width = `${vis.calidades * 10}%`;
    els.barLuminosidad.style.width = `${vis.luminosidad * 10}%`;

    els.visionJustification.textContent = vis.justificacion;

    renderTagList(
      els.strengthsList,
      vis.puntos_fuertes,
      "Sin puntos destacados adicionales.",
      "bg-[#F5F4EF] border-[#A3B18A]/70 text-[#344E41]"
    );
    renderTagList(
      els.improvementsList,
      vis.puntos_mejora,
      "Sin mejoras prioritarias detectadas.",
      "bg-amber-50 border-amber-200 text-amber-900"
    );

    // Testigos comparables reales o municipios vecinos
    renderComparables(data.comparables || []);
    renderNeighbors(data.municipios_vecinos || []);

    if (options.recordHistory) {
      addToHistory(data, options.photos || []);
    }
  }

  function renderModelModal() {
    const model = state.modelMeta;
    if (!model) return;

    els.modalDatasetSubtitle.textContent =
      model.dataset_year_note || `Fuente: ${model.dataset_source || "dataset tabular"}`;

    // KPIs
    els.modalKpis.replaceChildren();
    const kpiItems = [
      { label: "Viviendas reales", value: (model.total_rows || 0).toLocaleString("es-ES") },
      {
        label: "Cobertura",
        value: `${model.n_districts || 20} distritos · ${model.n_neighborhoods || 0} barrios`,
      },
      {
        label: "R² test / CV 5-Fold",
        value: `${model.metrics?.test_r2 ?? "-"} / ${model.metrics?.cv5_r2 ?? "-"}`,
      },
      {
        label: "MedAPE · Mercado",
        value: `${model.metrics?.test_medape_pct ?? "-"} % · ×${model.market_update_factor ?? 1}`,
      },
    ];
    kpiItems.forEach((item) => {
      const card = document.createElement("div");
      card.className = "rounded-xl border border-[#DAD7CD] bg-[#F5F4EF] p-3";
      const lbl = document.createElement("p");
      lbl.className = "text-[11px] font-medium text-slate-500";
      lbl.textContent = item.label;
      const val = document.createElement("p");
      val.className = "text-sm font-bold text-[#344E41] mt-0.5";
      val.textContent = item.value;
      card.appendChild(lbl);
      card.appendChild(val);
      els.modalKpis.appendChild(card);
    });

    // Benchmark table
    els.modalBenchmarkBody.replaceChildren();
    (model.benchmark || []).forEach((row) => {
      const tr = document.createElement("tr");
      const isWinner = String(row.modelo || "").includes("XGBoost");
      tr.className = isWinner ? "bg-[#A3B18A]/25 font-semibold text-[#344E41]" : "";

      const vals = [
        row.modelo,
        String(row.r2),
        `${row.mape_pct} %`,
        `${row.medape_pct} %`,
        formatEur(row.mae_eur),
      ];
      vals.forEach((v) => {
        const td = document.createElement("td");
        td.className = "py-2.5 px-3";
        td.textContent = v;
        tr.appendChild(td);
      });
      els.modalBenchmarkBody.appendChild(tr);
    });

    // Feature importances
    els.modalImportancesList.replaceChildren();
    (model.feature_importances || []).slice(0, 7).forEach((item) => {
      const wrapper = document.createElement("div");
      const header = document.createElement("div");
      header.className = "flex justify-between text-xs mb-1";
      const nameSpan = document.createElement("span");
      nameSpan.className = "text-slate-700 font-medium";
      nameSpan.textContent = item.grupo;
      const pctSpan = document.createElement("span");
      pctSpan.className = "font-semibold text-slate-900";
      pctSpan.textContent = `${item.importancia_pct} %`;
      header.appendChild(nameSpan);
      header.appendChild(pctSpan);

      const track = document.createElement("div");
      track.className = "h-2 rounded-full bg-[#DAD7CD]/45 overflow-hidden";
      const fill = document.createElement("div");
      fill.className = "h-full rounded-full bg-[#588157]";
      fill.style.width = `${Math.min(100, Math.max(2, item.importancia_pct))}%`;
      track.appendChild(fill);

      wrapper.appendChild(header);
      wrapper.appendChild(track);
      els.modalImportancesList.appendChild(wrapper);
    });
  }

  async function openModelModal() {
    if (!state.modelMeta) {
      try {
        const res = await fetch("/api/metadata");
        if (res.ok) {
          const meta = await res.json();
          state.modelMeta = meta.model || null;
        }
      } catch (_err) {
        // Muestra modal incluso si falla la recarga
      }
    }
    renderModelModal();
    els.modelModal.classList.remove("hidden");
  }

  function closeModelModal() {
    els.modelModal.classList.add("hidden");
  }

  async function downloadPdfForAppraisal(
    appraisal,
    btnEl = els.downloadPdfBtn,
    labelEl = els.downloadPdfLabel,
    defaultLabel = "Descargar informe PDF"
  ) {
    if (!appraisal) return;
    if (btnEl) btnEl.disabled = true;
    if (labelEl) labelEl.textContent = "Generando PDF...";

    try {
      const response = await fetch("/api/report/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(appraisal),
      });
      if (!response.ok) {
        showError("No se pudo generar el informe PDF.");
        return;
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      const p = appraisal.propiedad;
      const rawZone =
        p.micro_barrio || ((p.municipio || "Madrid") === "Madrid" ? p.barrio : p.municipio);
      const zone = rawZone
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "_")
        .replace(/^_+|_+$/g, "");
      a.href = url;
      a.download = `calcasa_${zone || "madrid"}_${Math.round(p.metros_cuadrados)}m2.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (_err) {
      showError("Error de red al descargar el informe PDF.");
    } finally {
      if (btnEl) btnEl.disabled = false;
      if (labelEl) labelEl.textContent = defaultLabel;
    }
  }

  async function downloadPdfReport() {
    await downloadPdfForAppraisal(
      state.lastAppraisal,
      els.downloadPdfBtn,
      els.downloadPdfLabel,
      "Descargar informe PDF"
    );
  }

  function formatEntryZone(entry) {
    const p = entry.appraisal.propiedad;
    const pMuni = p.municipio || "Madrid";
    if (pMuni === "Madrid") {
      return p.micro_barrio ? `${p.micro_barrio} (${p.barrio})` : p.barrio;
    }
    return pMuni;
  }

  function formatHistoryOptionLabel(entry, prefix) {
    const p = entry.appraisal.propiedad;
    const zone = formatEntryZone(entry);
    const shortAddr = entry.location?.address
      ? ` · ${String(entry.location.address).split(",")[0].trim()}`
      : "";
    return `${prefix}: ${p.tipo_vivienda} · ${zone}${shortAddr} · ${p.metros_cuadrados} m²`;
  }

  function buildCompareColumn(entry, otherEntry, slotLetter) {
    const p = entry.appraisal.propiedad;
    const v = entry.appraisal.valoracion;
    const vis = entry.appraisal.analisis_visual;
    const otherP = otherEntry.appraisal.propiedad;
    const otherV = otherEntry.appraisal.valoracion;

    const col = document.createElement("div");
    col.className = "flex flex-col gap-3.5 h-full";

    // 1. Tarjeta Hero verde pino
    const hero = document.createElement("div");
    hero.className = "bg-[#344E41] text-white rounded-2xl p-4 sm:p-5 space-y-2.5 shadow-sm";

    const zone = formatEntryZone(entry);
    const topMeta = document.createElement("div");
    topMeta.className = "flex flex-wrap items-center justify-between gap-2";

    const slotBadge = document.createElement("span");
    slotBadge.className =
      "text-[11px] font-bold uppercase tracking-wide px-2.5 py-0.5 rounded-full bg-[#A3B18A]/25 text-[#F6F5F0] border border-[#A3B18A]/45";
    slotBadge.textContent = `Vivienda ${slotLetter}`;
    topMeta.appendChild(slotBadge);

    const subtitle = document.createElement("span");
    subtitle.className = "text-xs text-[#DAD7CD] font-medium truncate";
    subtitle.textContent = `${p.tipo_vivienda} · ${zone} · ${p.metros_cuadrados} m² · ${p.habitaciones} hab`;
    topMeta.appendChild(subtitle);
    hero.appendChild(topMeta);

    if (entry.location?.address) {
      const addr = document.createElement("p");
      addr.className = "text-[11px] text-[#A3B18A] truncate";
      addr.textContent = entry.location.address;
      hero.appendChild(addr);
    }

    const priceVal = document.createElement("p");
    priceVal.className = "text-2xl sm:text-3xl font-bold tracking-tight";
    priceVal.textContent = formatEur(v.precio_ajustado);
    hero.appendChild(priceVal);

    const rangeTxt = document.createElement("p");
    rangeTxt.className = "text-xs text-[#DAD7CD]";
    rangeTxt.textContent = `Rango: ${formatEur(v.rango_min)} – ${formatEur(v.rango_max)} (±${v.banda_incertidumbre_pct} %)`;
    hero.appendChild(rangeTxt);

    const bottomRow = document.createElement("div");
    bottomRow.className =
      "pt-2.5 border-t border-white/15 flex flex-wrap items-center justify-between gap-2 text-xs";

    const m2Left = document.createElement("div");
    m2Left.className = "flex items-center gap-2";
    const m2Val = document.createElement("span");
    m2Val.className = "font-bold text-white";
    m2Val.textContent = `${v.precio_m2_estimado.toLocaleString("es-ES")} €/m²`;
    m2Left.appendChild(m2Val);

    if (v.precio_m2_estimado < otherV.precio_m2_estimado) {
      const bestM2 = document.createElement("span");
      bestM2.className =
        "text-[11px] font-semibold px-2 py-0.5 rounded-full bg-[#A3B18A] text-[#344E41]";
      bestM2.textContent = "Mejor €/m²";
      m2Left.appendChild(bestM2);
    }
    bottomRow.appendChild(m2Left);

    if (v.comparativa_barrio_pct !== null && v.comparativa_barrio_pct !== undefined) {
      const compSpan = document.createElement("span");
      const sign = v.comparativa_barrio_pct >= 0 ? "+" : "";
      compSpan.className = "text-[11px] text-[#DAD7CD]";
      compSpan.textContent = `${sign}${v.comparativa_barrio_pct} % vs su zona`;
      bottomRow.appendChild(compSpan);
    }

    hero.appendChild(bottomRow);
    col.appendChild(hero);

    // 2. Tarjeta blanca de detalle y acciones
    const detail = document.createElement("div");
    detail.className =
      "bg-white rounded-2xl border border-[#DAD7CD] p-4 sm:p-5 space-y-4 flex-1 flex flex-col justify-between";

    const upper = document.createElement("div");
    upper.className = "space-y-4";

    // Mini desglose ML + Visual
    const splitBox = document.createElement("div");
    splitBox.className = "grid grid-cols-2 gap-2.5";

    const baseCard = document.createElement("div");
    baseCard.className = "rounded-xl bg-[#F5F4EF] border border-[#DAD7CD]/70 px-3 py-2";
    const baseLbl = document.createElement("p");
    baseLbl.className = "text-[11px] text-slate-500";
    baseLbl.textContent = "Precio base ML";
    const baseNum = document.createElement("p");
    baseNum.className = "text-xs sm:text-sm font-bold text-[#344E41] mt-0.5";
    baseNum.textContent = formatEur(v.precio_base);
    baseCard.appendChild(baseLbl);
    baseCard.appendChild(baseNum);

    const visCard = document.createElement("div");
    visCard.className = "rounded-xl bg-[#F5F4EF] border border-[#DAD7CD]/70 px-3 py-2";
    const visLbl = document.createElement("p");
    visLbl.className = "text-[11px] text-slate-500";
    visLbl.textContent = "Ajuste visual IA";
    const visNum = document.createElement("p");
    const vSign = v.ajuste_visual_pct > 0 ? "+" : "";
    visNum.className =
      "text-xs sm:text-sm font-bold mt-0.5 " +
      (v.ajuste_visual_pct > 0
        ? "text-emerald-700"
        : v.ajuste_visual_pct < 0
        ? "text-rose-600"
        : "text-[#344E41]");
    visNum.textContent = `${vSign}${v.ajuste_visual_pct} % (${vSign}${formatEur(v.ajuste_visual_eur)})`;
    visCard.appendChild(visLbl);
    visCard.appendChild(visNum);

    splitBox.appendChild(baseCard);
    splitBox.appendChild(visCard);
    upper.appendChild(splitBox);

    // Bloque Características y extras
    const specBlock = document.createElement("div");
    specBlock.className = "space-y-2.5";
    const specTitle = document.createElement("h3");
    specTitle.className = "text-xs font-bold uppercase tracking-wide text-[#344E41]";
    specTitle.textContent = "Características y extras";
    specBlock.appendChild(specTitle);

    const isChalet = p.tipo_vivienda === "Casa o chalet";

    const rowsData = [
      {
        label: "Superficie",
        value: `${p.metros_cuadrados} m²`,
        highlight: p.metros_cuadrados > otherP.metros_cuadrados,
      },
      {
        label: "Habitaciones y baños",
        value: `${p.habitaciones} hab · ${p.banos} ${p.banos === 1 ? "baño" : "baños"}`,
        highlight: false,
      },
      isChalet
        ? {
            label: "Parcela / jardín",
            value:
              p.metros_parcela && Number(p.metros_parcela) > 0
                ? `${Math.round(Number(p.metros_parcela))} m²`
                : "Sin indicar",
            highlight: Number(p.metros_parcela || 0) > Number(otherP.metros_parcela || 0),
          }
        : {
            label: "Planta",
            value: `${p.planta === 0 ? "Bajo" : `${p.planta}ª`} · ${
              p.ascensor ? "con ascensor" : "sin ascensor"
            }`,
            highlight: false,
          },
    ];

    const specTable = document.createElement("div");
    specTable.className = "divide-y divide-slate-100 text-xs";
    rowsData.forEach((item) => {
      const r = document.createElement("div");
      r.className = "py-1.5 flex items-center justify-between gap-2";
      const k = document.createElement("span");
      k.className = "text-slate-500";
      k.textContent = item.label;
      const valEl = document.createElement("span");
      valEl.className = item.highlight
        ? "font-bold text-[#3A5A40]"
        : "font-semibold text-[#344E41]";
      valEl.textContent = item.value;
      r.appendChild(k);
      r.appendChild(valEl);
      specTable.appendChild(r);
    });
    specBlock.appendChild(specTable);

    // Píldoras de extras activos (respetando reglas de chalet)
    const extraPairs = [];
    if (!isChalet) {
      if (p.ascensor) extraPairs.push("Ascensor");
      if (p.exterior) extraPairs.push("Exterior");
    }
    if (p.urbanizacion) extraPairs.push("Urbanización");
    if (p.piscina) {
      extraPairs.push(isChalet && !p.urbanizacion ? "Piscina privada" : "Piscina");
    }
    if (p.terraza) extraPairs.push("Terraza");
    if (p.garaje) extraPairs.push("Garaje");
    if (p.aire_acondicionado) extraPairs.push("Aire acond.");
    if (p.trastero) extraPairs.push("Trastero");

    const extrasWrap = document.createElement("div");
    extrasWrap.className = "flex flex-wrap gap-1.5 pt-1";
    if (extraPairs.length) {
      extraPairs.forEach((lbl) => {
        const pill = document.createElement("span");
        pill.className =
          "px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-[#EDF4EB] text-[#344E41] border border-[#A3B18A]/70";
        pill.textContent = lbl;
        extrasWrap.appendChild(pill);
      });
    } else {
      const nonePill = document.createElement("span");
      nonePill.className = "text-[11px] text-slate-400";
      nonePill.textContent = "Sin extras adicionales marcados";
      extrasWrap.appendChild(nonePill);
    }
    specBlock.appendChild(extrasWrap);

    if (p.detalles_adicionales) {
      const notesBox = document.createElement("p");
      notesBox.className =
        "text-[11px] text-slate-600 bg-[#F5F4EF] border border-[#DAD7CD]/80 rounded-lg px-2.5 py-1.5 leading-snug";
      notesBox.textContent = p.detalles_adicionales;
      specBlock.appendChild(notesBox);
    }
    upper.appendChild(specBlock);

    // Bloque Auditoría visual IA
    const visBlock = document.createElement("div");
    visBlock.className = "space-y-2 pt-3 border-t border-[#DAD7CD]/60";

    const visHeader = document.createElement("div");
    visHeader.className = "flex flex-wrap items-center justify-between gap-2";
    const visTitle = document.createElement("h3");
    visTitle.className = "text-xs font-bold uppercase tracking-wide text-[#344E41]";
    visTitle.textContent = "Auditoría visual IA";
    visHeader.appendChild(visTitle);

    const scorePill = document.createElement("span");
    const betterVisual = v.score_visual_ponderado > otherV.score_visual_ponderado;
    scorePill.className = betterVisual
      ? "text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#344E41] text-white"
      : "text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-[#F5F4EF] text-[#344E41] border border-[#DAD7CD]";
    scorePill.textContent = `${vis.estado_general} · ${v.score_visual_ponderado} / 10`;
    visHeader.appendChild(scorePill);
    visBlock.appendChild(visHeader);

    const barsList = document.createElement("div");
    barsList.className = "space-y-2 pt-0.5";
    [
      { label: "Reforma", val: vis.reforma, barCls: "bg-[#344E41]" },
      { label: "Calidades", val: vis.calidades, barCls: "bg-[#588157]" },
      { label: "Luminosidad", val: vis.luminosidad, barCls: "bg-amber-500" },
    ].forEach((metric) => {
      const row = document.createElement("div");
      row.className = "flex items-center gap-2.5 text-xs";
      const lbl = document.createElement("span");
      lbl.className = "w-20 text-slate-600 shrink-0";
      lbl.textContent = metric.label;
      const track = document.createElement("div");
      track.className = "flex-1 h-2 rounded-full bg-[#DAD7CD]/45 overflow-hidden";
      const fill = document.createElement("div");
      fill.className = `h-full rounded-full ${metric.barCls}`;
      fill.style.width = `${Math.max(5, Math.min(100, Number(metric.val || 0) * 10))}%`;
      track.appendChild(fill);
      const valSpan = document.createElement("span");
      valSpan.className = "w-10 text-right font-semibold text-[#344E41] shrink-0";
      valSpan.textContent = `${metric.val}/10`;
      row.appendChild(lbl);
      row.appendChild(track);
      row.appendChild(valSpan);
      barsList.appendChild(row);
    });
    visBlock.appendChild(barsList);
    upper.appendChild(visBlock);

    detail.appendChild(upper);

    // Acciones inferiores
    const actionsRow = document.createElement("div");
    actionsRow.className = "grid grid-cols-2 gap-2.5 pt-3 border-t border-[#DAD7CD]/60";

    const loadBtn = document.createElement("button");
    loadBtn.type = "button";
    loadBtn.className =
      "px-3 py-2 rounded-xl border border-[#DAD7CD] bg-white hover:bg-[#F5F4EF] text-xs font-semibold text-[#344E41] transition";
    loadBtn.textContent = "Ver en tasador";
    loadBtn.addEventListener("click", () => {
      closeCompareModal();
      restoreHistoryEntry(entry);
    });

    const pdfBtn = document.createElement("button");
    pdfBtn.type = "button";
    pdfBtn.className =
      "px-3 py-2 rounded-xl bg-[#588157] hover:bg-[#3A5A40] text-white text-xs font-semibold transition disabled:opacity-60";
    const pdfLabel = document.createElement("span");
    pdfLabel.textContent = "Descargar PDF";
    pdfBtn.appendChild(pdfLabel);
    pdfBtn.addEventListener("click", () => {
      downloadPdfForAppraisal(entry.appraisal, pdfBtn, pdfLabel, "Descargar PDF");
    });

    actionsRow.appendChild(loadBtn);
    actionsRow.appendChild(pdfBtn);
    detail.appendChild(actionsRow);

    col.appendChild(detail);
    return col;
  }

  function renderCompareModal() {
    if (!els.compareModal || state.history.length < 2) return;

    const entryA =
      state.history.find((e) => e.id === state.compareActiveA) || state.history[0];
    let entryB =
      state.history.find((e) => e.id === state.compareActiveB && e.id !== entryA.id) ||
      state.history.find((e) => e.id !== entryA.id);
    if (!entryA || !entryB) return;

    state.compareActiveA = entryA.id;
    state.compareActiveB = entryB.id;

    if (els.compareCountPill) {
      els.compareCountPill.textContent = `Historial · ${state.history.length} tasaciones`;
    }

    // Rellenar selectores A y B
    if (els.compareSelectA) {
      els.compareSelectA.replaceChildren();
      state.history.forEach((entry) => {
        const opt = document.createElement("option");
        opt.value = String(entry.id);
        opt.textContent = formatHistoryOptionLabel(entry, "Vivienda A");
        opt.selected = entry.id === entryA.id;
        els.compareSelectA.appendChild(opt);
      });
    }
    if (els.compareSelectB) {
      els.compareSelectB.replaceChildren();
      state.history.forEach((entry) => {
        const opt = document.createElement("option");
        opt.value = String(entry.id);
        opt.textContent = formatHistoryOptionLabel(entry, "Vivienda B");
        opt.selected = entry.id === entryB.id;
        els.compareSelectB.appendChild(opt);
      });
    }

    // Píldoras de resumen comparativo
    if (els.compareInsights) {
      els.compareInsights.replaceChildren();
      const vA = entryA.appraisal.valoracion;
      const vB = entryB.appraisal.valoracion;
      const pA = entryA.appraisal.propiedad;
      const pB = entryB.appraisal.propiedad;

      const pills = [];
      const diffTotal = Math.abs(vA.precio_ajustado - vB.precio_ajustado);
      if (diffTotal > 0) {
        const cheaper = vA.precio_ajustado < vB.precio_ajustado ? "Vivienda A" : "Vivienda B";
        pills.push(`Más económica: ${cheaper} (−${formatEur(diffTotal)})`);
      } else {
        pills.push("Mismo precio estimado");
      }

      if (vA.precio_m2_estimado !== vB.precio_m2_estimado) {
        const cheaperM2 =
          vA.precio_m2_estimado < vB.precio_m2_estimado ? "Vivienda A" : "Vivienda B";
        const minM2 = Math.min(vA.precio_m2_estimado, vB.precio_m2_estimado);
        const maxM2 = Math.max(vA.precio_m2_estimado, vB.precio_m2_estimado);
        pills.push(
          `Menor €/m²: ${cheaperM2} (${minM2.toLocaleString("es-ES")} vs ${maxM2.toLocaleString("es-ES")} €/m²)`
        );
      }

      const diffM2 = Math.abs(pA.metros_cuadrados - pB.metros_cuadrados);
      if (diffM2 >= 1) {
        const bigger = pA.metros_cuadrados > pB.metros_cuadrados ? "Vivienda A" : "Vivienda B";
        pills.push(`Más superficie: +${Math.round(diffM2)} m² (${bigger})`);
      }

      if (vA.score_visual_ponderado !== vB.score_visual_ponderado) {
        const betterVis =
          vA.score_visual_ponderado > vB.score_visual_ponderado ? "Vivienda A" : "Vivienda B";
        const bestScore = Math.max(vA.score_visual_ponderado, vB.score_visual_ponderado);
        pills.push(`Mejor auditoría IA: ${betterVis} (${bestScore}/10)`);
      }

      pills.forEach((text) => {
        const pill = document.createElement("span");
        pill.className =
          "inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold bg-[#EDF4EB] text-[#344E41] border border-[#A3B18A]/75";
        pill.textContent = text;
        els.compareInsights.appendChild(pill);
      });
    }

    if (els.compareColumns) {
      els.compareColumns.replaceChildren();
      els.compareColumns.appendChild(buildCompareColumn(entryA, entryB, "A"));
      els.compareColumns.appendChild(buildCompareColumn(entryB, entryA, "B"));
    }
  }

  function openCompareModal(idA = null, idB = null) {
    if (!els.compareModal || state.history.length < 2) return;
    const pickedA =
      idA || (state.compareIds.length >= 1 ? state.compareIds[0] : state.history[0].id);
    const resolvedA = state.history.some((e) => e.id === pickedA)
      ? pickedA
      : state.history[0].id;

    let pickedB =
      idB ||
      (state.compareIds.length >= 2 ? state.compareIds[1] : null) ||
      state.history.find((e) => e.id !== resolvedA)?.id;
    if (!pickedB || pickedB === resolvedA || !state.history.some((e) => e.id === pickedB)) {
      pickedB = state.history.find((e) => e.id !== resolvedA)?.id || state.history[1].id;
    }

    state.compareActiveA = resolvedA;
    state.compareActiveB = pickedB;
    renderCompareModal();
    els.compareModal.classList.remove("hidden");
  }

  function closeCompareModal() {
    if (els.compareModal) {
      els.compareModal.classList.add("hidden");
    }
  }

  function showEmailFeedback(message, tone = "info") {
    if (!els.emailModalFeedback) return;
    if (!message) {
      els.emailModalFeedback.textContent = "";
      els.emailModalFeedback.classList.add("hidden");
      return;
    }
    const styles = {
      success: "rounded-xl border border-emerald-200 bg-emerald-50 text-emerald-900 px-3.5 py-2.5 text-xs",
      error: "rounded-xl border border-rose-200 bg-rose-50 text-rose-800 px-3.5 py-2.5 text-xs",
      info: "rounded-xl border border-amber-200 bg-amber-50 text-amber-900 px-3.5 py-2.5 text-xs",
    };
    els.emailModalFeedback.className = styles[tone] || styles.info;
    els.emailModalFeedback.textContent = message;
  }

  function openEmailModal() {
    if (!els.emailModal || !state.lastAppraisal) return;
    const p = state.lastAppraisal.propiedad;
    const v = state.lastAppraisal.valoracion;
    const zone = p.municipio === "Madrid" ? (p.micro_barrio || p.barrio) : p.municipio;
    if (els.emailModalSummary) {
      els.emailModalSummary.textContent =
        `${p.tipo_vivienda} · ${zone} · ${p.metros_cuadrados} m² (${formatEur(v.rango_min)} – ${formatEur(v.rango_max)})`;
    }
    if (!state.serverEmailEnabled) {
      showEmailFeedback(
        "El envío directo requiere activar BREVO_API_KEY y EMAIL_FROM en el servidor. Puedes pulsar «Ver vista previa» para comprobar el correo completo.",
        "info"
      );
    } else {
      showEmailFeedback("");
    }
    els.emailModal.classList.remove("hidden");
  }

  function closeEmailModal() {
    if (els.emailModal) {
      els.emailModal.classList.add("hidden");
    }
  }

  function getEmailPayloadFromModal(requireEmail = true) {
    const emailVal = els.emailRecipientAddress ? els.emailRecipientAddress.value.trim() : "";
    const effectiveEmail = emailVal || (requireEmail ? "" : "vista.previa@calcasa.es");
    const nombreVal = els.emailRecipientName ? els.emailRecipientName.value.trim() : "";
    return {
      email: effectiveEmail,
      nombre: nombreVal || null,
      direccion: state.location.address || null,
      appraisal: state.lastAppraisal,
    };
  }

  async function previewEmailReport() {
    if (!state.lastAppraisal) return;
    const payload = getEmailPayloadFromModal(false);
    try {
      const response = await fetch("/api/report/email/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        showEmailFeedback(
          typeof err.detail === "string"
            ? err.detail
            : "No se pudo generar la vista previa del correo.",
          "error"
        );
        return;
      }
      const htmlText = await response.text();
      const blob = new Blob([htmlText], { type: "text/html;charset=utf-8" });
      const blobUrl = URL.createObjectURL(blob);
      window.open(blobUrl, "_blank", "noopener");
      setTimeout(() => URL.revokeObjectURL(blobUrl), 60000);
    } catch (_err) {
      showEmailFeedback("Error de red al generar la vista previa.", "error");
    }
  }

  async function initApp() {
    syncContextualFormFields();
    state.history = loadHistory();
    renderHistory();
    pruneOrphanHistoryPhotos(state.history.map((e) => e.id));
    initMap();

    try {
      const [healthRes, metaRes, muniGeoRes, distGeoRes, barriosGeoRes] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/metadata"),
        fetch("/static/geo/madrid_municipios.geojson"),
        fetch("/static/geo/madrid_districts.geojson"),
        fetch("/static/geo/madrid_barrios.geojson"),
      ]);

      if (muniGeoRes.ok) {
        state.geo.municipios = await muniGeoRes.json();
      }
      if (distGeoRes.ok) {
        state.geo.districts = await distGeoRes.json();
      }
      if (barriosGeoRes.ok) {
        state.geo.barrios = await barriosGeoRes.json();
      }

      if (healthRes.ok) {
        const health = await healthRes.json();
        state.serverVisionMode = health.vision_mode || "demo";
        state.serverVisionModel = health.vision_model || health.openrouter_model || "";
        state.serverEmailEnabled = Boolean(health.email_enabled);
        state.serverHealthLoaded = true;
        const isLive = state.serverVisionMode !== "demo";

        if (els.byokHelperText) {
          els.byokHelperText.textContent = isLive
            ? "El servidor local ya tiene IA visual activa. Opcionalmente puedes introducir otra API key solo para esta tasación."
            : "La demo pública funciona gratis en Modo Demo Local sin usar claves del autor. Si quieres probar la auditoría visual IA real, pega aquí tu propia clave (por ejemplo de Google AI Studio u OpenRouter).";
        }
        updateByokStatus();
      }

      if (metaRes.ok) {
        const meta = await metaRes.json();
        state.modelMeta = meta.model || null;

        if (meta.limits?.max_images) {
          state.maxFiles = Number(meta.limits.max_images);
        }
        if (meta.limits?.max_image_size_mb) {
          state.maxSizeMb = Number(meta.limits.max_image_size_mb);
          state.maxSizeBytes = state.maxSizeMb * 1024 * 1024;
        }
        if (els.photoLimitLabel) {
          els.photoLimitLabel.textContent = `Fotografías (1 a ${state.maxFiles} imágenes)`;
        }
        els.dropZone.setAttribute(
          "aria-label",
          `Subir de 1 a ${state.maxFiles} fotografías de la vivienda`
        );
        renderPhotoPreviews();

        (meta.districts || []).forEach((d) => {
          state.districtsData.set(d.nombre, {
            mediana_m2: d.mediana_m2,
            barrios: d.barrios || [],
          });
        });

        (meta.municipalities || []).forEach((m) => {
          state.municipalitiesData.set(m.nombre, m);
        });

        if (!state.location.distrito) {
          if (state.districtsData.has("Salamanca")) {
            setSelectedLocation({
              municipio: "Madrid",
              distrito: "Salamanca",
              micro_barrio: "Recoletos",
              barrio_oficial: "Recoletos",
              preserveMapMode: true,
            });
          } else {
            const firstDist = (meta.districts || [])[0]?.nombre || "Centro";
            setSelectedLocation({
              municipio: "Madrid",
              distrito: firstDist,
              preserveMapMode: true,
            });
          }
          renderMapLayers({ fitToFocus: true });
        } else {
          const hasCoords = state.location.lat !== null && state.location.lon !== null;
          updateSelectedZoneUI();
          renderMapLayers({
            fitToFocus: Boolean((state.focusedDistrict || state.mapMode === "municipios") && !hasCoords),
          });
          updateMapPin(hasCoords && Boolean(state.location.address));
          if (hasCoords && mapState.map) {
            mapState.map.setView(
              [state.location.lat, state.location.lon],
              state.location.address ? 16 : state.location.municipio === "Madrid" ? 14 : 13,
              { animate: false }
            );
          } else if (state.location.municipio && state.location.municipio !== "Madrid") {
            focusMunicipalityOnMap(state.location.municipio);
          }
        }

        const m = meta.model?.metrics;
        if (m) {
          const sourceLabel = meta.model.dataset_source || "dataset";
          els.metricsFooter.textContent =
            `Modelo tabular: XGBoost · R² test ${m.test_r2} · MAPE ${m.test_mape_pct}% · ` +
            `${meta.model.total_rows?.toLocaleString("es-ES")} viviendas (${sourceLabel})`;
        } else {
          els.metricsFooter.textContent = "Modelo tabular pendiente de entrenamiento.";
        }
      }
    } catch (_err) {
      showError("No se pudo conectar con la API local para cargar mapa, distritos y métricas.");
    }
  }

  // Event listeners
  if (els.addressInput) {
    els.addressInput.addEventListener("input", () => {
      const value = els.addressInput.value;
      clearTimeout(state.search.timer);
      state.search.timer = setTimeout(() => runAddressSearch(value), 250);
    });

    els.addressInput.addEventListener("keydown", (e) => {
      const items = state.search.items;
      if (!items.length || els.addressSuggestions?.classList.contains("hidden")) {
        return;
      }
      if (e.key === "ArrowDown") {
        e.preventDefault();
        state.search.activeIdx = (state.search.activeIdx + 1) % items.length;
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        state.search.activeIdx = (state.search.activeIdx - 1 + items.length) % items.length;
      } else if (e.key === "Enter" && state.search.activeIdx >= 0) {
        e.preventDefault();
        selectSearchSuggestion(items[state.search.activeIdx]);
        return;
      } else if (e.key === "Escape") {
        hideAddressSuggestions();
        return;
      } else {
        return;
      }

      const rows = els.addressSuggestions.querySelectorAll(".suggestion-row");
      rows.forEach((row, idx) => {
        row.classList.toggle("bg-[#F5F4EF]", idx === state.search.activeIdx);
      });
    });
  }

  if (els.addressClearBtn) {
    els.addressClearBtn.addEventListener("click", () => {
      if (els.addressInput) els.addressInput.value = "";
      els.addressClearBtn.classList.add("hidden");
      hideAddressSuggestions();
      if (state.location.distrito) {
        setSelectedLocation({
          municipio: state.location.municipio || "Madrid",
          distrito: state.location.distrito,
          micro_barrio: state.location.micro_barrio,
          barrio_oficial: state.location.barrio_oficial,
          comarca: state.location.comarca,
          confianza: state.location.confianza,
          address: "",
          lat: null,
          lon: null,
          preserveMapMode: true,
        });
      }
    });
  }

  document.addEventListener("click", (e) => {
    if (
      els.addressSuggestions &&
      !els.addressSuggestions.contains(e.target) &&
      e.target !== els.addressInput
    ) {
      hideAddressSuggestions();
    }
  });

  if (els.mapModeMunicipiosBtn) {
    els.mapModeMunicipiosBtn.addEventListener("click", () => {
      state.mapMode = "municipios";
      state.focusedDistrict = null;
      renderMapLayers({ fitToFocus: true });
    });
  }

  if (els.mapModeDistrictsBtn) {
    els.mapModeDistrictsBtn.addEventListener("click", () => {
      if (state.location.municipio && state.location.municipio !== "Madrid") {
        setSelectedLocation({
          municipio: "Madrid",
          distrito: "Salamanca",
          micro_barrio: "Recoletos",
          barrio_oficial: "Recoletos",
          comarca: "Madrid capital",
          confianza: "alta",
          preserveMapMode: true,
        });
      }
      state.mapMode = "districts";
      state.focusedDistrict = null;
      renderMapLayers({ fitToFocus: true });
    });
  }

  if (els.mapModeBarriosBtn) {
    els.mapModeBarriosBtn.addEventListener("click", () => {
      if (state.location.municipio && state.location.municipio !== "Madrid") {
        setSelectedLocation({
          municipio: "Madrid",
          distrito: "Salamanca",
          micro_barrio: "Recoletos",
          barrio_oficial: "Recoletos",
          comarca: "Madrid capital",
          confianza: "alta",
          preserveMapMode: true,
        });
      }
      state.mapMode = "barrios";
      state.focusedDistrict = null;
      renderMapLayers({ fitToFocus: true });
    });
  }

  if (els.mapResetBtn) {
    els.mapResetBtn.addEventListener("click", () => {
      state.mapMode = "municipios";
      state.focusedDistrict = null;
      if (state.location.lat !== null) {
        state.location.lat = null;
        state.location.lon = null;
        updateMapPin();
      }
      renderMapLayers({ fitToFocus: true });
    });
  }

  if (els.useDistrictAvgBtn) {
    els.useDistrictAvgBtn.addEventListener("click", () => {
      if (!state.location.distrito) return;
      if (els.addressInput) els.addressInput.value = "";
      if (els.addressClearBtn) els.addressClearBtn.classList.add("hidden");
      state.focusedDistrict = null;
      state.mapMode = "districts";
      setSelectedLocation({
        municipio: "Madrid",
        distrito: state.location.distrito,
        micro_barrio: "",
        barrio_oficial: "",
        comarca: "Madrid capital",
        confianza: "alta",
        address: "",
        lat: null,
        lon: null,
        preserveMapMode: true,
      });
    });
  }

  if (els.tipoVivienda) {
    els.tipoVivienda.addEventListener("change", () => {
      syncContextualFormFields();
    });
  }

  els.toggleBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.dataset.toggle;
      state.toggles[key] = !state.toggles[key];
      syncContextualFormFields();
    });
  });

  els.dropZone.addEventListener("click", () => els.photoInput.click());
  els.dropZone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      els.photoInput.click();
    }
  });
  els.photoInput.addEventListener("change", (e) => {
    addFiles(e.target.files);
    els.photoInput.value = "";
  });

  els.dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    els.dropZone.classList.add("border-[#588157]", "bg-[#F5F4EF]");
  });
  els.dropZone.addEventListener("dragleave", () => {
    els.dropZone.classList.remove("border-[#588157]", "bg-[#F5F4EF]");
  });
  els.dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    els.dropZone.classList.remove("border-[#588157]", "bg-[#F5F4EF]");
    addFiles(e.dataTransfer.files);
  });

  if (els.clearPhotosBtn) {
    els.clearPhotosBtn.addEventListener("click", () => {
      state.photoRestoreToken += 1;
      setHistoryPhotosHint("");
      replaceCurrentPhotos([]);
    });
  }

  if (els.closeLightboxBtn) {
    els.closeLightboxBtn.addEventListener("click", closePhotoLightbox);
  }
  if (els.lightboxPrevBtn) {
    els.lightboxPrevBtn.addEventListener("click", () => stepPhotoLightbox(-1));
  }
  if (els.lightboxNextBtn) {
    els.lightboxNextBtn.addEventListener("click", () => stepPhotoLightbox(1));
  }
  if (els.lightboxDeleteBtn) {
    els.lightboxDeleteBtn.addEventListener("click", () => removePhotoAt(state.lightboxIndex));
  }
  if (els.photoLightboxModal) {
    els.photoLightboxModal.addEventListener("click", (e) => {
      if (e.target === els.photoLightboxModal || e.target === els.lightboxStage) {
        closePhotoLightbox();
      }
    });
  }
  if (els.lightboxStage) {
    let touchStartX = null;
    els.lightboxStage.addEventListener(
      "touchstart",
      (e) => {
        if (e.changedTouches && e.changedTouches.length === 1) {
          touchStartX = e.changedTouches[0].clientX;
        }
      },
      { passive: true }
    );
    els.lightboxStage.addEventListener(
      "touchend",
      (e) => {
        if (touchStartX === null || !e.changedTouches || e.changedTouches.length === 0) return;
        const dx = e.changedTouches[0].clientX - touchStartX;
        touchStartX = null;
        if (Math.abs(dx) >= 45) {
          stepPhotoLightbox(dx < 0 ? 1 : -1);
        }
      },
      { passive: true }
    );
  }

  els.downloadPdfBtn.addEventListener("click", downloadPdfReport);

  els.clearHistoryBtn.addEventListener("click", () => {
    state.history = [];
    state.compareIds = [];
    state.compareActiveA = null;
    state.compareActiveB = null;
    saveHistory();
    clearAllHistoryPhotos();
    renderHistory();
    closeCompareModal();
  });

  if (els.openCompareModalBtn) {
    els.openCompareModalBtn.addEventListener("click", () => openCompareModal());
  }
  if (els.historyCompareBtn) {
    els.historyCompareBtn.addEventListener("click", () => openCompareModal());
  }
  if (els.closeCompareModalBtn) {
    els.closeCompareModalBtn.addEventListener("click", closeCompareModal);
  }
  if (els.compareModal) {
    els.compareModal.addEventListener("click", (e) => {
      if (e.target === els.compareModal) {
        closeCompareModal();
      }
    });
  }
  if (els.compareSwapBtn) {
    els.compareSwapBtn.addEventListener("click", () => {
      const prevA = state.compareActiveA;
      state.compareActiveA = state.compareActiveB;
      state.compareActiveB = prevA;
      renderCompareModal();
    });
  }
  if (els.compareSelectA) {
    els.compareSelectA.addEventListener("change", (e) => {
      const nextA = Number(e.target.value);
      if (nextA === state.compareActiveB) {
        state.compareActiveB = state.compareActiveA;
      }
      state.compareActiveA = nextA;
      renderCompareModal();
    });
  }
  if (els.compareSelectB) {
    els.compareSelectB.addEventListener("change", (e) => {
      const nextB = Number(e.target.value);
      if (nextB === state.compareActiveA) {
        state.compareActiveA = state.compareActiveB;
      }
      state.compareActiveB = nextB;
      renderCompareModal();
    });
  }

  els.openModelModalBtn.addEventListener("click", openModelModal);
  els.footerModelModalBtn.addEventListener("click", openModelModal);
  els.closeModelModalBtn.addEventListener("click", closeModelModal);
  els.modelModal.addEventListener("click", (e) => {
    if (e.target === els.modelModal) {
      closeModelModal();
    }
  });
  document.addEventListener("keydown", (e) => {
    if (isPhotoLightboxOpen()) {
      if (e.key === "Escape") {
        e.preventDefault();
        closePhotoLightbox();
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        stepPhotoLightbox(-1);
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        stepPhotoLightbox(1);
      }
      return;
    }

    if (e.key === "Escape") {
      if (els.emailModal && !els.emailModal.classList.contains("hidden")) {
        closeEmailModal();
      } else if (els.compareModal && !els.compareModal.classList.contains("hidden")) {
        closeCompareModal();
      } else if (!els.modelModal.classList.contains("hidden")) {
        closeModelModal();
      }
    }
  });

  if (els.detallesAdicionales) {
    els.detallesAdicionales.addEventListener("input", updateDetallesCounter);
  }
  if (els.openEmailModalBtn) {
    els.openEmailModalBtn.addEventListener("click", openEmailModal);
  }
  if (els.closeEmailModalBtn) {
    els.closeEmailModalBtn.addEventListener("click", closeEmailModal);
  }
  if (els.emailModal) {
    els.emailModal.addEventListener("click", (e) => {
      if (e.target === els.emailModal) {
        closeEmailModal();
      }
    });
  }
  if (els.previewEmailBtn) {
    els.previewEmailBtn.addEventListener("click", previewEmailReport);
  }
  if (els.emailReportForm) {
    els.emailReportForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!state.lastAppraisal) return;
      const bodyPayload = getEmailPayloadFromModal(true);
      if (!bodyPayload.email || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(bodyPayload.email)) {
        showEmailFeedback("Introduce una dirección de correo electrónico válida.", "error");
        return;
      }

      if (els.sendEmailBtn) els.sendEmailBtn.disabled = true;
      if (els.sendEmailLabel) els.sendEmailLabel.textContent = "Enviando...";
      showEmailFeedback("");

      try {
        const response = await fetch("/api/report/email", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(bodyPayload),
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
          const msg =
            typeof data.detail === "string"
              ? data.detail
              : "No se pudo enviar el correo electrónico en este momento.";
          showEmailFeedback(msg, response.status === 503 ? "info" : "error");
          return;
        }
        showEmailFeedback(
          `Valoración enviada correctamente a ${data.recipient || bodyPayload.email}. Revisa tu bandeja de entrada.`,
          "success"
        );
      } catch (_err) {
        showEmailFeedback("Error de red al intentar enviar el correo.", "error");
      } finally {
        if (els.sendEmailBtn) els.sendEmailBtn.disabled = false;
        if (els.sendEmailLabel) els.sendEmailLabel.textContent = "Enviar valoración";
      }
    });
  }

  els.form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();

    if (!els.barrio.value) {
      showError("Selecciona una calle o zona en el mapa de Madrid antes de calcular la tasación.");
      return;
    }

    if (state.photos.length < 1 || state.photos.length > state.maxFiles) {
      showError(
        `Debes subir entre 1 y ${state.maxFiles} fotografías de la vivienda para realizar la tasación.`
      );
      return;
    }

    const isChalet = els.tipoVivienda.value === "Casa o chalet";
    const allowUrb = isZoneSupportingUrbanizacion() || isChalet;
    const urbanizacionVal = allowUrb && Boolean(state.toggles.urbanizacion);
    const piscinaVal = (urbanizacionVal || isChalet) && Boolean(state.toggles.piscina);
    const parcelaVal = isChalet ? String(els.metrosParcela?.value || "0") : "0";

    const formData = new FormData();
    formData.append("municipio", els.municipio ? els.municipio.value || "Madrid" : "Madrid");
    formData.append("barrio", els.barrio.value);
    if (els.microBarrio.value) {
      formData.append("micro_barrio", els.microBarrio.value);
    }
    formData.append("tipo_vivienda", els.tipoVivienda.value);
    formData.append("metros_cuadrados", els.metros.value);
    formData.append("habitaciones", els.habitaciones.value);
    formData.append("banos", els.banos.value);
    formData.append("planta", isChalet ? "0" : els.planta.value || "0");
    formData.append("ascensor", isChalet ? "false" : String(state.toggles.ascensor));
    formData.append("exterior", isChalet ? "true" : String(state.toggles.exterior));
    formData.append("terraza", String(state.toggles.terraza));
    formData.append("garaje", String(state.toggles.garaje));
    formData.append("aire_acondicionado", String(state.toggles.aire_acondicionado));
    formData.append("trastero", String(state.toggles.trastero));
    formData.append("urbanizacion", String(urbanizacionVal));
    formData.append("piscina", String(piscinaVal));
    formData.append("metros_parcela", parcelaVal);
    const detallesTxt = els.detallesAdicionales ? els.detallesAdicionales.value.trim() : "";
    if (detallesTxt) {
      formData.append("detalles_adicionales", detallesTxt);
    }

    const byok = getByokState();
    els.submitBtn.disabled = true;

    try {
      els.submitLabel.textContent = `Optimizando ${state.photos.length} foto(s)...`;
      const maxEdge = state.photos.length > 10 ? 768 : 960;
      const quality = state.photos.length > 10 ? 0.78 : 0.82;
      const optimizedFiles = await Promise.all(
        state.photos.map((item) => compressImageFile(item.file, maxEdge, quality))
      );
      optimizedFiles.forEach((optimizedFile) => {
        formData.append("fotos", optimizedFile, optimizedFile.name);
      });

      els.submitLabel.textContent =
        byok.active && !byok.unrecognized
          ? `Analizando con ${byok.providerLabel}...`
          : "Analizando datos y fotografías...";

      const requestHeaders = {};
      const byokKey = els.byokApiKey ? els.byokApiKey.value.trim() : "";
      if (byokKey) {
        requestHeaders["X-Vision-Api-Key"] = byokKey;
        requestHeaders["X-Vision-Provider"] = els.byokProvider ? els.byokProvider.value || "auto" : "auto";
      }

      const response = await fetch("/api/appraise", {
        method: "POST",
        headers: requestHeaders,
        body: formData,
      });
      const payload = await response.json();
      if (!response.ok) {
        const msg =
          typeof payload.detail === "string"
            ? payload.detail
            : "Revisa los campos introducidos o las imágenes adjuntas.";
        showError(msg);
        return;
      }
      renderAppraisalResult(payload, { recordHistory: true, photos: optimizedFiles });
    } catch (_err) {
      showError("Error de red al comunicarse con el servidor de tasación.");
    } finally {
      els.submitBtn.disabled = false;
      els.submitLabel.textContent = "Calcular tasación multimodal";
    }
  });

  if (els.byokApiKey) {
    els.byokApiKey.addEventListener("input", updateByokStatus);
    els.byokApiKey.addEventListener("change", updateByokStatus);
  }
  if (els.byokProvider) {
    els.byokProvider.addEventListener("change", updateByokStatus);
  }
  if (els.byokToggleVis && els.byokApiKey) {
    els.byokToggleVis.addEventListener("click", () => {
      const showing = els.byokApiKey.type === "text";
      els.byokApiKey.type = showing ? "password" : "text";
      els.byokToggleVis.textContent = showing ? "Ver" : "Ocultar";
    });
  }
  if (els.byokClearBtn && els.byokApiKey) {
    els.byokClearBtn.addEventListener("click", () => {
      els.byokApiKey.value = "";
      els.byokApiKey.type = "password";
      if (els.byokToggleVis) {
        els.byokToggleVis.textContent = "Ver";
      }
      updateByokStatus();
    });
  }

  initApp();
})();
