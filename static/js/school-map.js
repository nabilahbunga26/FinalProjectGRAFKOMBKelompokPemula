// Wait for DOM ready
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initSchoolMap);
} else {
  initSchoolMap();
}

function initSchoolMap() {
  const mapElement = document.getElementById("school-map");
  if (!mapElement) return;
  
  // Check Leaflet loaded
  if (!window.L) {
    mapElement.innerHTML = '<div style="padding:40px;text-align:center;color:#999"><p><strong>Peta gagal dimuat</strong></p><p>Library peta belum tersedia. Muat ulang halaman.</p></div>';
    return;
  }
  if (!window.L.markerClusterGroup) {
    mapElement.innerHTML = '<div style="padding:40px;text-align:center;color:#999"><p><strong>Plugin cluster gagal dimuat</strong></p><p>Muat ulang halaman.</p></div>';
    return;
  }

  const searchInput = document.getElementById("map-search");
  const resultCount = document.getElementById("map-result-count");
  const mapMessage = document.getElementById("map-message");
  const searchResultsPanel = document.getElementById("map-search-results");
  const schoolListPanel = document.getElementById("map-school-list");
  const exportBtn = document.getElementById("map-export-btn");
  const exportMenu = document.getElementById("map-export-menu");
  const liveStatPupils = document.getElementById("live-stat-pupils");
  const liveStatAvg = document.getElementById("live-stat-avg");
  const liveStatSchools = document.getElementById("live-stat-schools");
  
  const cfg = window.EDUGRAPH_MAP_CONFIG || {};
  const initialLevel = cfg.defaultLevel || "SMA";
  const choroplethData = cfg.choropleth || [];
  const benchmarkRatio = cfg.benchmark || 0;

  let activeRequest = null;
  let searchTimer = null;

  // Choropleth lookup
  const choroplethMap = {};
  let choroplethMax = 0;
  for (const item of choroplethData) {
    choroplethMap[item.kabupaten] = { ratio: item.ratio, region: item.region };
    if (item.ratio > choroplethMax) choroplethMax = item.ratio;
  }

  // Init map
  const map = L.map(mapElement, {
    preferCanvas: true,
    scrollWheelZoom: false,
    zoomControl: true,
  }).setView([-7.75, 112.6], 7);

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap",
  }).addTo(map);

  const schoolClusters = L.markerClusterGroup({
    chunkedLoading: true,
    maxClusterRadius: 44,
    iconCreateFunction(cluster) {
      return L.divIcon({
        html: `<span>${cluster.getChildCount().toLocaleString("id-ID")}</span>`,
        className: "edugraph-cluster",
        iconSize: L.point(42, 42),
      });
    },
  }).addTo(map);

  const layerByNpsn = {};

  function makePopup(feature) {
    const p = feature.properties;
    const [lng, lat] = feature.geometry.coordinates;
    const mapsQuery = [p.name, p.kabupaten, "Jawa Timur"].filter(Boolean).join(", ");
    const popup = document.createElement("div");
    popup.className = "school-popup";

    const title = document.createElement("strong");
    title.className = "school-popup-title";
    title.textContent = p.name || "Sekolah";
    popup.append(title);

    // Media preview: optional Wikipedia photo + Google Maps visual embed + direct Google Maps links
    const mediaSection = document.createElement("div");
    mediaSection.className = "school-popup-media";

    const photoWrap = document.createElement("div");
    photoWrap.className = "school-popup-photo-wrap";
    photoWrap.hidden = true;
    mediaSection.append(photoWrap);

    if (p.name) {
      const photoParams = new URLSearchParams({
        name: p.name,
        kabupaten: p.kabupaten || "",
      });
      fetch(`/api/sekolah/foto?${photoParams}`)
        .then(res => (res.ok ? res.json() : null))
        .then(data => {
          if (!data || !data.photo_url) return;
          const img = document.createElement("img");
          img.className = "school-popup-photo";
          img.loading = "lazy";
          img.src = data.photo_url;
          img.alt = p.name;
          img.addEventListener("error", () => {
            photoWrap.hidden = true;
          });

          const badge = document.createElement("span");
          badge.className = "school-popup-photo-badge";
          badge.textContent = `Foto · ${data.source || "Wikipedia"}`;

          photoWrap.replaceChildren(img, badge);
          photoWrap.hidden = false;
        })
        .catch(() => {});
    }

    const gmapsWrap = document.createElement("div");
    gmapsWrap.className = "school-popup-gmaps-wrap";

    const gmapsBar = document.createElement("div");
    gmapsBar.className = "school-popup-gmaps-bar";

    const gmapsLabel = document.createElement("span");
    gmapsLabel.textContent = "Pratinjau Google Maps";

    const toggles = document.createElement("div");
    toggles.className = "school-popup-gmaps-toggles";

    const buildEmbedUrl = (mapType) =>
      `https://maps.google.com/maps?q=${encodeURIComponent(mapsQuery)}&ll=${lat},${lng}&z=17&t=${mapType}&output=embed`;

    const frame = document.createElement("iframe");
    frame.className = "school-popup-gmaps-frame";
    frame.loading = "lazy";
    frame.referrerPolicy = "no-referrer-when-downgrade";
    frame.title = `Pratinjau Google Maps ${p.name || "Sekolah"}`;
    frame.src = buildEmbedUrl("k");

    let currentMapType = "k";
    [
      { label: "Satelit", type: "k" },
      { label: "Peta", type: "m" },
    ].forEach(({ label, type }) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `school-popup-gmaps-toggle${type === currentMapType ? " is-active" : ""}`;
      btn.dataset.mapType = type;
      btn.textContent = label;
      btn.addEventListener("click", () => {
        if (currentMapType === type) return;
        currentMapType = type;
        toggles.querySelectorAll(".school-popup-gmaps-toggle").forEach(el => {
          el.classList.toggle("is-active", el.dataset.mapType === type);
        });
        frame.src = buildEmbedUrl(type);
      });
      toggles.append(btn);
    });

    gmapsBar.append(gmapsLabel, toggles);
    gmapsWrap.append(gmapsBar, frame);
    mediaSection.append(gmapsWrap);

    const actions = document.createElement("div");
    actions.className = "school-popup-actions";

    const photosLink = document.createElement("a");
    photosLink.className = "school-popup-action-btn school-popup-action-primary";
    photosLink.href = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(mapsQuery)}`;
    photosLink.target = "_blank";
    photosLink.rel = "noopener noreferrer";
    photosLink.innerHTML = '<i class="bi bi-images"></i><span>Foto di Google Maps</span>';

    const streetViewLink = document.createElement("a");
    streetViewLink.className = "school-popup-action-btn";
    streetViewLink.href = `https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${lat},${lng}`;
    streetViewLink.target = "_blank";
    streetViewLink.rel = "noopener noreferrer";
    streetViewLink.innerHTML = '<i class="bi bi-signpost-2"></i><span>Street View</span>';

    actions.append(photosLink, streetViewLink);
    mediaSection.append(actions);
    popup.append(mediaSection);

    function addLine(label, value) {
      if (!value) return;
      const line = document.createElement("div");
      line.className = "school-popup-line";
      const labelEl = document.createElement("span");
      labelEl.textContent = label;
      const valueEl = document.createElement("strong");
      valueEl.textContent = value;
      line.append(labelEl, valueEl);
      popup.append(line);
    }

    addLine("Status", p.status);
    addLine("Jenjang", p.jenjang);
    addLine("Akreditasi", p.akreditasi);
    addLine("Murid (GeoPortal)", p.murid != null ? Number(p.murid).toLocaleString("id-ID") : null);
    addLine("Alamat", p.alamat);
    addLine("Kecamatan", p.kecamatan);
    addLine("Kabupaten/kota", p.kabupaten);

    // CSV aggregate
    const info = choroplethMap[p.kabupaten];
    if (info) {
      const csvBlock = document.createElement("div");
      csvBlock.className = "school-popup-csv";
      csvBlock.innerHTML = `
        <div class="school-popup-csv-heading">Data agregat ${initialLevel} · ${info.region}</div>
        <div class="school-popup-csv-row">
          <div class="school-popup-csv-cell">
            <span>Murid / sekolah</span>
            <strong>${info.ratio.toLocaleString("id-ID")}</strong>
          </div>
          <div class="school-popup-csv-cell">
            <span>Selisih acuan</span>
            <strong class="${info.ratio > benchmarkRatio ? "csv-above" : "csv-below"}">
              ${benchmarkRatio > 0 ? ((info.ratio - benchmarkRatio) / benchmarkRatio * 100).toFixed(1) + "%" : "—"}
            </strong>
          </div>
        </div>
      `;
      popup.append(csvBlock);
    }

    addLine("Latitude", lat.toFixed(6));
    addLine("Longitude", lng.toFixed(6));

    return popup;
  }

  function renderSchoolList(features, label, options = {}) {
    if (!schoolListPanel) return;

    if (!label || !features.length) {
      schoolListPanel.hidden = true;
      schoolListPanel.replaceChildren();
      return;
    }

    const { isSearch = false, totalCount = features.length } = options;

    schoolListPanel.hidden = false;
    schoolListPanel.replaceChildren();

    const header = document.createElement("div");
    header.className = "school-list-header";

    const titleWrap = document.createElement("div");
    titleWrap.className = "school-list-title";

    const icon = document.createElement("i");
    icon.className = isSearch ? "bi bi-search" : "bi bi-buildings";

    const countEl = document.createElement("strong");
    countEl.textContent = `${totalCount.toLocaleString("id-ID")} sekolah`;

    const contextEl = document.createElement("span");
    contextEl.textContent = isSearch
      ? `untuk "${label}"${totalCount > features.length ? ` (menampilkan ${features.length} teratas)` : ""}`
      : `di ${label}`;

    titleWrap.append(icon, countEl, contextEl);

    const hint = document.createElement("span");
    hint.className = "school-list-hint";
    hint.innerHTML = '<i class="bi bi-cursor"></i> Klik kartu untuk lihat peta &amp; Google Maps';

    header.append(titleWrap, hint);
    schoolListPanel.append(header);

    const sorted = [...features].sort((a, b) => {
      const diff = (a.properties.status === "Negeri" ? 0 : 1) - (b.properties.status === "Negeri" ? 0 : 1);
      return diff || (a.properties.name || "").localeCompare(b.properties.name || "", "id");
    });

    const grid = document.createElement("div");
    grid.className = "school-list-grid";

    for (const feature of sorted) {
      const p = feature.properties;
      const [lng, lat] = feature.geometry.coordinates;
      const isPublic = p.status === "Negeri";

      const card = document.createElement("button");
      card.className = `school-card ${isPublic ? "school-card-public" : "school-card-private"}`;
      card.type = "button";
      
      let akrBadge = "";
      if (p.akreditasi && p.akreditasi !== "-") {
        const akrClass = p.akreditasi === "A" ? "akr-a" : p.akreditasi === "B" ? "akr-b" : "akr-c";
        akrBadge = `<span class="school-card-akr ${akrClass}">${p.akreditasi}</span>`;
      }

      card.innerHTML = `
        <div class="school-card-top">
          <span class="school-card-status ${isPublic ? "sc-negeri" : "sc-swasta"}">${p.status || "-"}</span>
          ${akrBadge}
        </div>
        <strong class="school-card-name">${p.name || "Sekolah"}</strong>
        <div class="school-card-meta">
          <span><i class="bi bi-geo-alt"></i>${p.kecamatan || "-"}</span>
          ${p.murid != null ? `<span><i class="bi bi-people"></i>${Number(p.murid).toLocaleString("id-ID")} murid</span>` : ""}
        </div>
        <div class="school-card-zoom"><i class="bi bi-zoom-in"></i> Lihat di peta</div>
      `;

      card.addEventListener("click", () => {
        map.setView([lat, lng], 17, { animate: true });
        const layer = layerByNpsn[p.npsn];
        if (layer) {
          schoolClusters.zoomToShowLayer(layer, () => layer.openPopup());
        }
        mapElement.scrollIntoView({ behavior: "smooth", block: "center" });
        grid.querySelectorAll(".school-card").forEach(c => c.classList.remove("school-card-active"));
        card.classList.add("school-card-active");
      });

      grid.append(card);
    }

    schoolListPanel.append(grid);
  }

  async function loadSchools() {
    activeRequest?.abort();
    activeRequest = new AbortController();

    const levelEl = document.getElementById("map-level-filter");
    const statusEl = document.getElementById("map-status-filter");
    const regionEl = document.getElementById("map-region-filter");

    const params = new URLSearchParams({
      jenjang: levelEl ? levelEl.value : initialLevel,
      status: statusEl ? statusEl.value : "Semua",
      wilayah: regionEl ? regionEl.value : "",
      q: searchInput.value.trim(),
    });

    mapMessage.textContent = "Memuat...";

    try {
      const response = await fetch(`/api/peta?${params}`, { signal: activeRequest.signal });
      if (!response.ok) throw new Error("Gagal memuat");
      
      const collection = await response.json();
      schoolClusters.clearLayers();

      for (const k in layerByNpsn) delete layerByNpsn[k];

      const schoolLayer = L.geoJSON(collection, {
        pointToLayer(feature, latlng) {
          return L.circleMarker(latlng, {
            radius: 5,
            color: "#ffffff",
            weight: 1.5,
            fillColor: feature.properties.status === "Negeri" ? "#e98235" : "#4a83bd",
            fillOpacity: 0.94,
          });
        },
        onEachFeature(feature, layer) {
          if (feature.properties.npsn) layerByNpsn[feature.properties.npsn] = layer;
          layer.bindPopup(() => makePopup(feature), { minWidth: 300, maxWidth: 360, maxHeight: 460 });
        },
      });
      
      schoolClusters.addLayer(schoolLayer);

      const count = collection.features.length;
      const searchTerm = searchInput.value.trim();
      const selectedRegion = regionEl ? regionEl.options[regionEl.selectedIndex]?.text : "";
      const selectedRegionVal = regionEl ? regionEl.value : "";

      resultCount.textContent = `${count.toLocaleString("id-ID")} sekolah`;

      if (searchTerm && count > 0) {
        renderSchoolList(collection.features.slice(0, 24), searchTerm, {
          isSearch: true,
          totalCount: count,
        });
      } else if (selectedRegionVal && !searchTerm) {
        renderSchoolList(collection.features, selectedRegion);
      } else {
        renderSchoolList([], "");
      }

      mapMessage.textContent = count ? "Pilih titik untuk detail" : "Tidak ada sekolah";

      // Update live stats
      updateLiveStats(collection.features);

      if (searchTerm && count === 1) {
        const onlyFeature = collection.features[0];
        const [lng, lat] = onlyFeature.geometry.coordinates;
        const onlyLayer = layerByNpsn[onlyFeature.properties.npsn];
        map.setView([lat, lng], 17, { animate: true });
        if (onlyLayer) {
          schoolClusters.zoomToShowLayer(onlyLayer, () => onlyLayer.openPopup());
        }
      } else {
        const bounds = schoolLayer.getBounds();
        if (bounds.isValid()) {
          map.fitBounds(bounds, { padding: [40, 40], maxZoom: selectedRegionVal ? 12 : 9 });
        }
      }
    } catch (error) {
      if (error.name === "AbortError") return;
      resultCount.textContent = "Error";
      mapMessage.textContent = "Gagal memuat peta";
      updateLiveStats([]);
    }
  }

  function updateLiveStats(features) {
    if (!liveStatPupils || !liveStatAvg || !liveStatSchools) return;
    
    const totalPupils = features.reduce((sum, f) => {
      const murid = f.properties.murid;
      return sum + (murid != null && !isNaN(murid) ? Number(murid) : 0);
    }, 0);
    
    const count = features.length;
    const avgPupils = count > 0 ? totalPupils / count : 0;
    
    liveStatPupils.textContent = totalPupils.toLocaleString("id-ID");
    liveStatAvg.textContent = count > 0 ? avgPupils.toFixed(1).replace(".", ",") : "-";
    liveStatSchools.textContent = count.toLocaleString("id-ID");
  }

  searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadSchools, 250);
  });

  document.getElementById("map-reset").addEventListener("click", () => {
    searchInput.value = "";
    const regionEl = document.getElementById("map-region-filter");
    if (regionEl) regionEl.value = "";
    renderSchoolList([], "");
    loadSchools();
  });

  ["map-level-filter", "map-status-filter", "map-region-filter"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", loadSchools);
  });

  // Export functionality
  if (exportBtn && exportMenu) {
    exportBtn.addEventListener("click", () => {
      exportMenu.hidden = !exportMenu.hidden;
    });

    exportMenu.querySelectorAll(".export-option").forEach(btn => {
      btn.addEventListener("click", () => {
        const format = btn.dataset.format;
        const levelEl = document.getElementById("map-level-filter");
        const statusEl = document.getElementById("map-status-filter");
        const regionEl = document.getElementById("map-region-filter");

        const params = new URLSearchParams({
          jenjang: levelEl ? levelEl.value : initialLevel,
          status: statusEl ? statusEl.value : "Semua",
          wilayah: regionEl ? regionEl.value : "",
          q: searchInput.value.trim(),
          format: format,
        });

        window.location.href = `/api/peta/export?${params}`;
        exportMenu.hidden = true;
      });
    });

    // Close menu when clicking outside
    document.addEventListener("click", (e) => {
      if (!exportBtn.contains(e.target) && !exportMenu.contains(e.target)) {
        exportMenu.hidden = true;
      }
    });
  }

  setTimeout(() => map.invalidateSize(), 100);
  loadSchools();
}
