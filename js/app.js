/**
 * SIG Web Fasilitas Pendidikan Kota Medan (SDG 4, 9 & 11)
 * Visualisasi Fasilitas Pendidikan & Evaluasi Kualitas Data Spasial (Tahap 1 & 2)
 * Penulis: M. Fikri Ramadhan Sembiring (NIM 241712027)
 */

(function () {
  'use strict';

  /* ========================================================================
     Konfigurasi & Konstanta Peta
     ======================================================================== */

  const MEDAN_CENTER = [3.5952, 98.6722];
  const MEDAN_DEFAULT_ZOOM = 12;
  const EARTH_RADIUS_M = 6378137;
  const VECTOR_EXAGGERATION = 35;

  const DATA_PATHS = {
    facilities: 'data/fasilitas.geojson',
    positionalErrors: 'data/hasil_uji_posisi.csv',
    qaSummary: 'data/ringkasan_qa.json'
  };

  const COLORS = {
    education: '#22d3ee',
    educationStroke: '#083344',
    publicFacility: '#34d399',
    publicStroke: '#064e3b',
    errorLow: '#38bdf8',
    errorMid: '#fbbf24',
    errorHigh: '#f87171',
    measureDistance: '#fbbf24',
    measureArea: '#22d3ee',
    userLocation: '#38bdf8'
  };

  /* ========================================================================
     Referensi Elemen DOM
     ======================================================================== */

  const dom = {
    mapContainer: document.getElementById('map'),
    filterJenjang: document.getElementById('filterJenjang'),
    searchInput: document.getElementById('searchInput'),
    featureCounter: document.getElementById('featureCounter'),
    statusBanner: document.getElementById('statusBanner'),
    btnLocate: document.getElementById('btnLocate'),
    btnMeasure: document.getElementById('btnMeasure'),
    btnArea: document.getElementById('btnArea'),
    btnQA: document.getElementById('btnQA'),
    btnReset: document.getElementById('btnReset'),
    legendPanel: document.getElementById('legendPanel'),
    btnLegendToggle: document.getElementById('btnLegendToggle'),
    qaPanel: document.getElementById('qaPanel'),
    btnCloseQA: document.getElementById('btnCloseQA'),
    qaContent: document.getElementById('qaContent')
  };

  /* ========================================================================
     State Aplikasi
     ======================================================================== */

  const state = {
    facilities: [],
    positionalErrors: [],
    qaSummary: null,
    ce90ToleranceM: 2.5,
    measureMode: null, // null | 'distance' | 'area'
    measurePoints: [],
    legendUserToggled: false
  };

  /* ========================================================================
     Utilitas Pemformatan, Keamanan HTML & Geodesi
     ======================================================================== */

  const intFormatter = new Intl.NumberFormat('id-ID');

  function escapeHtml(value) {
    if (value === null || value === undefined) return '-';
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatInt(value) {
    const num = Number(value);
    if (!Number.isFinite(num)) return '-';
    return intFormatter.format(Math.round(num));
  }

  function formatDec(value, digits) {
    const num = Number(value);
    if (!Number.isFinite(num)) return '-';
    const d = typeof digits === 'number' ? digits : 2;
    return new Intl.NumberFormat('id-ID', {
      minimumFractionDigits: d,
      maximumFractionDigits: d
    }).format(num);
  }

  function formatDistance(meters) {
    if (!Number.isFinite(meters) || meters < 0) return '0 m';
    if (meters < 1000) {
      return formatDec(meters, 1) + ' m';
    }
    return formatDec(meters / 1000, 2) + ' km';
  }

  function formatArea(sqMeters) {
    if (!Number.isFinite(sqMeters) || sqMeters <= 0) return '0 m\u00B2';
    if (sqMeters < 10000) {
      return formatDec(sqMeters, 1) + ' m\u00B2';
    }
    const hectares = sqMeters / 10000;
    if (sqMeters < 1000000) {
      return formatDec(hectares, 2) + ' ha (' + formatInt(sqMeters) + ' m\u00B2)';
    }
    const sqKm = sqMeters / 1000000;
    return formatDec(sqKm, 2) + ' km\u00B2 (' + formatDec(hectares, 2) + ' ha)';
  }

  /**
   * Menghitung luas geodesik poligon pada bola bumi (rumus Chamberlain-Duquette).
   * @param {L.LatLng[]} latLngs Daftar simpul poligon.
   * @returns {number} Luas dalam meter persegi (m^2).
   */
  function computeGeodesicArea(latLngs) {
    const count = latLngs.length;
    if (count < 3) return 0;
    const d2r = Math.PI / 180;
    let sum = 0;

    for (let i = 0; i < count; i += 1) {
      const p1 = latLngs[i];
      const p2 = latLngs[(i + 1) % count];
      sum += (p2.lng - p1.lng) * d2r * (2 + Math.sin(p1.lat * d2r) + Math.sin(p2.lat * d2r));
    }

    return Math.abs((sum * EARTH_RADIUS_M * EARTH_RADIUS_M) / 2);
  }

  /**
   * Menghitung total panjang polyline geodesik dalam meter.
   * @param {L.LatLng[]} latLngs Daftar simpul garis.
   * @returns {number} Total jarak dalam meter.
   */
  function computePolylineDistance(latLngs) {
    if (latLngs.length < 2) return 0;
    let total = 0;
    for (let i = 1; i < latLngs.length; i += 1) {
      total += latLngs[i - 1].distanceTo(latLngs[i]);
    }
    return total;
  }

  /**
   * Parser CSV sederhana yang mendukung tanda kutip dan baris CRLF/LF.
   * @param {string} csvText Isi berkas CSV.
   * @returns {Array<Object<string, string>>} Array objek baris.
   */
  function parseCsv(csvText) {
    const lines = csvText
      .replace(/^\uFEFF/, '')
      .split(/\r?\n/)
      .map(function (line) { return line.trim(); })
      .filter(function (line) { return line.length > 0; });

    if (lines.length < 2) return [];

    function splitCsvRow(row) {
      const result = [];
      let current = '';
      let inQuotes = false;

      for (let i = 0; i < row.length; i += 1) {
        const ch = row[i];
        if (ch === '"') {
          if (inQuotes && row[i + 1] === '"') {
            current += '"';
            i += 1;
          } else {
            inQuotes = !inQuotes;
          }
        } else if (ch === ',' && !inQuotes) {
          result.push(current.trim());
          current = '';
        } else {
          current += ch;
        }
      }
      result.push(current.trim());
      return result;
    }

    const headers = splitCsvRow(lines[0]);
    const records = [];

    for (let i = 1; i < lines.length; i += 1) {
      const values = splitCsvRow(lines[i]);
      if (values.length < headers.length) continue;
      const obj = {};
      for (let j = 0; j < headers.length; j += 1) {
        obj[headers[j]] = values[j] !== undefined ? values[j] : '';
      }
      records.push(obj);
    }

    return records;
  }

  function setStatus(message, tone) {
    if (!dom.statusBanner) return;
    dom.statusBanner.textContent = message;
    dom.statusBanner.classList.remove('is-highlight', 'is-info', 'is-warning');
    if (tone === 'highlight') {
      dom.statusBanner.classList.add('is-highlight');
    } else if (tone === 'info') {
      dom.statusBanner.classList.add('is-info');
    } else if (tone === 'warning') {
      dom.statusBanner.classList.add('is-warning');
    }
  }

  /* ========================================================================
     Inisialisasi Peta Leaflet, Basemap & Layer Tematik
     ======================================================================== */

  const map = L.map('map', {
    center: MEDAN_CENTER,
    zoom: MEDAN_DEFAULT_ZOOM,
    zoomControl: true
  });

  const osmLayer = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  });

  const cartoDarkLayer = L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    subdomains: 'abcd',
    maxZoom: 20,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
  });

  const esriSatelliteLayer = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
    maxZoom: 19,
    attribution: 'Tiles &copy; Esri &mdash; Esri, Maxar, Earthstar Geographics'
  });

  osmLayer.addTo(map);

  const educationLayer = L.layerGroup().addTo(map);
  const publicLayer = L.layerGroup().addTo(map);
  const errorLayer = L.layerGroup().addTo(map);
  const measureLayer = L.layerGroup().addTo(map);
  const userLocationLayer = L.layerGroup().addTo(map);

  const baseMaps = {
    'OpenStreetMap': osmLayer,
    'CARTO Dark': cartoDarkLayer,
    'Esri Satellite': esriSatelliteLayer
  };

  const overlayMaps = {
    'Fasilitas Pendidikan': educationLayer,
    'Fasilitas Publik (Perpustakaan)': publicLayer,
    'Sebaran Error Posisi (Uji Tahap 2)': errorLayer
  };

  L.control.layers(baseMaps, overlayMaps, {
    position: 'topright',
    collapsed: true
  }).addTo(map);

  L.control.scale({
    imperial: false,
    position: 'bottomright'
  }).addTo(map);

  /* ========================================================================
     Rendering Fasilitas Pendidikan & Fasilitas Publik
     ======================================================================== */

  function isPublicFacility(props) {
    const kategori = String(props.kategori || '').toLowerCase();
    const jenjang = String(props.jenjang || '').toLowerCase();
    return kategori === 'fasilitas publik' || jenjang === 'perpustakaan';
  }

  function getEducationRadius(jumlahMurid) {
    const num = Number(jumlahMurid);
    if (!Number.isFinite(num) || num <= 0) return 6.5;
    return Math.max(6, Math.min(13, 5.2 + Math.sqrt(num) * 0.14));
  }

  function buildFacilityPopup(props, lat, lon) {
    const isPublic = isPublicFacility(props);
    const categoryBadgeClass = isPublic ? 'badge-pass' : 'badge-info';
    const akreditasiText = props.akreditasi ? 'Akreditasi ' + props.akreditasi : 'Terverifikasi';
    const muridNum = Number(props.jumlah_murid);
    const muridLabel = Number.isFinite(muridNum) && muridNum > 0
      ? formatInt(muridNum) + (isPublic ? ' pengunjung/hari' : ' peserta didik')
      : 'Tidak berlaku';

    return (
      '<div class="popup-card">' +
        '<div class="popup-badges">' +
          '<span class="badge ' + categoryBadgeClass + '">' + escapeHtml(props.kategori || 'Pendidikan') + '</span>' +
          '<span class="badge badge-warn">' + escapeHtml(props.jenjang || '-') + '</span>' +
          '<span class="badge badge-pass">' + escapeHtml(akreditasiText) + '</span>' +
        '</div>' +
        '<h3 class="popup-title">' + escapeHtml(props.nama || 'Tanpa Nama') + '</h3>' +
        '<table class="popup-table">' +
          '<tbody>' +
            '<tr><th>ID Fitur</th><td>' + escapeHtml(props.id || '-') + '</td></tr>' +
            '<tr><th>Kecamatan</th><td>' + escapeHtml(props.kecamatan || '-') + '</td></tr>' +
            '<tr><th>Jumlah Murid</th><td>' + escapeHtml(muridLabel) + '</td></tr>' +
            '<tr><th>Alamat</th><td>' + escapeHtml(props.alamat || '-') + '</td></tr>' +
            '<tr><th>Sumber Data</th><td>' + escapeHtml(props.sumber || '-') + '</td></tr>' +
            '<tr><th>Tahun Data</th><td>' + escapeHtml(props.tahun_data || '-') + '</td></tr>' +
            '<tr><th>Koordinat</th><td>' + formatDec(lat, 5) + ', ' + formatDec(lon, 5) + '</td></tr>' +
          '</tbody>' +
        '</table>' +
      '</div>'
    );
  }

  function renderFacilities() {
    educationLayer.clearLayers();
    publicLayer.clearLayers();

    const selectedJenjang = dom.filterJenjang ? dom.filterJenjang.value.trim().toLowerCase() : '';
    const searchQuery = dom.searchInput ? dom.searchInput.value.trim().toLowerCase() : '';

    let matchedCount = 0;

    state.facilities.forEach(function (feature) {
      const props = feature.properties || {};
      const coords = feature.geometry && feature.geometry.coordinates;
      if (!Array.isArray(coords) || coords.length < 2) return;

      const lon = Number(coords[0]);
      const lat = Number(coords[1]);
      if (!Number.isFinite(lat) || !Number.isFinite(lon)) return;

      const jenjangVal = String(props.jenjang || '').toLowerCase();
      if (selectedJenjang && jenjangVal !== selectedJenjang) {
        return;
      }

      if (searchQuery) {
        const haystack = [
          props.nama,
          props.kecamatan,
          props.jenjang,
          props.kategori,
          props.alamat
        ]
          .filter(Boolean)
          .join(' ')
          .toLowerCase();

        if (haystack.indexOf(searchQuery) === -1) {
          return;
        }
      }

      matchedCount += 1;
      const isPublic = isPublicFacility(props);

      const marker = L.circleMarker([lat, lon], {
        radius: isPublic ? 8 : getEducationRadius(props.jumlah_murid),
        fillColor: isPublic ? COLORS.publicFacility : COLORS.education,
        color: isPublic ? COLORS.publicStroke : COLORS.educationStroke,
        weight: 2,
        opacity: 1,
        fillOpacity: 0.88
      });

      marker.bindPopup(buildFacilityPopup(props, lat, lon), { maxWidth: 310 });
      marker.bindTooltip(escapeHtml(props.nama || 'Fasilitas'), {
        direction: 'top',
        offset: [0, -8]
      });

      if (isPublic) {
        marker.addTo(publicLayer);
      } else {
        marker.addTo(educationLayer);
      }
    });

    const totalCount = state.facilities.length;
    if (dom.featureCounter) {
      dom.featureCounter.textContent = matchedCount + ' / ' + totalCount + ' fasilitas';
    }

    if (!state.measureMode) {
      if (totalCount === 0) {
        setStatus('Dataset fasilitas belum tersedia di data/fasilitas.geojson.', 'warning');
      } else if (selectedJenjang || searchQuery) {
        setStatus('Filter aktif: menampilkan ' + matchedCount + ' dari ' + totalCount + ' fasilitas.', 'info');
      } else {
        setStatus('Menampilkan ' + totalCount + ' fasilitas pendidikan & ' + state.positionalErrors.length + ' titik uji posisi Kota Medan.');
      }
    }
  }

  /* ========================================================================
     Rendering Sebaran Error Posisi (Uji Akurasi Tahap 2)
     ======================================================================== */

  function getErrorColor(error2d) {
    if (error2d <= 1.5) return COLORS.errorLow;
    if (error2d <= 2.5) return COLORS.errorMid;
    return COLORS.errorHigh;
  }

  function getErrorCategory(error2d) {
    if (error2d <= 1.5) return { label: 'Error Rendah', badge: 'badge-info' };
    if (error2d <= 2.5) return { label: 'Error Sedang', badge: 'badge-warn' };
    return { label: 'Error Tinggi', badge: 'badge-fail' };
  }

  function buildErrorPopup(row, error2d, dx, dy, latObs, lonObs, latRef, lonRef) {
    const cat = getErrorCategory(error2d);
    const passesTolerance = error2d <= state.ce90ToleranceM;
    const statusBadgeClass = passesTolerance ? 'badge-pass' : 'badge-fail';
    const statusText = passesTolerance
      ? 'Memenuhi Toleransi (\u2264 ' + formatDec(state.ce90ToleranceM, 1) + ' m)'
      : 'Melebihi Toleransi (> ' + formatDec(state.ce90ToleranceM, 1) + ' m)';

    return (
      '<div class="popup-card">' +
        '<div class="popup-badges">' +
          '<span class="badge ' + cat.badge + '">' + cat.label + '</span>' +
          '<span class="badge ' + statusBadgeClass + '">' + statusText + '</span>' +
        '</div>' +
        '<h3 class="popup-title">Titik Uji Posisi ' + escapeHtml(row.id_titik || '-') + '</h3>' +
        '<table class="popup-table">' +
          '<tbody>' +
            '<tr><th>Strata Sampel</th><td>' + escapeHtml(row.strata || '-') + '</td></tr>' +
            '<tr><th>Kecamatan</th><td>' + escapeHtml(row.kecamatan || '-') + '</td></tr>' +
            '<tr><th>Error 2D</th><td><strong>' + formatDec(error2d, 2) + ' m</strong></td></tr>' +
            '<tr><th>Pergeseran dX</th><td>' + formatDec(dx, 2) + ' m</td></tr>' +
            '<tr><th>Pergeseran dY</th><td>' + formatDec(dy, 2) + ' m</td></tr>' +
            '<tr><th>Ground Truth</th><td>' + escapeHtml(row.metode_ground_truth || '-') + '</td></tr>' +
            '<tr><th>Obs (Lat, Lon)</th><td>' + formatDec(latObs, 6) + ', ' + formatDec(lonObs, 6) + '</td></tr>' +
            '<tr><th>Ref (Lat, Lon)</th><td>' + formatDec(latRef, 6) + ', ' + formatDec(lonRef, 6) + '</td></tr>' +
          '</tbody>' +
        '</table>' +
        '<p class="popup-note">Garis putus-putus menampilkan arah vektor pergeseran (diperbesar ' + VECTOR_EXAGGERATION + '&times; secara visual).</p>' +
      '</div>'
    );
  }

  function renderPositionalErrors() {
    errorLayer.clearLayers();

    state.positionalErrors.forEach(function (row) {
      const lonObs = Number(row.lon_obs);
      const latObs = Number(row.lat_obs);
      const lonRef = Number(row.lon_ref);
      const latRef = Number(row.lat_ref);
      const dx = Number(row.dx_m);
      const dy = Number(row.dy_m);
      const error2d = Number(row.error_2d_m);

      if (
        !Number.isFinite(latObs) || !Number.isFinite(lonObs) ||
        !Number.isFinite(latRef) || !Number.isFinite(lonRef) ||
        !Number.isFinite(error2d)
      ) {
        return;
      }

      const color = getErrorColor(error2d);

      // Garis vektor arah pergeseran (diperbesar secara visual agar pola bias terbaca pada skala kota)
      const tipLat = latRef + (latObs - latRef) * VECTOR_EXAGGERATION;
      const tipLon = lonRef + (lonObs - lonRef) * VECTOR_EXAGGERATION;

      L.polyline([[latRef, lonRef], [tipLat, tipLon]], {
        color: color,
        weight: 2,
        opacity: 0.78,
        dashArray: '4 4',
        interactive: false
      }).addTo(errorLayer);

      // Titik referensi halus
      L.circleMarker([latRef, lonRef], {
        radius: 2.5,
        fillColor: '#f8fafc',
        color: '#0f172a',
        weight: 1,
        fillOpacity: 0.9,
        interactive: false
      }).addTo(errorLayer);

      // Marker utama titik uji pada koordinat observasi
      const errorMarker = L.circleMarker([latObs, lonObs], {
        radius: error2d > 2.5 ? 7 : 5.5,
        fillColor: color,
        color: '#0f172a',
        weight: 1.8,
        opacity: 1,
        fillOpacity: 0.92
      });

      errorMarker.bindPopup(
        buildErrorPopup(row, error2d, dx, dy, latObs, lonObs, latRef, lonRef),
        { maxWidth: 315 }
      );
      errorMarker.bindTooltip(
        escapeHtml(row.id_titik) + ': ' + formatDec(error2d, 2) + ' m',
        { direction: 'top', offset: [0, -6] }
      );

      errorMarker.addTo(errorLayer);
    });
  }

  /* ========================================================================
     Rendering Panel Ringkasan Kualitas Data (ringkasan_qa.json)
     ======================================================================== */

  function renderQaFallback() {
    if (!dom.qaContent) return;
    dom.qaContent.innerHTML =
      '<div class="qa-empty">' +
        '<strong>Ringkasan evaluasi kualitas data belum dimuat.</strong><br>' +
        'File <code>data/ringkasan_qa.json</code> akan tampil otomatis di panel ini segera setelah proses perhitungan evaluasi Tahap 2 selesai dijalankan. ' +
        'Anda tetap dapat mengeksplorasi peta fasilitas pendidikan dan titik uji posisi secara interaktif.' +
      '</div>';
  }

  function renderQaSummary(qa) {
    if (!dom.qaContent) return;
    if (!qa || typeof qa !== 'object') {
      renderQaFallback();
      return;
    }

    const meta = qa.metadata || {};
    const pos = qa.akurasi_posisi || {};
    const cls = qa.akurasi_klasifikasi || {};
    const topo = qa.kelengkapan_topologi || {};
    const audit = qa.audit_7_dimensi || {};

    const tolCe90 = Number.isFinite(Number(pos.toleransi_ce90_m))
      ? Number(pos.toleransi_ce90_m)
      : Number(meta.toleransi_ce90_m || 2.5);

    const statusCe90Str = String(pos.status_ce90 || '');
    const ce90Passed = statusCe90Str.toLowerCase().indexOf('tidak') === -1 &&
      (statusCe90Str.toLowerCase().indexOf('lulus') !== -1 ||
       statusCe90Str.toLowerCase().indexOf('memenuhi') !== -1 ||
       Number(pos.ce90_m) <= tolCe90);

    const ce90BadgeClass = ce90Passed ? 'badge-pass' : 'badge-fail';
    const topoErrorCount = Number(topo.total_error_topologi);
    const topoBadgeClass = Number.isFinite(topoErrorCount) && topoErrorCount === 0 ? 'badge-pass' : 'badge-warn';
    const topoBadgeText = Number.isFinite(topoErrorCount) && topoErrorCount === 0 ? 'Bebas Error' : 'Perlu Cek';

    const kappaVal = Number(cls.kappa);
    const kappaBadgeClass = Number.isFinite(kappaVal) && kappaVal >= 0.8 ? 'badge-pass' : 'badge-info';

    dom.qaContent.innerHTML =
      '<div class="qa-meta-row">' +
        '<span class="qa-chip">Skala: <strong>' + escapeHtml(meta.skala_target || '1:5.000') + '</strong></span>' +
        '<span class="qa-chip">Toleransi CE90: <strong>' + formatDec(tolCe90, 2) + ' m</strong></span>' +
        '<span class="qa-chip">Fasilitas: <strong>' + formatInt(meta.jumlah_fasilitas) + '</strong></span>' +
        '<span class="qa-chip">Titik Uji: <strong>' + formatInt(meta.jumlah_titik_posisi) + '</strong></span>' +
        '<span class="qa-chip">Poligon Klasifikasi: <strong>' + formatInt(meta.jumlah_poligon_klasifikasi) + '</strong></span>' +
      '</div>' +

      '<div class="qa-grid">' +
        '<article class="qa-card">' +
          '<div class="qa-label">RMSE 2D Posisi</div>' +
          '<div class="qa-value">' + formatDec(pos.rmse_2d_m, 3) + ' m</div>' +
          '<div class="qa-detail">RMSE X: ' + formatDec(pos.rmse_x_m, 3) + ' m &bull; RMSE Y: ' + formatDec(pos.rmse_y_m, 3) + ' m</div>' +
        '</article>' +

        '<article class="qa-card">' +
          '<div class="qa-label">CE90 vs Toleransi</div>' +
          '<div class="qa-value">' +
            formatDec(pos.ce90_m, 3) + ' m ' +
            '<span class="badge ' + ce90BadgeClass + '">' + escapeHtml(statusCe90Str || (ce90Passed ? 'LULUS' : 'TIDAK LULUS')) + '</span>' +
          '</div>' +
          '<div class="qa-detail">Batas toleransi skala target: &le; ' + formatDec(tolCe90, 2) + ' m</div>' +
        '</article>' +

        '<article class="qa-card">' +
          '<div class="qa-label">Overall Accuracy (OA)</div>' +
          '<div class="qa-value">' + formatDec(cls.overall_accuracy_pct, 2) + '%</div>' +
          '<div class="qa-detail">Uji klasifikasi tematik citra &amp; atribut</div>' +
        '</article>' +

        '<article class="qa-card">' +
          '<div class="qa-label">Koefisien Kappa</div>' +
          '<div class="qa-value">' +
            formatDec(cls.kappa, 3) + ' ' +
            '<span class="badge ' + kappaBadgeClass + '">' + escapeHtml(cls.kategori_kappa || 'Tinggi') + '</span>' +
          '</div>' +
          '<div class="qa-detail">Kesepakatan klasifikasi di luar kebetulan</div>' +
        '</article>' +

        '<article class="qa-card">' +
          '<div class="qa-label">Completeness &amp; Validitas</div>' +
          '<div class="qa-value">' + formatDec(topo.completeness_pct, 1) + '%</div>' +
          '<div class="qa-detail">Validitas geometri &amp; atribut: ' + formatDec(topo.validitas_pct, 1) + '%</div>' +
        '</article>' +

        '<article class="qa-card">' +
          '<div class="qa-label">Error Topologi</div>' +
          '<div class="qa-value">' +
            formatInt(topo.total_error_topologi) + ' ' +
            '<span class="badge ' + topoBadgeClass + '">' + topoBadgeText + '</span>' +
          '</div>' +
          '<div class="qa-detail">Duplikasi koordinat, overlap, &amp; anomali spasial</div>' +
        '</article>' +

        '<article class="qa-card qa-card-wide">' +
          '<div class="qa-label">Dominasi Error (Bias Sistematis vs Acak)</div>' +
          '<div class="qa-value">' +
            '<span>' + escapeHtml(pos.dominasi_error || '-') + '</span>' +
            '<span class="badge badge-info">Rasio Bias 2D: ' + formatDec(pos.rasio_bias_2d, 3) + '</span>' +
          '</div>' +
          '<div class="qa-detail">Mean dX: ' + formatDec(pos.mean_dx_m, 3) + ' m &bull; Mean dY: ' + formatDec(pos.mean_dy_m, 3) + ' m</div>' +
        '</article>' +

        '<article class="qa-card qa-card-wide">' +
          '<div class="qa-label">Skor Audit Kualitas 7 Dimensi</div>' +
          '<div class="qa-value">' +
            '<span>' + formatDec(audit.skor_total, 2) + ' / 100</span>' +
            '<span class="badge badge-pass">' + escapeHtml(audit.kategori || 'Sangat Baik') + '</span>' +
          '</div>' +
          '<div class="qa-detail">Komposit 7 dimensi: Akurasi, Kelengkapan, Konsistensi, Validitas, Presisi, Ketepatan Waktu, &amp; Keunikan.</div>' +
        '</article>' +
      '</div>';
  }

  /* ========================================================================
     Pemuatan Data Asinkron via fetch() (Graceful, 0 Console Error)
     ======================================================================== */

  async function safeFetch(url, type) {
    try {
      const response = await fetch(url, { cache: 'no-cache' });
      if (!response.ok) return null;
      return type === 'json' ? await response.json() : await response.text();
    } catch (_err) {
      return null;
    }
  }

  async function initData() {
    const [facilitiesJson, errorCsvText, qaJson] = await Promise.all([
      safeFetch(DATA_PATHS.facilities, 'json'),
      safeFetch(DATA_PATHS.positionalErrors, 'text'),
      safeFetch(DATA_PATHS.qaSummary, 'json')
    ]);

    if (qaJson && typeof qaJson === 'object') {
      state.qaSummary = qaJson;
      const tol = qaJson.akurasi_posisi && Number(qaJson.akurasi_posisi.toleransi_ce90_m);
      if (Number.isFinite(tol) && tol > 0) {
        state.ce90ToleranceM = tol;
      }
      renderQaSummary(qaJson);
    } else {
      renderQaFallback();
    }

    if (facilitiesJson && Array.isArray(facilitiesJson.features)) {
      state.facilities = facilitiesJson.features;
    }

    if (typeof errorCsvText === 'string' && errorCsvText.trim().length > 0) {
      state.positionalErrors = parseCsv(errorCsvText);
      renderPositionalErrors();
    }

    renderFacilities();
  }

  /* ========================================================================
     Alat Ukur Jarak (Polyline) & Ukur Luas (Poligon Geodesik)
     ======================================================================== */

  function clearMeasurementGeometry() {
    state.measurePoints = [];
    measureLayer.clearLayers();
  }

  function updateMeasureButtons() {
    const isDist = state.measureMode === 'distance';
    const isArea = state.measureMode === 'area';

    if (dom.btnMeasure) {
      dom.btnMeasure.classList.toggle('active', isDist);
      dom.btnMeasure.setAttribute('aria-pressed', String(isDist));
    }
    if (dom.btnArea) {
      dom.btnArea.classList.toggle('active', isArea);
      dom.btnArea.setAttribute('aria-pressed', String(isArea));
    }
    if (dom.mapContainer) {
      dom.mapContainer.classList.toggle('is-measuring', Boolean(state.measureMode));
    }

    if (state.measureMode) {
      map.doubleClickZoom.disable();
    } else {
      map.doubleClickZoom.enable();
    }
  }

  function setMeasureMode(mode) {
    if (state.measureMode === mode) {
      state.measureMode = null;
      updateMeasureButtons();
      setStatus('Mode pengukuran selesai. Klik "Bersihkan" untuk menghapus garis/poligon.', 'info');
      return;
    }

    clearMeasurementGeometry();
    state.measureMode = mode;
    updateMeasureButtons();

    if (mode === 'distance') {
      setStatus('Mode Ukur Jarak aktif: klik beberapa titik di peta untuk menghitung jarak.', 'highlight');
    } else if (mode === 'area') {
      setStatus('Mode Ukur Luas aktif: klik minimal 3 titik di peta untuk membentuk poligon.', 'highlight');
    }
  }

  function redrawMeasurement() {
    measureLayer.clearLayers();
    const pts = state.measurePoints;
    if (pts.length === 0) return;

    const isArea = state.measureMode === 'area';
    const strokeColor = isArea ? COLORS.measureArea : COLORS.measureDistance;

    // Gambar simpul titik
    pts.forEach(function (latlng, idx) {
      L.circleMarker(latlng, {
        radius: idx === pts.length - 1 ? 5.5 : 4.2,
        fillColor: '#0f172a',
        color: strokeColor,
        weight: 2.5,
        fillOpacity: 1
      }).addTo(measureLayer);
    });

    if (state.measureMode === 'distance') {
      if (pts.length >= 2) {
        L.polyline(pts, {
          color: COLORS.measureDistance,
          weight: 3.5,
          opacity: 0.95
        }).addTo(measureLayer);

        const totalMeters = computePolylineDistance(pts);
        const formatted = formatDistance(totalMeters);

        L.tooltip({
          permanent: true,
          direction: 'top',
          offset: [0, -10],
          className: 'measure-tooltip'
        })
          .setLatLng(pts[pts.length - 1])
          .setContent('Jarak: ' + formatted)
          .addTo(measureLayer);

        setStatus('Ukur Jarak (' + pts.length + ' titik): Total ' + formatted, 'highlight');
      } else {
        setStatus('Titik awal ditempatkan. Klik titik berikutnya untuk menghitung jarak.', 'highlight');
      }
      return;
    }

    if (state.measureMode === 'area') {
      if (pts.length === 2) {
        L.polyline(pts, {
          color: COLORS.measureArea,
          weight: 2.5,
          dashArray: '5 5',
          opacity: 0.9
        }).addTo(measureLayer);
        setStatus('2 titik ditempatkan. Tambahkan minimal 1 titik lagi untuk menghitung luas.', 'highlight');
      } else if (pts.length >= 3) {
        const polygon = L.polygon(pts, {
          color: COLORS.measureArea,
          weight: 2.8,
          fillColor: COLORS.measureArea,
          fillOpacity: 0.22
        }).addTo(measureLayer);

        const areaSqM = computeGeodesicArea(pts);
        const formattedArea = formatArea(areaSqM);
        const center = polygon.getBounds().getCenter();

        L.tooltip({
          permanent: true,
          direction: 'center',
          className: 'measure-tooltip measure-tooltip-area'
        })
          .setLatLng(center)
          .setContent('Luas: ' + formattedArea)
          .addTo(measureLayer);

        setStatus('Ukur Luas (' + pts.length + ' titik): ' + formattedArea, 'highlight');
      } else {
        setStatus('Titik pertama poligon ditempatkan. Klik minimal 2 titik lagi.', 'highlight');
      }
    }
  }

  map.on('click', function (e) {
    if (!state.measureMode) return;
    state.measurePoints.push(e.latlng);
    redrawMeasurement();
  });

  /* ========================================================================
     Geolocation (Lokasi Saya)
     ======================================================================== */

  function handleLocate() {
    if (!navigator.geolocation) {
      setStatus('Peramban Anda tidak mendukung fitur geolokasi.', 'warning');
      return;
    }
    setStatus('Mencari koordinat lokasi Anda saat ini...', 'info');
    map.locate({
      setView: true,
      maxZoom: 15,
      enableHighAccuracy: true,
      timeout: 10000
    });
  }

  map.on('locationfound', function (e) {
    userLocationLayer.clearLayers();
    const radius = Math.max(10, Math.round(e.accuracy || 0));

    L.circle(e.latlng, {
      radius: radius,
      color: COLORS.userLocation,
      weight: 1.5,
      fillColor: COLORS.userLocation,
      fillOpacity: 0.16
    }).addTo(userLocationLayer);

    const userMarker = L.circleMarker(e.latlng, {
      radius: 7.5,
      fillColor: COLORS.userLocation,
      color: '#ffffff',
      weight: 2.5,
      fillOpacity: 1
    }).addTo(userLocationLayer);

    userMarker.bindPopup(
      '<div class="popup-card">' +
        '<div class="popup-badges"><span class="badge badge-info">Geolokasi Aktif</span></div>' +
        '<h3 class="popup-title">Lokasi Anda Saat Ini</h3>' +
        '<table class="popup-table"><tbody>' +
          '<tr><th>Koordinat</th><td>' + formatDec(e.latlng.lat, 5) + ', ' + formatDec(e.latlng.lng, 5) + '</td></tr>' +
          '<tr><th>Akurasi</th><td>&plusmn; ' + formatInt(radius) + ' meter</td></tr>' +
        '</tbody></table>' +
      '</div>'
    ).openPopup();

    setStatus('Lokasi Anda ditemukan dengan akurasi \u00B1 ' + formatInt(radius) + ' m.', 'info');
  });

  map.on('locationerror', function (e) {
    let message = 'Tidak dapat memperoleh lokasi Anda saat ini.';
    if (e && e.code === 1) {
      message = 'Akses lokasi ditolak oleh pengguna. Izinkan geolokasi di peramban untuk menggunakan fitur ini.';
    } else if (e && e.code === 2) {
      message = 'Informasi lokasi tidak tersedia dari perangkat Anda.';
    } else if (e && e.code === 3) {
      message = 'Permintaan lokasi melebihi batas waktu. Coba lagi beberapa saat.';
    }
    setStatus(message, 'warning');
  });

  /* ========================================================================
     Kontrol Panel QA, Legenda Responsif & Reset
     ======================================================================== */

  function setQaPanelOpen(isOpen) {
    if (!dom.qaPanel || !dom.btnQA) return;
    dom.qaPanel.hidden = !isOpen;
    dom.btnQA.setAttribute('aria-expanded', String(isOpen));
    dom.btnQA.classList.toggle('active', isOpen);
    if (isOpen && dom.btnCloseQA) {
      dom.btnCloseQA.focus();
    }
  }

  function setLegendCollapsed(collapsed) {
    if (!dom.legendPanel || !dom.btnLegendToggle) return;
    dom.legendPanel.classList.toggle('is-collapsed', collapsed);
    dom.btnLegendToggle.setAttribute('aria-expanded', String(!collapsed));
    const labelSpan = dom.btnLegendToggle.querySelector('.legend-toggle-text');
    if (labelSpan) {
      labelSpan.textContent = collapsed ? 'Tampilkan' : 'Sembunyikan';
    }
  }

  function syncResponsiveLegend() {
    if (state.legendUserToggled) return;
    setLegendCollapsed(window.innerWidth <= 480);
  }

  function handleReset() {
    state.measureMode = null;
    clearMeasurementGeometry();
    updateMeasureButtons();
    userLocationLayer.clearLayers();

    if (dom.filterJenjang) dom.filterJenjang.value = '';
    if (dom.searchInput) dom.searchInput.value = '';

    renderFacilities();
    map.setView(MEDAN_CENTER, MEDAN_DEFAULT_ZOOM, { animate: true });
    setStatus('Filter, lokasi, dan hasil pengukuran telah dibersihkan.', 'info');
  }

  /* ========================================================================
     Event Listeners
     ======================================================================== */

  if (dom.filterJenjang) {
    dom.filterJenjang.addEventListener('change', renderFacilities);
  }

  if (dom.searchInput) {
    dom.searchInput.addEventListener('input', renderFacilities);
  }

  if (dom.btnLocate) {
    dom.btnLocate.addEventListener('click', handleLocate);
  }

  if (dom.btnMeasure) {
    dom.btnMeasure.addEventListener('click', function () {
      setMeasureMode('distance');
    });
  }

  if (dom.btnArea) {
    dom.btnArea.addEventListener('click', function () {
      setMeasureMode('area');
    });
  }

  if (dom.btnQA) {
    dom.btnQA.addEventListener('click', function () {
      const willOpen = dom.qaPanel ? dom.qaPanel.hidden : false;
      setQaPanelOpen(willOpen);
    });
  }

  if (dom.btnCloseQA) {
    dom.btnCloseQA.addEventListener('click', function () {
      setQaPanelOpen(false);
      if (dom.btnQA) dom.btnQA.focus();
    });
  }

  if (dom.btnReset) {
    dom.btnReset.addEventListener('click', handleReset);
  }

  if (dom.btnLegendToggle) {
    dom.btnLegendToggle.addEventListener('click', function () {
      state.legendUserToggled = true;
      const isCurrentlyCollapsed = dom.legendPanel.classList.contains('is-collapsed');
      setLegendCollapsed(!isCurrentlyCollapsed);
    });
  }

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (dom.qaPanel && !dom.qaPanel.hidden) {
        setQaPanelOpen(false);
        if (dom.btnQA) dom.btnQA.focus();
      } else if (state.measureMode) {
        state.measureMode = null;
        updateMeasureButtons();
        setStatus('Mode pengukuran dibatalkan.', 'info');
      }
    }
  });

  window.addEventListener('resize', syncResponsiveLegend);

  /* ========================================================================
     Jalankan Inisialisasi Awal
     ======================================================================== */

  syncResponsiveLegend();
  initData();
})();
