(() => {
  'use strict';

  const CELL_SIZE = 48;
  const AXIS_MARGIN = 24;
  const MIN_GRID = 2;
  const MIN_DIAMETER = 3;
  const MAX_GRID = 60;
  const MIN_FLOOR_HEIGHT = -2.0;
  const MAX_FLOOR_HEIGHT = 5.0;
  const MIN_EL_HEIGHT = 0;
  const MAX_EL_HEIGHT = 5.0;
  const HEIGHT_STEP = 0.5;
  const MAX_HISTORY = 60;
  const STORAGE_KEY = 'jdr_map_editor_v1';
  const SVG_NS = 'http://www.w3.org/2000/svg';

  const ELEMENT_TYPES = {
    wall: {
      name: 'Mur plein',
      defaultHeight: 2.0,
      fill: '#151b26',
      stroke: '#8296b5',
      schematicFill: '#000000',
      schematicStroke: '#000000',
      pad: 0,
      rotatable: false
    },
    tall: {
      name: 'Obstacle haut / Rack',
      defaultHeight: 1.5,
      fill: '#334155',
      stroke: '#94a3b8',
      schematicFill: '#404040',
      schematicStroke: '#1a1a1a',
      pad: 3,
      rotatable: false
    },
    cover: {
      name: 'Couvert bas / Caisse',
      defaultHeight: 0.5,
      fill: '#64748b',
      stroke: '#cbd5e1',
      schematicFill: '#808080',
      schematicStroke: '#404040',
      pad: 4,
      rotatable: false
    },
    table: {
      name: 'Table + chaises',
      defaultHeight: 0.5,
      fill: '#7c5c42',
      stroke: '#d6b48e',
      schematicFill: '#808080',
      schematicStroke: '#404040',
      pad: 6,
      rotatable: false
    },
    glass: {
      name: 'Vitre / Champ',
      defaultHeight: 1.5,
      fill: '#0e7490',
      stroke: '#38bdf8',
      schematicFill: '#d4d4d8',
      schematicStroke: '#9ca3af',
      pad: 7,
      rotatable: false
    },
    pillar: {
      name: 'Pilier rond',
      defaultHeight: 2.0,
      fill: '#475569',
      stroke: '#cbd5e1',
      schematicFill: '#000000',
      schematicStroke: '#000000',
      pad: 6,
      rotatable: false
    },
    stairs: {
      name: 'Escalier / Rampe',
      defaultHeight: 0.5,
      fill: '#3f4d63',
      stroke: '#94a3b8',
      schematicFill: '#b0b0b0',
      schematicStroke: '#404040',
      pad: 2,
      rotatable: true
    },
    door: {
      name: 'Porte',
      defaultHeight: 1.5,
      fill: '#92400e',
      stroke: '#fbbf24',
      schematicFill: '#606060',
      schematicStroke: '#000000',
      pad: 3,
      rotatable: true
    },
    zone: {
      name: 'Zone / Marquage',
      defaultHeight: 0,
      fill: '#059669',
      stroke: '#34d399',
      schematicFill: '#e5e7eb',
      schematicStroke: '#6b7280',
      pad: 2,
      rotatable: false
    }
  };

  const DIRS = [
    { key: 'N', dx: 0, dy: -1, axisClass: 'svg-handle-ns' },
    { key: 'S', dx: 0, dy: 1, axisClass: 'svg-handle-ns' },
    { key: 'E', dx: 1, dy: 0, axisClass: 'svg-handle-ew' },
    { key: 'W', dx: -1, dy: 0, axisClass: 'svg-handle-ew' }
  ];

  // Utility helpers
  const clamp = (val, min, max) => Math.max(min, Math.min(max, val));
  const snapHalf = (val) => Math.round(val * 2) / 2;
  const formatHeight = (h, showPlus = false) => {
    const rounded = snapHalf(h);
    const str = Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1);
    if (showPlus && rounded > 0) return `+${str}h`;
    return `${str}h`;
  };
  const cellKey = (x, y) => `${x},${y}`;
  const cloneCells = (cells) => cells.map((c) => ({ x: c.x, y: c.y }));
  const makeId = () => `el_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`;

  function createEmptyHeights(cols, rows, fillValue = 0) {
    return Array.from({ length: rows }, () => Array.from({ length: cols }, () => fillValue));
  }

  function createCircleHeights(diameter, prevHeights = null) {
    const d = clamp(Math.round(diameter), MIN_DIAMETER, MAX_GRID);
    const heights = createEmptyHeights(d, d, null);
    const cx = (d - 1) / 2;
    const cy = (d - 1) / 2;
    const r2 = (d / 2) * (d / 2);
    const prevRows = prevHeights ? prevHeights.length : 0;
    const prevCols = prevRows && prevHeights[0] ? prevHeights[0].length : 0;

    for (let y = 0; y < d; y++) {
      for (let x = 0; x < d; x++) {
        if ((x - cx) * (x - cx) + (y - cy) * (y - cy) <= r2) {
          const prev = x < prevCols && y < prevRows ? prevHeights[y][x] : null;
          heights[y][x] = prev !== null ? prev : 0;
        }
      }
    }
    return heights;
  }

  function isCellActive(x, y, heights = state.heights) {
    const rows = heights.length;
    const cols = rows > 0 && heights[0] ? heights[0].length : 0;
    return x >= 0 && x < cols && y >= 0 && y < rows && heights[y][x] !== null;
  }

  function getActiveGridSegments(heights, cellSize) {
    const rows = heights.length;
    const cols = rows > 0 && heights[0] ? heights[0].length : 0;
    const gridLines = [];
    const borderLines = [];

    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        if (heights[y][x] === null) continue;
        const x0 = x * cellSize;
        const y0 = y * cellSize;
        const x1 = x0 + cellSize;
        const y1 = y0 + cellSize;

        if (!isCellActive(x, y - 1, heights)) borderLines.push({ x1: x0, y1: y0, x2: x1, y2: y0 });
        if (!isCellActive(x, y + 1, heights)) borderLines.push({ x1: x0, y1: y1, x2: x1, y2: y1 });
        if (!isCellActive(x - 1, y, heights)) borderLines.push({ x1: x0, y1: y0, x2: x0, y2: y1 });
        if (!isCellActive(x + 1, y, heights)) borderLines.push({ x1: x1, y1: y0, x2: x1, y2: y1 });

        if (isCellActive(x + 1, y, heights)) gridLines.push({ x1, y1: y0, x2: x1, y2: y1 });
        if (isCellActive(x, y + 1, heights)) gridLines.push({ x1: x0, y1, x2: x1, y2: y1 });
      }
    }
    return { gridLines, borderLines };
  }

  function hasCell(cells, x, y) {
    return cells.some((c) => c.x === x && c.y === y);
  }

  function buildCellSet(cells) {
    const set = new Set();
    for (const c of cells) {
      set.add(cellKey(c.x, c.y));
    }
    return set;
  }

  function inBounds(x, y, cols = state.cols, rows = state.rows) {
    return x >= 0 && x < cols && y >= 0 && y < rows;
  }

  function getPolyominoOutlineSegments(cells, pad) {
    const set = buildCellSet(cells);
    const segments = [];
    const S = CELL_SIZE;

    for (const { x, y } of cells) {
      const hasN = set.has(cellKey(x, y - 1));
      const hasS = set.has(cellKey(x, y + 1));
      const hasW = set.has(cellKey(x - 1, y));
      const hasE = set.has(cellKey(x + 1, y));
      const hasNW = set.has(cellKey(x - 1, y - 1));
      const hasNE = set.has(cellKey(x + 1, y - 1));
      const hasSW = set.has(cellKey(x - 1, y + 1));
      const hasSE = set.has(cellKey(x + 1, y + 1));

      const x0 = x * S;
      const y0 = y * S;

      if (!hasN) {
        const sx = hasW ? (hasNW ? x0 - pad : x0) : x0 + pad;
        const ex = hasE ? (hasNE ? x0 + S + pad : x0 + S) : x0 + S - pad;
        segments.push({ x1: sx, y1: y0 + pad, x2: ex, y2: y0 + pad });
      }
      if (!hasS) {
        const sx = hasW ? (hasSW ? x0 - pad : x0) : x0 + pad;
        const ex = hasE ? (hasSE ? x0 + S + pad : x0 + S) : x0 + S - pad;
        segments.push({ x1: sx, y1: y0 + S - pad, x2: ex, y2: y0 + S - pad });
      }
      if (!hasW) {
        const sy = hasN ? (hasNW ? y0 - pad : y0) : y0 + pad;
        const ey = hasS ? (hasSW ? y0 + S + pad : y0 + S) : y0 + S - pad;
        segments.push({ x1: x0 + pad, y1: sy, x2: x0 + pad, y2: ey });
      }
      if (!hasE) {
        const sy = hasN ? (hasNE ? y0 - pad : y0) : y0 + pad;
        const ey = hasS ? (hasSE ? y0 + S + pad : y0 + S) : y0 + S - pad;
        segments.push({ x1: x0 + S - pad, y1: sy, x2: x0 + S - pad, y2: ey });
      }
    }

    return segments;
  }

  function getPolyominoFillRects(cells, pad) {
    const set = buildCellSet(cells);
    const rects = [];
    const S = CELL_SIZE;

    for (const { x, y } of cells) {
      const x0 = x * S;
      const y0 = y * S;
      rects.push({ x: x0 + pad, y: y0 + pad, w: S - 2 * pad, h: S - 2 * pad });

      if (pad > 0) {
        const hasE = set.has(cellKey(x + 1, y));
        const hasS = set.has(cellKey(x, y + 1));
        const hasSE = set.has(cellKey(x + 1, y + 1));

        if (hasE) {
          rects.push({ x: x0 + S - pad, y: y0 + pad, w: 2 * pad, h: S - 2 * pad });
        }
        if (hasS) {
          rects.push({ x: x0 + pad, y: y0 + S - pad, w: S - 2 * pad, h: 2 * pad });
        }
        if (hasE && hasS && hasSE) {
          rects.push({ x: x0 + S - pad, y: y0 + S - pad, w: 2 * pad, h: 2 * pad });
        }
      }
    }

    return rects;
  }

  function getLabelAnchorCell(cells) {
    if (!cells.length) return null;
    let sumX = 0;
    let sumY = 0;
    for (const c of cells) {
      sumX += c.x;
      sumY += c.y;
    }
    const cx = sumX / cells.length;
    const cy = sumY / cells.length;
    let best = cells[0];
    let bestDist = Infinity;
    for (const c of cells) {
      const d = (c.x - cx) ** 2 + (c.y - cy) ** 2;
      if (d < bestDist) {
        bestDist = d;
        best = c;
      }
    }
    return best;
  }

  function getFloorColor(h, schematic) {
    if (schematic) {
      if (h === 0) return '#ffffff';
      if (h < 0) return '#e2e8f0';
      const shade = Math.max(210, Math.round(255 - h * 9));
      return `rgb(${shade},${shade},${shade})`;
    }
    if (h === 0) return '#1c2331';
    if (h < 0) {
      const t = clamp(Math.abs(h) / 2.0, 0, 1);
      const r = Math.round(26 - t * 14);
      const g = Math.round(36 - t * 14);
      const b = Math.round(54 + t * 14);
      return `rgb(${r},${g},${b})`;
    }
    const t = clamp(h / 5.0, 0, 1);
    const r = Math.round(34 + t * 58);
    const g = Math.round(44 + t * 62);
    const b = Math.round(62 + t * 66);
    return `rgb(${r},${g},${b})`;
  }

  // Application State
  const state = {
    mapShape: 'rect',
    cols: 16,
    rows: 12,
    diameter: 14,
    heights: createEmptyHeights(16, 12, 0),
    elements: [],
    selectedElementId: null,
    activeCell: null,
    tool: 'select',
    eraseSubTool: 'erase',
    heightSubTool: 'paint',
    targetHeight: 0.5,
    placeType: 'cover',
    zoom: 1,
    options: {
      showGrid: true,
      showHeights: true,
      showLabels: true,
      schematicMode: false
    }
  };

  const history = {
    undoStack: [],
    redoStack: []
  };

  // Cached DOM references
  const dom = {
    gridShape: document.getElementById('grid-shape'),
    gridRectFields: document.getElementById('grid-rect-fields'),
    gridCircleFields: document.getElementById('grid-circle-fields'),
    gridCols: document.getElementById('grid-cols'),
    gridRows: document.getElementById('grid-rows'),
    gridDiameter: document.getElementById('grid-diameter'),
    btnApplyGrid: document.getElementById('btn-apply-grid'),
    btnZoomOut: document.getElementById('btn-zoom-out'),
    zoomLabel: document.getElementById('zoom-label'),
    btnZoomIn: document.getElementById('btn-zoom-in'),
    btnZoomFit: document.getElementById('btn-zoom-fit'),
    btnUndo: document.getElementById('btn-undo'),
    btnRedo: document.getElementById('btn-redo'),
    btnClear: document.getElementById('btn-clear'),
    btnSaveJson: document.getElementById('btn-save-json'),
    btnLoadJson: document.getElementById('btn-load-json'),
    fileLoadJson: document.getElementById('file-load-json'),
    btnExportPng: document.getElementById('btn-export-png'),
    btnExportSchematic: document.getElementById('btn-export-schematic'),
    toolButtons: Array.from(document.querySelectorAll('[data-tool]')),
    eraseSubButtons: Array.from(document.querySelectorAll('[data-erase-sub]')),
    panelHeightTools: document.getElementById('panel-height-tools'),
    heightSubButtons: Array.from(document.querySelectorAll('[data-height-sub]')),
    btnHeightDec: document.getElementById('btn-height-dec'),
    heightValueDisplay: document.getElementById('height-value-display'),
    btnHeightInc: document.getElementById('btn-height-inc'),
    heightPresets: Array.from(document.querySelectorAll('[data-height-preset]')),
    panelElementPalette: document.getElementById('panel-element-palette'),
    paletteItems: Array.from(document.querySelectorAll('[data-el-type]')),
    optShowGrid: document.getElementById('opt-show-grid'),
    optShowHeights: document.getElementById('opt-show-heights'),
    optShowLabels: document.getElementById('opt-show-labels'),
    optSchematicMode: document.getElementById('opt-schematic-mode'),
    viewport: document.getElementById('viewport'),
    mapSvg: document.getElementById('map-svg'),
    layerFloor: document.getElementById('layer-floor'),
    layerGrid: document.getElementById('layer-grid'),
    layerElements: document.getElementById('layer-elements'),
    layerHandles: document.getElementById('layer-handles'),
    statusCoords: document.getElementById('status-coords'),
    statusFloorHeight: document.getElementById('status-floor-height'),
    statusHint: document.getElementById('status-hint'),
    inspectorEmpty: document.getElementById('inspector-empty'),
    inspectorElement: document.getElementById('inspector-element'),
    propType: document.getElementById('prop-type'),
    propLabel: document.getElementById('prop-label'),
    propHeightDec: document.getElementById('prop-height-dec'),
    propHeightVal: document.getElementById('prop-height-val'),
    propHeightInc: document.getElementById('prop-height-inc'),
    propColor: document.getElementById('prop-color'),
    btnPropColorReset: document.getElementById('btn-prop-color-reset'),
    propRotationRow: document.getElementById('prop-rotation-row'),
    btnPropRotate: document.getElementById('btn-prop-rotate'),
    propCellCount: document.getElementById('prop-cell-count'),
    propActiveCell: document.getElementById('prop-active-cell'),
    btnExtN: document.getElementById('btn-ext-n'),
    btnExtS: document.getElementById('btn-ext-s'),
    btnExtW: document.getElementById('btn-ext-w'),
    btnExtE: document.getElementById('btn-ext-e'),
    btnRemoveCell: document.getElementById('btn-remove-cell'),
    btnDuplicateEl: document.getElementById('btn-duplicate-el'),
    btnDeleteEl: document.getElementById('btn-delete-el')
  };

  function getSelectedElement() {
    if (!state.selectedElementId) return null;
    return state.elements.find((el) => el.id === state.selectedElementId) || null;
  }

  function ensureValidSelection() {
    const el = getSelectedElement();
    if (!el || el.cells.length === 0) {
      state.selectedElementId = null;
      state.activeCell = null;
      return null;
    }
    if (!state.activeCell || !hasCell(el.cells, state.activeCell.x, state.activeCell.y)) {
      state.activeCell = { x: el.cells[0].x, y: el.cells[0].y };
    }
    return el;
  }

  // Snapshot & History
  function captureSnapshot() {
    return JSON.stringify({
      mapShape: state.mapShape,
      cols: state.cols,
      rows: state.rows,
      diameter: state.diameter,
      heights: state.heights,
      elements: state.elements,
      selectedElementId: state.selectedElementId,
      activeCell: state.activeCell
    });
  }

  function applySnapshot(snapshotStr) {
    const data = JSON.parse(snapshotStr);
    state.mapShape = data.mapShape === 'circle' ? 'circle' : 'rect';
    state.cols = data.cols;
    state.rows = data.rows;
    state.diameter = data.diameter || data.cols;
    state.heights = data.heights;
    state.elements = data.elements;
    state.selectedElementId = data.selectedElementId;
    state.activeCell = data.activeCell;
    ensureValidSelection();
    persistState();
    syncInputsFromState();
    render();
  }

  function pushUndo(prevSnapshot) {
    const snap = prevSnapshot || captureSnapshot();
    if (history.undoStack.length > 0 && history.undoStack[history.undoStack.length - 1] === snap) {
      return;
    }
    history.undoStack.push(snap);
    if (history.undoStack.length > MAX_HISTORY) {
      history.undoStack.shift();
    }
    history.redoStack = [];
    updateHistoryButtons();
  }

  function undo() {
    if (history.undoStack.length === 0) return;
    history.redoStack.push(captureSnapshot());
    const prev = history.undoStack.pop();
    applySnapshot(prev);
    updateHistoryButtons();
  }

  function redo() {
    if (history.redoStack.length === 0) return;
    history.undoStack.push(captureSnapshot());
    const next = history.redoStack.pop();
    applySnapshot(next);
    updateHistoryButtons();
  }

  function updateHistoryButtons() {
    dom.btnUndo.disabled = history.undoStack.length === 0;
    dom.btnRedo.disabled = history.redoStack.length === 0;
  }

  function persistState() {
    try {
      const payload = {
        version: 1,
        shape: state.mapShape,
        cols: state.cols,
        rows: state.rows,
        heights: state.heights,
        elements: state.elements,
        options: state.options
      };
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    } catch (_) {
      // Ignore storage quota or private mode issues
    }
  }

  function restoreFromStorage() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return false;
      const data = JSON.parse(raw);
      return loadMapData(data, false);
    } catch (_) {
      return false;
    }
  }

  function loadMapData(data, recordUndo = true) {
    if (!data || typeof data !== 'object') return false;
    const cols = clamp(parseInt(data.cols, 10) || 16, MIN_GRID, MAX_GRID);
    const rows = clamp(parseInt(data.rows, 10) || 12, MIN_GRID, MAX_GRID);

    const heights = createEmptyHeights(cols, rows, 0);
    if (Array.isArray(data.heights)) {
      for (let y = 0; y < rows; y++) {
        if (!Array.isArray(data.heights[y])) continue;
        for (let x = 0; x < cols; x++) {
          const rawVal = data.heights[y][x];
          if (rawVal === null) {
            heights[y][x] = null;
          } else {
            const v = Number(rawVal);
            if (Number.isFinite(v)) {
              heights[y][x] = clamp(snapHalf(v), MIN_FLOOR_HEIGHT, MAX_FLOOR_HEIGHT);
            }
          }
        }
      }
    }

    const elements = [];
    if (Array.isArray(data.elements)) {
      for (const rawEl of data.elements) {
        if (!rawEl || !Array.isArray(rawEl.cells)) continue;
        const type = ELEMENT_TYPES[rawEl.type] ? rawEl.type : 'cover';
        const seen = new Set();
        const cells = [];
        for (const c of rawEl.cells) {
          if (!c) continue;
          const cx = parseInt(c.x, 10);
          const cy = parseInt(c.y, 10);
          if (isCellActive(cx, cy, heights)) {
            const k = cellKey(cx, cy);
            if (!seen.has(k)) {
              seen.add(k);
              cells.push({ x: cx, y: cy });
            }
          }
        }
        if (cells.length === 0) continue;
        const h = Number.isFinite(Number(rawEl.height))
          ? clamp(snapHalf(Number(rawEl.height)), MIN_EL_HEIGHT, MAX_EL_HEIGHT)
          : ELEMENT_TYPES[type].defaultHeight;

        elements.push({
          id: typeof rawEl.id === 'string' && rawEl.id ? rawEl.id : makeId(),
          type,
          cells,
          height: h,
          label: typeof rawEl.label === 'string' ? rawEl.label : '',
          color: typeof rawEl.color === 'string' && /^#[0-9a-fA-F]{6}$/.test(rawEl.color) ? rawEl.color : null,
          rotation: [0, 90, 180, 270].includes(rawEl.rotation) ? rawEl.rotation : 0
        });
      }
    }

    if (recordUndo) {
      pushUndo(captureSnapshot());
    }

    state.mapShape = data.shape === 'circle' ? 'circle' : 'rect';
    state.cols = cols;
    state.rows = rows;
    state.diameter = state.mapShape === 'circle' ? cols : state.diameter;
    state.heights = heights;
    state.elements = elements;
    state.selectedElementId = null;
    state.activeCell = null;

    if (data.options && typeof data.options === 'object') {
      state.options.showGrid = data.options.showGrid !== false;
      state.options.showHeights = data.options.showHeights !== false;
      state.options.showLabels = data.options.showLabels !== false;
      state.options.schematicMode = Boolean(data.options.schematicMode);
    }

    persistState();
    syncInputsFromState();
    render();
    return true;
  }

  // Grid & Coordinate math
  function getSvgLogicalSize() {
    return {
      width: AXIS_MARGIN + state.cols * CELL_SIZE + 8,
      height: AXIS_MARGIN + state.rows * CELL_SIZE + 8
    };
  }

  function clientToSvgCoords(clientX, clientY) {
    const rect = dom.mapSvg.getBoundingClientRect();
    const { width, height } = getSvgLogicalSize();
    const scaleX = rect.width / width;
    const scaleY = rect.height / height;
    return {
      x: (clientX - rect.left) / scaleX,
      y: (clientY - rect.top) / scaleY,
      scale: scaleX
    };
  }

  function clientToCell(clientX, clientY) {
    const pt = clientToSvgCoords(clientX, clientY);
    const gx = Math.floor((pt.x - AXIS_MARGIN) / CELL_SIZE);
    const gy = Math.floor((pt.y - AXIS_MARGIN) / CELL_SIZE);
    if (!inBounds(gx, gy)) return null;
    return { x: gx, y: gy };
  }

  function findTopElementAt(x, y) {
    // Check non-zone elements from top to bottom, then zone elements
    for (let i = state.elements.length - 1; i >= 0; i--) {
      const el = state.elements[i];
      if (el.type !== 'zone' && hasCell(el.cells, x, y)) return el;
    }
    for (let i = state.elements.length - 1; i >= 0; i--) {
      const el = state.elements[i];
      if (el.type === 'zone' && hasCell(el.cells, x, y)) return el;
    }
    return null;
  }

  // Grid Operations
  function pruneElementsToActiveCells(elements, heights) {
    const next = [];
    for (const el of elements) {
      const kept = el.cells.filter((cell) => isCellActive(cell.x, cell.y, heights));
      if (kept.length > 0) {
        next.push({ ...el, cells: kept });
      }
    }
    return next;
  }

  function applyGridShape() {
    const shape = dom.gridShape.value === 'circle' ? 'circle' : 'rect';
    const prevShape = state.mapShape;

    if (shape === 'circle') {
      const d = clamp(Math.round(parseInt(dom.gridDiameter.value, 10) || 14), MIN_DIAMETER, MAX_GRID);
      pushUndo(captureSnapshot());
      const nextHeights = createCircleHeights(d, state.heights);
      state.mapShape = 'circle';
      state.diameter = d;
      state.cols = d;
      state.rows = d;
      state.heights = nextHeights;
      state.elements = pruneElementsToActiveCells(state.elements, nextHeights);
      ensureValidSelection();
      persistState();
      syncInputsFromState();
      render();
      return;
    }

    const c = clamp(Math.round(parseInt(dom.gridCols.value, 10) || 16), MIN_GRID, MAX_GRID);
    const r = clamp(Math.round(parseInt(dom.gridRows.value, 10) || 12), MIN_GRID, MAX_GRID);
    if (prevShape === 'rect' && c === state.cols && r === state.rows) {
      dom.gridCols.value = String(c);
      dom.gridRows.value = String(r);
      return;
    }

    pushUndo(captureSnapshot());

    const nextHeights = createEmptyHeights(c, r, 0);
    for (let y = 0; y < Math.min(r, state.rows); y++) {
      for (let x = 0; x < Math.min(c, state.cols); x++) {
        const val = state.heights[y][x];
        // Restore circle voids to 0 when explicitly switching back to Rectangle; preserve carved voids in Rectangle
        nextHeights[y][x] = val === null ? (prevShape === 'circle' ? 0 : null) : val;
      }
    }

    state.mapShape = 'rect';
    state.cols = c;
    state.rows = r;
    state.heights = nextHeights;
    state.elements = pruneElementsToActiveCells(state.elements, nextHeights);
    ensureValidSelection();
    persistState();
    syncInputsFromState();
    render();
  }

  function clearMap() {
    pushUndo(captureSnapshot());
    state.heights =
      state.mapShape === 'circle'
        ? createCircleHeights(state.diameter)
        : createEmptyHeights(state.cols, state.rows, 0);
    state.elements = [];
    state.selectedElementId = null;
    state.activeCell = null;
    persistState();
    render();
  }

  // Element Mutations
  function createElementAt(x, y, type) {
    if (!isCellActive(x, y)) return null;
    const meta = ELEMENT_TYPES[type] || ELEMENT_TYPES.cover;
    pushUndo(captureSnapshot());

    const el = {
      id: makeId(),
      type,
      cells: [{ x, y }],
      height: meta.defaultHeight,
      label: '',
      color: null,
      rotation: 0
    };
    state.elements.push(el);
    state.selectedElementId = el.id;
    state.activeCell = { x, y };
    setTool('select');
    persistState();
    render();
    return el;
  }

  function extendActiveCell(dx, dy) {
    const el = ensureValidSelection();
    if (!el || !state.activeCell) return;
    const nx = state.activeCell.x + dx;
    const ny = state.activeCell.y + dy;
    if (!isCellActive(nx, ny)) return;
    if (hasCell(el.cells, nx, ny)) {
      state.activeCell = { x: nx, y: ny };
      render();
      return;
    }

    pushUndo(captureSnapshot());
    el.cells.push({ x: nx, y: ny });
    state.activeCell = { x: nx, y: ny };
    persistState();
    render();
  }

  function removeActiveCell() {
    const el = ensureValidSelection();
    if (!el || !state.activeCell || el.cells.length <= 1) return;

    pushUndo(captureSnapshot());
    const idx = el.cells.findIndex((c) => c.x === state.activeCell.x && c.y === state.activeCell.y);
    if (idx !== -1) {
      el.cells.splice(idx, 1);
    }
    const nextIdx = clamp(idx - 1, 0, el.cells.length - 1);
    state.activeCell = { x: el.cells[nextIdx].x, y: el.cells[nextIdx].y };
    persistState();
    render();
  }

  function duplicateSelectedElement() {
    const el = ensureValidSelection();
    if (!el) return;

    // Try offsets (1,0), (0,1), (-1,0), (0,-1), or (0,0)
    const offsets = [
      { dx: 1, dy: 0 },
      { dx: 0, dy: 1 },
      { dx: -1, dy: 0 },
      { dx: 0, dy: -1 },
      { dx: 1, dy: 1 },
      { dx: 0, dy: 0 }
    ];
    let chosen = null;
    for (const off of offsets) {
      const fits = el.cells.every((c) => isCellActive(c.x + off.dx, c.y + off.dy));
      if (fits) {
        chosen = off;
        break;
      }
    }
    if (!chosen) return;

    pushUndo(captureSnapshot());
    const copy = {
      ...el,
      id: makeId(),
      cells: el.cells.map((c) => ({ x: c.x + chosen.dx, y: c.y + chosen.dy }))
    };
    state.elements.push(copy);
    state.selectedElementId = copy.id;
    state.activeCell = { x: copy.cells[0].x, y: copy.cells[0].y };
    persistState();
    render();
  }

  function deleteSelectedElement() {
    const el = getSelectedElement();
    if (!el) return;
    pushUndo(captureSnapshot());
    state.elements = state.elements.filter((item) => item.id !== el.id);
    state.selectedElementId = null;
    state.activeCell = null;
    persistState();
    render();
  }

  function rotateSelectedElement() {
    const el = getSelectedElement();
    if (!el) return;
    pushUndo(captureSnapshot());
    el.rotation = (el.rotation + 90) % 360;
    persistState();
    render();
  }

  // UI Sync
  function setTool(tool) {
    const prevTool = state.tool;
    state.tool = tool;
    for (const btn of dom.toolButtons) {
      btn.classList.toggle('active', btn.dataset.tool === tool);
    }
    if ((prevTool === 'erase') !== (tool === 'erase')) {
      renderFloorLayer();
    }
    updateStatusHint();
  }

  function setEraseSubTool(sub) {
    state.eraseSubTool = sub === 'restore' ? 'restore' : 'erase';
    for (const btn of dom.eraseSubButtons) {
      btn.classList.toggle('active', btn.dataset.eraseSub === state.eraseSubTool);
    }
    updateStatusHint();
  }

  function updateShapeInputVisibility(shape = dom.gridShape.value) {
    const isCircle = shape === 'circle';
    dom.gridRectFields.classList.toggle('hidden', isCircle);
    dom.gridCircleFields.classList.toggle('hidden', !isCircle);
  }

  function setHeightSubTool(sub) {
    state.heightSubTool = sub;
    for (const btn of dom.heightSubButtons) {
      btn.classList.toggle('active', btn.dataset.heightSub === sub);
    }
    updateStatusHint();
  }

  function setTargetHeight(h) {
    state.targetHeight = clamp(snapHalf(h), MIN_FLOOR_HEIGHT, MAX_FLOOR_HEIGHT);
    dom.heightValueDisplay.textContent = formatHeight(state.targetHeight, true);
    for (const btn of dom.heightPresets) {
      const val = parseFloat(btn.dataset.heightPreset);
      btn.classList.toggle('active', val === state.targetHeight);
    }
  }

  function setPlaceType(type) {
    if (!ELEMENT_TYPES[type]) return;
    state.placeType = type;
    for (const item of dom.paletteItems) {
      item.classList.toggle('active', item.dataset.elType === type);
    }
  }

  function setZoom(newZoom) {
    state.zoom = clamp(Math.round(newZoom * 100) / 100, 0.35, 2.5);
    dom.zoomLabel.textContent = `${Math.round(state.zoom * 100)}%`;
    applySvgDimensions();
  }

  function fitZoom() {
    const { width, height } = getSvgLogicalSize();
    const availW = Math.max(200, dom.viewport.clientWidth - 48);
    const availH = Math.max(200, dom.viewport.clientHeight - 48);
    const ratio = Math.min(availW / width, availH / height);
    setZoom(clamp(ratio, 0.35, 2.0));
  }

  function applySvgDimensions() {
    const { width, height } = getSvgLogicalSize();
    dom.mapSvg.setAttribute('viewBox', `0 0 ${width} ${height}`);
    dom.mapSvg.style.width = `${Math.round(width * state.zoom)}px`;
    dom.mapSvg.style.height = `${Math.round(height * state.zoom)}px`;
  }

  function syncInputsFromState() {
    dom.gridShape.value = state.mapShape;
    updateShapeInputVisibility(state.mapShape);
    dom.gridCols.value = String(state.cols);
    dom.gridRows.value = String(state.rows);
    dom.gridDiameter.value = String(state.diameter);
    dom.optShowGrid.checked = state.options.showGrid;
    dom.optShowHeights.checked = state.options.showHeights;
    dom.optShowLabels.checked = state.options.showLabels;
    dom.optSchematicMode.checked = state.options.schematicMode;
    setTargetHeight(state.targetHeight);
    setPlaceType(state.placeType);
    setTool(state.tool);
    setEraseSubTool(state.eraseSubTool);
    setHeightSubTool(state.heightSubTool);
    dom.zoomLabel.textContent = `${Math.round(state.zoom * 100)}%`;
  }

  function updateStatusHint() {
    if (state.tool === 'select') {
      dom.statusHint.textContent =
        'Clic sur une case d\'un élément pour l\'activer • Tirez/cliquez les poignées ambre (N/S/E/O) pour étendre ou rétracter chaque case.';
    } else if (state.tool === 'erase') {
      dom.statusHint.textContent =
        state.eraseSubTool === 'erase'
          ? 'Cliquez/glissez pour supprimer des cases de la carte • Clic droit pour restaurer.'
          : 'Cliquez/glissez sur les emplacements vides pour restaurer des cases • Clic droit pour supprimer.';
    } else if (state.tool === 'height') {
      dom.statusHint.textContent =
        state.heightSubTool === 'paint'
          ? `Peindre le sol à ${formatHeight(state.targetHeight, true)} (glissez sur les cases).`
          : 'Clic gauche : +0.5h • Clic droit : -0.5h (incrément d\'une demi-hauteur d\'homme).';
    } else {
      const meta = ELEMENT_TYPES[state.placeType];
      dom.statusHint.textContent = `Cliquez une case pour déposer : ${meta.name} (${formatHeight(meta.defaultHeight)}).`;
    }
  }

  function updateInspector() {
    const el = ensureValidSelection();
    if (!el) {
      dom.inspectorEmpty.classList.remove('hidden');
      dom.inspectorElement.classList.add('hidden');
      return;
    }

    dom.inspectorEmpty.classList.add('hidden');
    dom.inspectorElement.classList.remove('hidden');

    const meta = ELEMENT_TYPES[el.type];
    dom.propType.value = el.type;
    if (document.activeElement !== dom.propLabel) {
      dom.propLabel.value = el.label || '';
    }
    dom.propHeightVal.textContent = formatHeight(el.height);
    dom.propColor.value = el.color || meta.fill;
    dom.propRotationRow.classList.toggle('hidden', !meta.rotatable);

    const n = el.cells.length;
    dom.propCellCount.textContent = `${n} case${n > 1 ? 's' : ''}`;
    dom.propActiveCell.textContent = state.activeCell ? `(${state.activeCell.x + 1}, ${state.activeCell.y + 1})` : '—';

    dom.btnRemoveCell.disabled = n <= 1;

    if (state.activeCell) {
      const { x, y } = state.activeCell;
      dom.btnExtN.disabled = !isCellActive(x, y - 1) || hasCell(el.cells, x, y - 1);
      dom.btnExtS.disabled = !isCellActive(x, y + 1) || hasCell(el.cells, x, y + 1);
      dom.btnExtW.disabled = !isCellActive(x - 1, y) || hasCell(el.cells, x - 1, y);
      dom.btnExtE.disabled = !isCellActive(x + 1, y) || hasCell(el.cells, x + 1, y);
    }
  }

  // SVG Creation Helper
  function svgEl(tag, attrs = {}) {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      node.setAttribute(k, String(v));
    }
    return node;
  }

  // Rendering: SVG Layers
  function render() {
    applySvgDimensions();
    renderFloorLayer();
    renderGridLayer();
    renderElementsLayer();
    renderHandlesLayer();
    updateInspector();
  }

  function renderFloorLayer() {
    const layer = dom.layerFloor;
    layer.innerHTML = '';

    const schematic = state.options.schematicMode;
    const g = svgEl('g', { transform: `translate(${AXIS_MARGIN}, ${AXIS_MARGIN})` });
    const S = CELL_SIZE;

    // Margin backdrop
    layer.appendChild(
      svgEl('rect', {
        x: 0,
        y: 0,
        width: AXIS_MARGIN + state.cols * S + 8,
        height: AXIS_MARGIN + state.rows * S + 8,
        fill: schematic ? '#f3f4f6' : '#10151e'
      })
    );

    for (let y = 0; y < state.rows; y++) {
      for (let x = 0; x < state.cols; x++) {
        const h = state.heights[y][x];
        const rx = x * S;
        const ry = y * S;

        if (h === null) {
          if (state.tool === 'erase') {
            g.appendChild(
              svgEl('rect', {
                x: rx + 2,
                y: ry + 2,
                width: S - 4,
                height: S - 4,
                fill: 'rgba(15, 19, 26, 0.45)',
                stroke: 'rgba(148, 163, 184, 0.22)',
                'stroke-width': 1,
                'stroke-dasharray': '3 3',
                'pointer-events': 'none'
              })
            );
          }
          continue;
        }

        g.appendChild(
          svgEl('rect', {
            x: rx,
            y: ry,
            width: S,
            height: S,
            fill: getFloorColor(h, schematic)
          })
        );

        // Elevation relief edges where this cell is higher than an active neighbor
        const bevelColor = schematic ? 'rgba(0,0,0,0.22)' : 'rgba(0,0,0,0.45)';
        const highlightColor = schematic ? 'rgba(255,255,255,0.4)' : 'rgba(255,255,255,0.14)';

        const hN = y > 0 && state.heights[y - 1][x] !== null ? state.heights[y - 1][x] : h;
        const hS = y < state.rows - 1 && state.heights[y + 1][x] !== null ? state.heights[y + 1][x] : h;
        const hW = x > 0 && state.heights[y][x - 1] !== null ? state.heights[y][x - 1] : h;
        const hE = x < state.cols - 1 && state.heights[y][x + 1] !== null ? state.heights[y][x + 1] : h;

        if (h > hN) {
          g.appendChild(svgEl('rect', { x: rx, y: ry, width: S, height: 3, fill: highlightColor }));
        }
        if (h > hW) {
          g.appendChild(svgEl('rect', { x: rx, y: ry, width: 3, height: S, fill: highlightColor }));
        }
        if (h > hS) {
          g.appendChild(svgEl('rect', { x: rx, y: ry + S - 4, width: S, height: 4, fill: bevelColor }));
        }
        if (h > hE) {
          g.appendChild(svgEl('rect', { x: rx + S - 4, y: ry, width: 4, height: S, fill: bevelColor }));
        }

        if (state.options.showHeights && h !== 0) {
          const text = svgEl('text', {
            x: rx + S - 4,
            y: ry + S - 5,
            'text-anchor': 'end',
            'font-size': '10',
            'font-family': 'Consolas, monospace',
            'font-weight': '700',
            fill: schematic ? '#334155' : h > 0 ? '#93c5fd' : '#60a5fa',
            'pointer-events': 'none'
          });
          text.textContent = formatHeight(h, true);
          g.appendChild(text);
        }
      }
    }

    layer.appendChild(g);
  }

  function renderGridLayer() {
    const layer = dom.layerGrid;
    layer.innerHTML = '';

    const schematic = state.options.schematicMode;
    const S = CELL_SIZE;
    const totalW = state.cols * S;
    const totalH = state.rows * S;

    const g = svgEl('g', {
      transform: `translate(${AXIS_MARGIN}, ${AXIS_MARGIN})`,
      'pointer-events': 'none'
    });

    // Axis numbers
    const axisColor = schematic ? '#475569' : '#64748b';
    for (let x = 0; x < state.cols; x++) {
      const lbl = svgEl('text', {
        x: x * S + S / 2,
        y: -7,
        'text-anchor': 'middle',
        'font-size': '10',
        'font-family': 'Consolas, monospace',
        fill: axisColor
      });
      lbl.textContent = String(x + 1);
      g.appendChild(lbl);
    }

    for (let y = 0; y < state.rows; y++) {
      const lbl = svgEl('text', {
        x: -7,
        y: y * S + S / 2 + 3,
        'text-anchor': 'end',
        'font-size': '10',
        'font-family': 'Consolas, monospace',
        fill: axisColor
      });
      lbl.textContent = String(y + 1);
      g.appendChild(lbl);
    }

    const { gridLines, borderLines } = getActiveGridSegments(state.heights, S);

    if (state.options.showGrid) {
      const stroke = schematic ? 'rgba(0,0,0,0.14)' : 'rgba(148,163,184,0.16)';
      for (const seg of gridLines) {
        g.appendChild(
          svgEl('line', {
            x1: seg.x1,
            y1: seg.y1,
            x2: seg.x2,
            y2: seg.y2,
            stroke,
            'stroke-width': 1
          })
        );
      }
    }

    // Outer map silhouette border (traces deleted/circular cell edges)
    const borderStroke = schematic ? '#1e293b' : '#475569';
    for (const seg of borderLines) {
      g.appendChild(
        svgEl('line', {
          x1: seg.x1,
          y1: seg.y1,
          x2: seg.x2,
          y2: seg.y2,
          stroke: borderStroke,
          'stroke-width': 1.5,
          'stroke-linecap': 'square'
        })
      );
    }

    layer.appendChild(g);
  }

  function renderElementsLayer() {
    const layer = dom.layerElements;
    layer.innerHTML = '';

    const schematic = state.options.schematicMode;
    const g = svgEl('g', { transform: `translate(${AXIS_MARGIN}, ${AXIS_MARGIN})` });

    const ordered = [
      ...state.elements.filter((e) => e.type === 'zone'),
      ...state.elements.filter((e) => e.type !== 'zone')
    ];

    for (const el of ordered) {
      g.appendChild(renderSingleElementSvg(el, schematic));
    }

    layer.appendChild(g);
  }

  function renderSingleElementSvg(el, schematic) {
    const meta = ELEMENT_TYPES[el.type] || ELEMENT_TYPES.cover;
    const S = CELL_SIZE;
    const pad = meta.pad;
    const fill = schematic ? meta.schematicFill : el.color || meta.fill;
    const stroke = schematic ? meta.schematicStroke : meta.stroke;
    const isSelected = el.id === state.selectedElementId;

    const group = svgEl('g', { 'data-el-id': el.id });

    // Drop shadow for elevated non-zone elements
    if (el.type !== 'zone' && el.height > 0 && !schematic) {
      const sh = clamp(el.height * 2.5, 2, 10);
      const shadowG = svgEl('g', {
        transform: `translate(${sh}, ${sh})`,
        opacity: '0.45',
        'pointer-events': 'none'
      });
      if (el.type === 'pillar') {
        for (const { x, y } of el.cells) {
          shadowG.appendChild(
            svgEl('circle', {
              cx: x * S + S / 2,
              cy: y * S + S / 2,
              r: S * 0.34,
              fill: '#000000'
            })
          );
        }
      } else {
        for (const r of getPolyominoFillRects(el.cells, pad)) {
          shadowG.appendChild(
            svgEl('rect', { x: r.x, y: r.y, width: r.w, height: r.h, fill: '#000000' })
          );
        }
      }
      group.appendChild(shadowG);
    }

    // Main fill geometry
    if (el.type === 'pillar') {
      renderPillarSvg(group, el, fill, stroke, schematic);
    } else {
      const fillOpacity = el.type === 'zone' ? (schematic ? '0.3' : '0.24') : el.type === 'glass' ? '0.45' : '1';
      for (const r of getPolyominoFillRects(el.cells, pad)) {
        group.appendChild(
          svgEl('rect', {
            x: r.x,
            y: r.y,
            width: r.w,
            height: r.h,
            fill,
            'fill-opacity': fillOpacity,
            'pointer-events': 'none'
          })
        );
      }

      // Internal faint cell lines so multi-cell elements clearly show cell boundaries
      if (el.cells.length > 1 && el.type !== 'wall') {
        const set = buildCellSet(el.cells);
        const internalColor = schematic ? 'rgba(255,255,255,0.2)' : 'rgba(255,255,255,0.12)';
        for (const { x, y } of el.cells) {
          if (set.has(cellKey(x + 1, y))) {
            group.appendChild(
              svgEl('line', {
                x1: (x + 1) * S,
                y1: y * S + pad,
                x2: (x + 1) * S,
                y2: (y + 1) * S - pad,
                stroke: internalColor,
                'stroke-width': 1,
                'stroke-dasharray': '3 3',
                'pointer-events': 'none'
              })
            );
          }
          if (set.has(cellKey(x, y + 1))) {
            group.appendChild(
              svgEl('line', {
                x1: x * S + pad,
                y1: (y + 1) * S,
                x2: (x + 1) * S - pad,
                y2: (y + 1) * S,
                stroke: internalColor,
                'stroke-width': 1,
                'stroke-dasharray': '3 3',
                'pointer-events': 'none'
              })
            );
          }
        }
      }

      // Type-specific decorative overlays
      renderTypeDetailsSvg(group, el, stroke, schematic);

      // Unified outer perimeter stroke
      const segs = getPolyominoOutlineSegments(el.cells, pad);
      const strokeWidth = el.type === 'wall' ? (schematic ? 3 : 2.5) : el.type === 'glass' ? 2 : 1.75;
      for (const seg of segs) {
        const lineAttrs = {
          x1: seg.x1,
          y1: seg.y1,
          x2: seg.x2,
          y2: seg.y2,
          stroke,
          'stroke-width': strokeWidth,
          'stroke-linecap': 'square',
          'pointer-events': 'none'
        };
        if (el.type === 'zone') {
          lineAttrs['stroke-dasharray'] = '5 4';
        }
        group.appendChild(svgEl('line', lineAttrs));
      }
    }

    // Label & Height tag anchored on nearest cell to centroid
    if (state.options.showLabels) {
      const anchor = getLabelAnchorCell(el.cells);
      if (anchor) {
        const cx = anchor.x * S + S / 2;
        const cy = anchor.y * S + S / 2;
        const textFill = schematic
          ? el.type === 'wall' || el.type === 'tall' || el.type === 'pillar'
            ? '#ffffff'
            : '#0f172a'
          : '#f8fafc';

        const hasName = Boolean(el.label && el.label.trim());
        const showH = el.height > 0 || el.type !== 'zone';

        if (hasName) {
          const nameEl = svgEl('text', {
            x: cx,
            y: showH ? cy - 2 : cy + 4,
            'text-anchor': 'middle',
            'font-size': '10',
            'font-weight': '700',
            'font-family': 'Segoe UI, sans-serif',
            fill: textFill,
            'pointer-events': 'none'
          });
          nameEl.textContent = el.label.trim().slice(0, 10);
          group.appendChild(nameEl);
        }

        if (showH) {
          const hEl = svgEl('text', {
            x: cx,
            y: hasName ? cy + 11 : cy + 4,
            'text-anchor': 'middle',
            'font-size': '10',
            'font-weight': '700',
            'font-family': 'Consolas, monospace',
            fill: schematic ? textFill : '#e2e8f0',
            'pointer-events': 'none'
          });
          hEl.textContent = formatHeight(el.height);
          group.appendChild(hEl);
        }
      }
    }

    // Invisible interactive hit rects per cell for click/drag selection
    for (const { x, y } of el.cells) {
      const hitRect = svgEl('rect', {
        x: x * S,
        y: y * S,
        width: S,
        height: S,
        fill: 'transparent',
        class: isSelected ? 'svg-el-cell-selected' : 'svg-el-cell',
        'data-hit-el': el.id,
        'data-cell-x': x,
        'data-cell-y': y
      });
      group.appendChild(hitRect);
    }

    return group;
  }

  function renderPillarSvg(group, el, fill, stroke, schematic) {
    const S = CELL_SIZE;
    const set = buildCellSet(el.cells);
    const r = S * 0.34;
    const bridgeThickness = r * 1.1;

    for (const { x, y } of el.cells) {
      const cx = x * S + S / 2;
      const cy = y * S + S / 2;
      if (set.has(cellKey(x + 1, y))) {
        group.appendChild(
          svgEl('rect', {
            x: cx,
            y: cy - bridgeThickness / 2,
            width: S,
            height: bridgeThickness,
            fill,
            stroke,
            'stroke-width': 1.5,
            'pointer-events': 'none'
          })
        );
      }
      if (set.has(cellKey(x, y + 1))) {
        group.appendChild(
          svgEl('rect', {
            x: cx - bridgeThickness / 2,
            y: cy,
            width: bridgeThickness,
            height: S,
            fill,
            stroke,
            'stroke-width': 1.5,
            'pointer-events': 'none'
          })
        );
      }
    }

    for (const { x, y } of el.cells) {
      const cx = x * S + S / 2;
      const cy = y * S + S / 2;
      group.appendChild(
        svgEl('circle', {
          cx,
          cy,
          r,
          fill,
          stroke,
          'stroke-width': schematic ? 2 : 1.75,
          'pointer-events': 'none'
        })
      );
    }
  }

  function renderTypeDetailsSvg(group, el, stroke, schematic) {
    const S = CELL_SIZE;
    const set = buildCellSet(el.cells);

    if (el.type === 'table') {
      // Draw small chair dots around exposed outer edges
      const chairFill = schematic ? '#404040' : '#cbd5e1';
      const chairStroke = schematic ? '#000000' : '#475569';
      for (const { x, y } of el.cells) {
        const cx = x * S + S / 2;
        const cy = y * S + S / 2;
        if (!set.has(cellKey(x, y - 1))) {
          group.appendChild(svgEl('circle', { cx, cy: y * S + 3, r: 2.8, fill: chairFill, stroke: chairStroke, 'stroke-width': 0.8, 'pointer-events': 'none' }));
        }
        if (!set.has(cellKey(x, y + 1))) {
          group.appendChild(svgEl('circle', { cx, cy: (y + 1) * S - 3, r: 2.8, fill: chairFill, stroke: chairStroke, 'stroke-width': 0.8, 'pointer-events': 'none' }));
        }
        if (!set.has(cellKey(x - 1, y))) {
          group.appendChild(svgEl('circle', { cx: x * S + 3, cy, r: 2.8, fill: chairFill, stroke: chairStroke, 'stroke-width': 0.8, 'pointer-events': 'none' }));
        }
        if (!set.has(cellKey(x + 1, y))) {
          group.appendChild(svgEl('circle', { cx: (x + 1) * S - 3, cy, r: 2.8, fill: chairFill, stroke: chairStroke, 'stroke-width': 0.8, 'pointer-events': 'none' }));
        }
      }
    } else if (el.type === 'tall') {
      const detailStroke = schematic ? 'rgba(255,255,255,0.22)' : 'rgba(148,163,184,0.35)';
      for (const { x, y } of el.cells) {
        const x0 = x * S;
        const y0 = y * S;
        group.appendChild(
          svgEl('rect', {
            x: x0 + 8,
            y: y0 + 8,
            width: S - 16,
            height: S - 16,
            fill: 'none',
            stroke: detailStroke,
            'stroke-width': 1,
            'pointer-events': 'none'
          })
        );
      }
    } else if (el.type === 'glass') {
      const sheen = schematic ? '#6b7280' : '#bae6fd';
      for (const { x, y } of el.cells) {
        const x0 = x * S;
        const y0 = y * S;
        group.appendChild(
          svgEl('line', {
            x1: x0 + 11,
            y1: y0 + S - 11,
            x2: x0 + S - 11,
            y2: y0 + 11,
            stroke: sheen,
            'stroke-width': 1.2,
            opacity: '0.75',
            'pointer-events': 'none'
          })
        );
      }
    } else if (el.type === 'stairs') {
      const stepColor = schematic ? '#262626' : '#cbd5e1';
      for (const { x, y } of el.cells) {
        const cx = x * S + S / 2;
        const cy = y * S + S / 2;
        const cellG = svgEl('g', {
          transform: `rotate(${el.rotation}, ${cx}, ${cy})`,
          'pointer-events': 'none'
        });
        for (let i = -2; i <= 2; i++) {
          const sy = cy + i * 7;
          cellG.appendChild(
            svgEl('line', {
              x1: x * S + 5,
              y1: sy,
              x2: (x + 1) * S - 5,
              y2: sy,
              stroke: stepColor,
              'stroke-width': 1.25,
              opacity: '0.65'
            })
          );
        }
        // Up arrow
        cellG.appendChild(
          svgEl('path', {
            d: `M ${cx} ${cy - 13} L ${cx - 5} ${cy - 5} L ${cx + 5} ${cy - 5} Z`,
            fill: stepColor,
            opacity: '0.85'
          })
        );
        group.appendChild(cellG);
      }
    } else if (el.type === 'door') {
      const leafColor = schematic ? '#111827' : '#fde68a';
      for (const { x, y } of el.cells) {
        const x0 = x * S;
        const y0 = y * S;
        const cx = x0 + S / 2;
        const cy = y0 + S / 2;
        const cellG = svgEl('g', {
          transform: `rotate(${el.rotation}, ${cx}, ${cy})`,
          'pointer-events': 'none'
        });
        const hingeX = x0 + 8;
        const hingeY = cy;
        const doorLen = S - 16;
        // Door leaf open upward at 90 deg
        cellG.appendChild(
          svgEl('line', {
            x1: hingeX,
            y1: hingeY,
            x2: hingeX,
            y2: hingeY - doorLen * 0.72,
            stroke: leafColor,
            'stroke-width': 3,
            'stroke-linecap': 'round'
          })
        );
        // Swing arc
        cellG.appendChild(
          svgEl('path', {
            d: `M ${hingeX} ${hingeY - doorLen * 0.72} A ${doorLen * 0.72} ${doorLen * 0.72} 0 0 1 ${hingeX + doorLen * 0.72} ${hingeY}`,
            fill: 'none',
            stroke: leafColor,
            'stroke-width': 1.2,
            'stroke-dasharray': '3 3'
          })
        );
        group.appendChild(cellG);
      }
    }
  }

  function renderHandlesLayer() {
    const layer = dom.layerHandles;
    layer.innerHTML = '';

    const el = ensureValidSelection();
    if (!el || !state.activeCell) return;

    const S = CELL_SIZE;
    const g = svgEl('g', { transform: `translate(${AXIS_MARGIN}, ${AXIS_MARGIN})` });

    // Full element cyan selection perimeter
    const segs = getPolyominoOutlineSegments(el.cells, 0);
    for (const seg of segs) {
      g.appendChild(
        svgEl('line', {
          x1: seg.x1,
          y1: seg.y1,
          x2: seg.x2,
          y2: seg.y2,
          stroke: '#00d4ff',
          'stroke-width': 2.2,
          'pointer-events': 'none'
        })
      );
    }

    // Active cell highlight (amber)
    const ax = state.activeCell.x;
    const ay = state.activeCell.y;
    g.appendChild(
      svgEl('rect', {
        x: ax * S + 1.5,
        y: ay * S + 1.5,
        width: S - 3,
        height: S - 3,
        fill: 'rgba(255, 176, 32, 0.12)',
        stroke: '#ffb020',
        'stroke-width': 2.2,
        'pointer-events': 'none'
      })
    );

    // 4 directional handles on exposed active edges of activeCell
    for (const dir of DIRS) {
      const nx = ax + dir.dx;
      const ny = ay + dir.dy;
      if (!isCellActive(nx, ny) || hasCell(el.cells, nx, ny)) {
        continue;
      }
      const hx = ax * S + S / 2 + (dir.dx * S) / 2;
      const hy = ay * S + S / 2 + (dir.dy * S) / 2;

      const hg = svgEl('g', {
        class: `svg-handle-group ${dir.axisClass}`,
        'data-handle-dir': dir.key
      });

      hg.appendChild(
        svgEl('circle', {
          cx: hx,
          cy: hy,
          r: 8.5,
          class: 'svg-handle-circle'
        })
      );
      hg.appendChild(
        svgEl('line', {
          x1: hx - 3.5,
          y1: hy,
          x2: hx + 3.5,
          y2: hy,
          class: 'svg-handle-plus'
        })
      );
      hg.appendChild(
        svgEl('line', {
          x1: hx,
          y1: hy - 3.5,
          x2: hx,
          y2: hy + 3.5,
          class: 'svg-handle-plus'
        })
      );

      hg.addEventListener('pointerdown', (e) => {
        e.stopPropagation();
        startHandleDrag(e, el, dir);
      });

      g.appendChild(hg);
    }

    // Single-cell remove button if element has > 1 cell
    if (el.cells.length > 1) {
      const rx = (ax + 1) * S - 7;
      const ry = ay * S + 7;
      const rg = svgEl('g', {
        class: 'svg-remove-group',
        title: 'Retirer cette case'
      });

      rg.appendChild(
        svgEl('circle', {
          cx: rx,
          cy: ry,
          r: 7.5,
          class: 'svg-remove-circle'
        })
      );
      rg.appendChild(
        svgEl('line', {
          x1: rx - 2.8,
          y1: ry - 2.8,
          x2: rx + 2.8,
          y2: ry + 2.8,
          class: 'svg-remove-x'
        })
      );
      rg.appendChild(
        svgEl('line', {
          x1: rx + 2.8,
          y1: ry - 2.8,
          x2: rx - 2.8,
          y2: ry + 2.8,
          class: 'svg-remove-x'
        })
      );

      rg.addEventListener('pointerdown', (e) => {
        e.stopPropagation();
        if (e.button === 0) {
          removeActiveCell();
        }
      });

      g.appendChild(rg);
    }

    layer.appendChild(g);
  }

  // Handle Drag Interaction (Click to extend 1 cell OR drag to extend/retract along axis)
  function startHandleDrag(downEvent, el, dir) {
    if (downEvent.button !== 0) return;
    downEvent.preventDefault();

    const snapshotBefore = captureSnapshot();
    const baseCells = cloneCells(el.cells);
    const anchor = { x: state.activeCell.x, y: state.activeCell.y };
    const startClientX = downEvent.clientX;
    const startClientY = downEvent.clientY;
    const startSvg = clientToSvgCoords(startClientX, startClientY);
    const scale = startSvg.scale || state.zoom || 1;

    let moved = false;
    let lastSteps = 0;

    function onMove(moveEvent) {
      const dxSvg = (moveEvent.clientX - startClientX) / scale;
      const dySvg = (moveEvent.clientY - startClientY) / scale;
      const projCells = (dxSvg * dir.dx + dySvg * dir.dy) / CELL_SIZE;

      if (Math.abs(projCells) >= 0.35) {
        moved = true;
      }

      if (!moved) return;

      let steps = 0;
      if (projCells >= 0.35) {
        steps = Math.floor(projCells + 0.65);
      } else if (projCells <= -0.35) {
        steps = Math.ceil(projCells - 0.65);
      }

      if (steps === lastSteps) return;
      lastSteps = steps;

      let nextCells = cloneCells(baseCells);
      let nextActive = { x: anchor.x, y: anchor.y };

      if (steps > 0) {
        for (let i = 1; i <= steps; i++) {
          const cx = anchor.x + dir.dx * i;
          const cy = anchor.y + dir.dy * i;
          if (!isCellActive(cx, cy)) break;
          if (!hasCell(nextCells, cx, cy)) {
            nextCells.push({ x: cx, y: cy });
          }
          nextActive = { x: cx, y: cy };
        }
      } else if (steps < 0) {
        const removeCount = Math.abs(steps);
        for (let i = 0; i < removeCount; i++) {
          if (nextCells.length <= 1) break;
          const rx = anchor.x - dir.dx * i;
          const ry = anchor.y - dir.dy * i;
          const idx = nextCells.findIndex((c) => c.x === rx && c.y === ry);
          if (idx !== -1) {
            nextCells.splice(idx, 1);
          }
        }
        const candidateX = anchor.x - dir.dx * removeCount;
        const candidateY = anchor.y - dir.dy * removeCount;
        if (hasCell(nextCells, candidateX, candidateY)) {
          nextActive = { x: candidateX, y: candidateY };
        } else {
          const fallback = nextCells[nextCells.length - 1];
          nextActive = { x: fallback.x, y: fallback.y };
        }
      }

      el.cells = nextCells;
      state.activeCell = nextActive;
      render();
    }

    function cleanup() {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onCancel);
    }

    function onUp() {
      cleanup();
      if (!moved) {
        // Simple click: extend 1 cell in dir and advance activeCell onto it
        const nx = anchor.x + dir.dx;
        const ny = anchor.y + dir.dy;
        if (isCellActive(nx, ny) && !hasCell(el.cells, nx, ny)) {
          pushUndo(snapshotBefore);
          el.cells.push({ x: nx, y: ny });
          state.activeCell = { x: nx, y: ny };
          persistState();
          render();
        }
      } else {
        const afterSnapshot = captureSnapshot();
        if (afterSnapshot !== snapshotBefore) {
          pushUndo(snapshotBefore);
          persistState();
        }
        render();
      }
    }

    function onCancel() {
      cleanup();
      applySnapshot(snapshotBefore);
    }

    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onCancel);
  }

  // Element Body Drag (Move whole element rigidly + select clicked cell as active)
  function startElementPointerDown(downEvent, el, cellX, cellY) {
    if (downEvent.button !== 0) return;
    downEvent.preventDefault();

    const snapshotBefore = captureSnapshot();
    const baseCells = cloneCells(el.cells);

    // Immediately select element & clicked cell
    state.selectedElementId = el.id;
    state.activeCell = { x: cellX, y: cellY };
    render();

    const startClientX = downEvent.clientX;
    const startClientY = downEvent.clientY;
    const startSvg = clientToSvgCoords(startClientX, startClientY);
    const scale = startSvg.scale || state.zoom || 1;

    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;
    for (const c of baseCells) {
      if (c.x < minX) minX = c.x;
      if (c.x > maxX) maxX = c.x;
      if (c.y < minY) minY = c.y;
      if (c.y > maxY) maxY = c.y;
    }

    let dragging = false;
    let lastDx = 0;
    let lastDy = 0;

    function onMove(moveEvent) {
      const distPx = Math.hypot(moveEvent.clientX - startClientX, moveEvent.clientY - startClientY);
      if (distPx > 6) dragging = true;
      if (!dragging) return;

      const rawDx = Math.round(((moveEvent.clientX - startClientX) / scale) / CELL_SIZE);
      const rawDy = Math.round(((moveEvent.clientY - startClientY) / scale) / CELL_SIZE);

      const candDx = clamp(rawDx, -minX, state.cols - 1 - maxX);
      const candDy = clamp(rawDy, -minY, state.rows - 1 - maxY);

      let dx = lastDx;
      let dy = lastDy;
      if (baseCells.every((c) => isCellActive(c.x + candDx, c.y + candDy))) {
        dx = candDx;
        dy = candDy;
      } else if (baseCells.every((c) => isCellActive(c.x + candDx, c.y + lastDy))) {
        dx = candDx;
      } else if (baseCells.every((c) => isCellActive(c.x + lastDx, c.y + candDy))) {
        dy = candDy;
      }

      if (dx === lastDx && dy === lastDy) return;
      lastDx = dx;
      lastDy = dy;

      el.cells = baseCells.map((c) => ({ x: c.x + dx, y: c.y + dy }));
      state.activeCell = { x: cellX + dx, y: cellY + dy };
      render();
    }

    function cleanup() {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onCancel);
    }

    function onUp() {
      cleanup();
      if (lastDx !== 0 || lastDy !== 0) {
        pushUndo(snapshotBefore);
        persistState();
      }
      render();
    }

    function onCancel() {
      cleanup();
      applySnapshot(snapshotBefore);
    }

    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onCancel);
  }

  // Map Cell Delete / Restore Painting
  function startCellMaskAction(downEvent, startCell) {
    if (downEvent.button !== 0 && downEvent.button !== 2) return;
    downEvent.preventDefault();

    const snapshotBefore = captureSnapshot();
    const isRight = downEvent.button === 2;
    const action = isRight
      ? state.eraseSubTool === 'erase'
        ? 'restore'
        : 'erase'
      : state.eraseSubTool;

    let changed = false;

    function applyToCell(cell) {
      if (!cell || !inBounds(cell.x, cell.y)) return;
      const cur = state.heights[cell.y][cell.x];
      if (action === 'erase' && cur !== null) {
        state.heights[cell.y][cell.x] = null;
        state.elements = pruneElementsToActiveCells(state.elements, state.heights);
        ensureValidSelection();
        changed = true;
        render();
        updateHoverStatus(cell);
      } else if (action === 'restore' && cur === null) {
        state.heights[cell.y][cell.x] = 0;
        changed = true;
        render();
        updateHoverStatus(cell);
      }
    }

    applyToCell(startCell);

    function onMove(moveEvent) {
      const cell = clientToCell(moveEvent.clientX, moveEvent.clientY);
      if (cell) {
        applyToCell(cell);
      }
    }

    function cleanup() {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onCancel);
    }

    function onUp() {
      cleanup();
      if (changed) {
        pushUndo(snapshotBefore);
        persistState();
      }
    }

    function onCancel() {
      cleanup();
      applySnapshot(snapshotBefore);
    }

    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onCancel);
  }

  // Floor Height Painting / Stepping
  function startFloorHeightAction(downEvent, startCell) {
    if (!isCellActive(startCell.x, startCell.y)) return;
    downEvent.preventDefault();
    const snapshotBefore = captureSnapshot();
    const isRight = downEvent.button === 2;

    if (state.heightSubTool === 'step') {
      const delta = isRight ? -HEIGHT_STEP : HEIGHT_STEP;
      const cur = state.heights[startCell.y][startCell.x];
      const next = clamp(snapHalf(cur + delta), MIN_FLOOR_HEIGHT, MAX_FLOOR_HEIGHT);
      if (next !== cur) {
        state.heights[startCell.y][startCell.x] = next;
        pushUndo(snapshotBefore);
        persistState();
        render();
        updateHoverStatus(startCell);
      }
      return;
    }

    if (downEvent.button !== 0) return;
    let changed = false;

    function paintCell(cell) {
      if (!cell || !isCellActive(cell.x, cell.y)) return;
      if (state.heights[cell.y][cell.x] !== state.targetHeight) {
        state.heights[cell.y][cell.x] = state.targetHeight;
        changed = true;
        render();
        updateHoverStatus(cell);
      }
    }

    paintCell(startCell);

    function onMove(moveEvent) {
      const cell = clientToCell(moveEvent.clientX, moveEvent.clientY);
      if (cell) {
        paintCell(cell);
      }
    }

    function cleanup() {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onCancel);
    }

    function onUp() {
      cleanup();
      if (changed) {
        pushUndo(snapshotBefore);
        persistState();
      }
    }

    function onCancel() {
      cleanup();
      applySnapshot(snapshotBefore);
    }

    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onCancel);
  }

  function updateHoverStatus(cell) {
    if (!cell) {
      dom.statusCoords.textContent = 'Case : —';
      dom.statusFloorHeight.textContent = 'Sol : —';
      return;
    }
    const h = state.heights[cell.y][cell.x];
    dom.statusCoords.textContent = `Case : (${cell.x + 1}, ${cell.y + 1})`;
    dom.statusFloorHeight.textContent = h === null ? 'Sol : Supprimée' : `Sol : ${formatHeight(h, true)}`;
  }

  // Export: JSON & Offscreen Canvas PNG / Schematic
  function saveJson() {
    const payload = {
      version: 1,
      shape: state.mapShape,
      cols: state.cols,
      rows: state.rows,
      heights: state.heights,
      elements: state.elements
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `plan-niveau-${state.cols}x${state.rows}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function exportPng(schematicMode) {
    const scale = 2;
    const S = CELL_SIZE;
    const margin = schematicMode ? 0 : AXIS_MARGIN;
    const logicalW = margin + state.cols * S + (schematicMode ? 0 : 8);
    const logicalH = margin + state.rows * S + (schematicMode ? 0 : 8);

    const canvas = document.createElement('canvas');
    canvas.width = logicalW * scale;
    canvas.height = logicalH * scale;
    const ctx = canvas.getContext('2d');
    ctx.scale(scale, scale);

    // Background
    ctx.fillStyle = schematicMode ? '#ffffff' : '#10151e';
    ctx.fillRect(0, 0, logicalW, logicalH);

    ctx.save();
    ctx.translate(margin, margin);

    // Floor cells
    for (let y = 0; y < state.rows; y++) {
      for (let x = 0; x < state.cols; x++) {
        const h = state.heights[y][x];
        if (h === null) continue;
        const rx = x * S;
        const ry = y * S;
        ctx.fillStyle = getFloorColor(h, schematicMode);
        ctx.fillRect(rx, ry, S, S);

        const bevelColor = schematicMode ? 'rgba(0,0,0,0.2)' : 'rgba(0,0,0,0.45)';
        const highlightColor = schematicMode ? 'rgba(255,255,255,0.4)' : 'rgba(255,255,255,0.14)';
        const hN = y > 0 && state.heights[y - 1][x] !== null ? state.heights[y - 1][x] : h;
        const hS = y < state.rows - 1 && state.heights[y + 1][x] !== null ? state.heights[y + 1][x] : h;
        const hW = x > 0 && state.heights[y][x - 1] !== null ? state.heights[y][x - 1] : h;
        const hE = x < state.cols - 1 && state.heights[y][x + 1] !== null ? state.heights[y][x + 1] : h;

        if (h > hN) {
          ctx.fillStyle = highlightColor;
          ctx.fillRect(rx, ry, S, 3);
        }
        if (h > hW) {
          ctx.fillStyle = highlightColor;
          ctx.fillRect(rx, ry, 3, S);
        }
        if (h > hS) {
          ctx.fillStyle = bevelColor;
          ctx.fillRect(rx, ry + S - 4, S, 4);
        }
        if (h > hE) {
          ctx.fillStyle = bevelColor;
          ctx.fillRect(rx + S - 4, ry, 4, S);
        }

        if (!schematicMode && state.options.showHeights && h !== 0) {
          ctx.fillStyle = h > 0 ? '#93c5fd' : '#60a5fa';
          ctx.font = 'bold 10px Consolas, monospace';
          ctx.textAlign = 'right';
          ctx.textBaseline = 'bottom';
          ctx.fillText(formatHeight(h, true), rx + S - 4, ry + S - 4);
        }
      }
    }

    // Grid & axis labels
    if (!schematicMode) {
      ctx.fillStyle = '#64748b';
      ctx.font = '10px Consolas, monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'alphabetic';
      for (let x = 0; x < state.cols; x++) {
        ctx.fillText(String(x + 1), x * S + S / 2, -7);
      }
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      for (let y = 0; y < state.rows; y++) {
        ctx.fillText(String(y + 1), -7, y * S + S / 2);
      }
    }

    const { gridLines, borderLines } = getActiveGridSegments(state.heights, S);

    if (state.options.showGrid && !schematicMode) {
      ctx.strokeStyle = 'rgba(148,163,184,0.18)';
      ctx.lineWidth = 1;
      for (const seg of gridLines) {
        ctx.beginPath();
        ctx.moveTo(seg.x1, seg.y1);
        ctx.lineTo(seg.x2, seg.y2);
        ctx.stroke();
      }
    }

    // Elements
    const ordered = [
      ...state.elements.filter((e) => e.type === 'zone'),
      ...state.elements.filter((e) => e.type !== 'zone')
    ];

    for (const el of ordered) {
      drawElementCanvas(ctx, el, schematicMode);
    }

    // Outer silhouette border
    ctx.strokeStyle = schematicMode ? '#000000' : '#475569';
    ctx.lineWidth = schematicMode ? 2 : 1.5;
    ctx.lineCap = 'square';
    for (const seg of borderLines) {
      ctx.beginPath();
      ctx.moveTo(seg.x1, seg.y1);
      ctx.lineTo(seg.x2, seg.y2);
      ctx.stroke();
    }

    ctx.restore();

    const suffix = schematicMode ? 'schema' : 'plan';
    const dataUrl = canvas.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = dataUrl;
    a.download = `${suffix}-${state.cols}x${state.rows}.png`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  function drawElementCanvas(ctx, el, schematic) {
    const meta = ELEMENT_TYPES[el.type] || ELEMENT_TYPES.cover;
    const S = CELL_SIZE;
    const pad = meta.pad;
    const fill = schematic ? meta.schematicFill : el.color || meta.fill;
    const stroke = schematic ? meta.schematicStroke : meta.stroke;

    // Drop shadow
    if (el.type !== 'zone' && el.height > 0 && !schematic) {
      const sh = clamp(el.height * 2.5, 2, 10);
      ctx.save();
      ctx.translate(sh, sh);
      ctx.globalAlpha = 0.42;
      ctx.fillStyle = '#000000';
      if (el.type === 'pillar') {
        for (const { x, y } of el.cells) {
          ctx.beginPath();
          ctx.arc(x * S + S / 2, y * S + S / 2, S * 0.34, 0, Math.PI * 2);
          ctx.fill();
        }
      } else {
        for (const r of getPolyominoFillRects(el.cells, pad)) {
          ctx.fillRect(r.x, r.y, r.w, r.h);
        }
      }
      ctx.restore();
    }

    if (el.type === 'pillar') {
      const set = buildCellSet(el.cells);
      const r = S * 0.34;
      const bw = r * 1.1;
      ctx.fillStyle = fill;
      ctx.strokeStyle = stroke;
      ctx.lineWidth = schematic ? 2 : 1.75;

      for (const { x, y } of el.cells) {
        const cx = x * S + S / 2;
        const cy = y * S + S / 2;
        if (set.has(cellKey(x + 1, y))) {
          ctx.fillRect(cx, cy - bw / 2, S, bw);
          ctx.strokeRect(cx, cy - bw / 2, S, bw);
        }
        if (set.has(cellKey(x, y + 1))) {
          ctx.fillRect(cx - bw / 2, cy, bw, S);
          ctx.strokeRect(cx - bw / 2, cy, bw, S);
        }
      }
      for (const { x, y } of el.cells) {
        const cx = x * S + S / 2;
        const cy = y * S + S / 2;
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }
    } else {
      ctx.save();
      ctx.globalAlpha = el.type === 'zone' ? (schematic ? 0.3 : 0.24) : el.type === 'glass' ? 0.45 : 1;
      ctx.fillStyle = fill;
      for (const r of getPolyominoFillRects(el.cells, pad)) {
        ctx.fillRect(r.x, r.y, r.w, r.h);
      }
      ctx.restore();

      // Type details
      const set = buildCellSet(el.cells);
      if (el.type === 'table') {
        ctx.fillStyle = schematic ? '#404040' : '#cbd5e1';
        ctx.strokeStyle = schematic ? '#000000' : '#475569';
        ctx.lineWidth = 0.8;
        for (const { x, y } of el.cells) {
          const cx = x * S + S / 2;
          const cy = y * S + S / 2;
          const pts = [];
          if (!set.has(cellKey(x, y - 1))) pts.push([cx, y * S + 3]);
          if (!set.has(cellKey(x, y + 1))) pts.push([cx, (y + 1) * S - 3]);
          if (!set.has(cellKey(x - 1, y))) pts.push([x * S + 3, cy]);
          if (!set.has(cellKey(x + 1, y))) pts.push([(x + 1) * S - 3, cy]);
          for (const [px, py] of pts) {
            ctx.beginPath();
            ctx.arc(px, py, 2.8, 0, Math.PI * 2);
            ctx.fill();
            ctx.stroke();
          }
        }
      } else if (el.type === 'tall') {
        ctx.strokeStyle = schematic ? 'rgba(255,255,255,0.22)' : 'rgba(148,163,184,0.35)';
        ctx.lineWidth = 1;
        for (const { x, y } of el.cells) {
          ctx.strokeRect(x * S + 8, y * S + 8, S - 16, S - 16);
        }
      } else if (el.type === 'glass') {
        ctx.strokeStyle = schematic ? '#6b7280' : '#bae6fd';
        ctx.lineWidth = 1.2;
        for (const { x, y } of el.cells) {
          ctx.beginPath();
          ctx.moveTo(x * S + 11, (y + 1) * S - 11);
          ctx.lineTo((x + 1) * S - 11, y * S + 11);
          ctx.stroke();
        }
      } else if (el.type === 'stairs') {
        const stepColor = schematic ? '#262626' : '#cbd5e1';
        for (const { x, y } of el.cells) {
          const cx = x * S + S / 2;
          const cy = y * S + S / 2;
          ctx.save();
          ctx.translate(cx, cy);
          ctx.rotate((el.rotation * Math.PI) / 180);
          ctx.strokeStyle = stepColor;
          ctx.lineWidth = 1.25;
          for (let i = -2; i <= 2; i++) {
            ctx.beginPath();
            ctx.moveTo(-S / 2 + 5, i * 7);
            ctx.lineTo(S / 2 - 5, i * 7);
            ctx.stroke();
          }
          ctx.fillStyle = stepColor;
          ctx.beginPath();
          ctx.moveTo(0, -13);
          ctx.lineTo(-5, -5);
          ctx.lineTo(5, -5);
          ctx.closePath();
          ctx.fill();
          ctx.restore();
        }
      } else if (el.type === 'door') {
        const leafColor = schematic ? '#111827' : '#fde68a';
        for (const { x, y } of el.cells) {
          const cx = x * S + S / 2;
          const cy = y * S + S / 2;
          const doorLen = (S - 16) * 0.72;
          const hingeX = -S / 2 + 8;
          ctx.save();
          ctx.translate(cx, cy);
          ctx.rotate((el.rotation * Math.PI) / 180);
          ctx.strokeStyle = leafColor;
          ctx.lineWidth = 3;
          ctx.lineCap = 'round';
          ctx.beginPath();
          ctx.moveTo(hingeX, 0);
          ctx.lineTo(hingeX, -doorLen);
          ctx.stroke();

          ctx.lineWidth = 1.2;
          ctx.setLineDash([3, 3]);
          ctx.beginPath();
          ctx.arc(hingeX, 0, doorLen, -Math.PI / 2, 0, false);
          ctx.stroke();
          ctx.restore();
        }
      }

      // Outer perimeter stroke
      ctx.save();
      ctx.strokeStyle = stroke;
      ctx.lineWidth = el.type === 'wall' ? (schematic ? 3 : 2.5) : el.type === 'glass' ? 2 : 1.75;
      ctx.lineCap = 'square';
      if (el.type === 'zone') ctx.setLineDash([5, 4]);
      for (const seg of getPolyominoOutlineSegments(el.cells, pad)) {
        ctx.beginPath();
        ctx.moveTo(seg.x1, seg.y1);
        ctx.lineTo(seg.x2, seg.y2);
        ctx.stroke();
      }
      ctx.restore();
    }

    // Labels (skip in schematic export so Draw.io / VTT prompt remains clean)
    if (!schematic && state.options.showLabels) {
      const anchor = getLabelAnchorCell(el.cells);
      if (anchor) {
        const cx = anchor.x * S + S / 2;
        const cy = anchor.y * S + S / 2;
        const hasName = Boolean(el.label && el.label.trim());
        const showH = el.height > 0 || el.type !== 'zone';

        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';

        if (hasName) {
          ctx.fillStyle = '#f8fafc';
          ctx.font = 'bold 10px Segoe UI, sans-serif';
          ctx.fillText(el.label.trim().slice(0, 10), cx, showH ? cy - 6 : cy);
        }
        if (showH) {
          ctx.fillStyle = '#e2e8f0';
          ctx.font = 'bold 10px Consolas, monospace';
          ctx.fillText(formatHeight(el.height), cx, hasName ? cy + 7 : cy);
        }
      }
    }
  }

  // Event Wiring
  function bindEvents() {
    // Grid shape & resize
    dom.gridShape.addEventListener('change', () => updateShapeInputVisibility(dom.gridShape.value));
    dom.btnApplyGrid.addEventListener('click', applyGridShape);

    // Zoom
    dom.btnZoomOut.addEventListener('click', () => setZoom(state.zoom - 0.15));
    dom.btnZoomIn.addEventListener('click', () => setZoom(state.zoom + 0.15));
    dom.btnZoomFit.addEventListener('click', fitZoom);

    // Undo / Redo
    dom.btnUndo.addEventListener('click', undo);
    dom.btnRedo.addEventListener('click', redo);

    // Clear / Save / Load / Exports
    dom.btnClear.addEventListener('click', clearMap);
    dom.btnSaveJson.addEventListener('click', saveJson);
    dom.btnLoadJson.addEventListener('click', () => dom.fileLoadJson.click());
    dom.fileLoadJson.addEventListener('change', (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const parsed = JSON.parse(String(reader.result));
          loadMapData(parsed, true);
        } catch (_) {
          alert('Fichier JSON invalide.');
        }
      };
      reader.readAsText(file);
      dom.fileLoadJson.value = '';
    });

    dom.btnExportPng.addEventListener('click', () => exportPng(false));
    dom.btnExportSchematic.addEventListener('click', () => exportPng(true));

    // Tools
    for (const btn of dom.toolButtons) {
      btn.addEventListener('click', () => setTool(btn.dataset.tool));
    }

    // Cell erase/restore mode
    for (const btn of dom.eraseSubButtons) {
      btn.addEventListener('click', () => {
        setEraseSubTool(btn.dataset.eraseSub);
        setTool('erase');
      });
    }

    // Floor height controls
    for (const btn of dom.heightSubButtons) {
      btn.addEventListener('click', () => {
        setHeightSubTool(btn.dataset.heightSub);
        setTool('height');
      });
    }

    dom.btnHeightDec.addEventListener('click', () => {
      setTargetHeight(state.targetHeight - HEIGHT_STEP);
      setTool('height');
    });
    dom.btnHeightInc.addEventListener('click', () => {
      setTargetHeight(state.targetHeight + HEIGHT_STEP);
      setTool('height');
    });

    for (const btn of dom.heightPresets) {
      btn.addEventListener('click', () => {
        setTargetHeight(parseFloat(btn.dataset.heightPreset));
        setHeightSubTool('paint');
        setTool('height');
      });
    }

    // Element palette
    for (const item of dom.paletteItems) {
      item.addEventListener('click', () => {
        setPlaceType(item.dataset.elType);
        setTool('place');
      });
    }

    // Display options
    dom.optShowGrid.addEventListener('change', () => {
      state.options.showGrid = dom.optShowGrid.checked;
      persistState();
      render();
    });
    dom.optShowHeights.addEventListener('change', () => {
      state.options.showHeights = dom.optShowHeights.checked;
      persistState();
      render();
    });
    dom.optShowLabels.addEventListener('change', () => {
      state.options.showLabels = dom.optShowLabels.checked;
      persistState();
      render();
    });
    dom.optSchematicMode.addEventListener('change', () => {
      state.options.schematicMode = dom.optSchematicMode.checked;
      persistState();
      render();
    });

    // Inspector properties
    dom.propType.addEventListener('change', () => {
      const el = getSelectedElement();
      if (!el) return;
      pushUndo(captureSnapshot());
      el.type = dom.propType.value;
      persistState();
      render();
    });

    let labelBeforeSnapshot = null;
    dom.propLabel.addEventListener('focus', () => {
      labelBeforeSnapshot = captureSnapshot();
    });
    dom.propLabel.addEventListener('input', () => {
      const el = getSelectedElement();
      if (!el) return;
      el.label = dom.propLabel.value;
      persistState();
      renderElementsLayer();
    });
    dom.propLabel.addEventListener('blur', () => {
      if (labelBeforeSnapshot && labelBeforeSnapshot !== captureSnapshot()) {
        pushUndo(labelBeforeSnapshot);
      }
      labelBeforeSnapshot = null;
    });

    dom.propHeightDec.addEventListener('click', () => {
      const el = getSelectedElement();
      if (!el) return;
      const next = clamp(snapHalf(el.height - HEIGHT_STEP), MIN_EL_HEIGHT, MAX_EL_HEIGHT);
      if (next !== el.height) {
        pushUndo(captureSnapshot());
        el.height = next;
        persistState();
        render();
      }
    });

    dom.propHeightInc.addEventListener('click', () => {
      const el = getSelectedElement();
      if (!el) return;
      const next = clamp(snapHalf(el.height + HEIGHT_STEP), MIN_EL_HEIGHT, MAX_EL_HEIGHT);
      if (next !== el.height) {
        pushUndo(captureSnapshot());
        el.height = next;
        persistState();
        render();
      }
    });

    let colorBeforeSnapshot = null;
    dom.propColor.addEventListener('pointerdown', () => {
      colorBeforeSnapshot = captureSnapshot();
    });
    dom.propColor.addEventListener('input', () => {
      const el = getSelectedElement();
      if (!el) return;
      el.color = dom.propColor.value;
      persistState();
      renderElementsLayer();
    });
    dom.propColor.addEventListener('change', () => {
      if (colorBeforeSnapshot && colorBeforeSnapshot !== captureSnapshot()) {
        pushUndo(colorBeforeSnapshot);
      }
      colorBeforeSnapshot = null;
    });

    dom.btnPropColorReset.addEventListener('click', () => {
      const el = getSelectedElement();
      if (!el || el.color === null) return;
      pushUndo(captureSnapshot());
      el.color = null;
      persistState();
      render();
    });

    dom.btnPropRotate.addEventListener('click', rotateSelectedElement);

    // Inspector D-pad extension buttons
    dom.btnExtN.addEventListener('click', () => extendActiveCell(0, -1));
    dom.btnExtS.addEventListener('click', () => extendActiveCell(0, 1));
    dom.btnExtW.addEventListener('click', () => extendActiveCell(-1, 0));
    dom.btnExtE.addEventListener('click', () => extendActiveCell(1, 0));
    dom.btnRemoveCell.addEventListener('click', removeActiveCell);

    dom.btnDuplicateEl.addEventListener('click', duplicateSelectedElement);
    dom.btnDeleteEl.addEventListener('click', deleteSelectedElement);

    // SVG Canvas Pointer Events
    dom.mapSvg.addEventListener('contextmenu', (e) => {
      if (state.tool === 'erase' || (state.tool === 'height' && state.heightSubTool === 'step')) {
        e.preventDefault();
      }
    });

    dom.mapSvg.addEventListener('pointermove', (e) => {
      updateHoverStatus(clientToCell(e.clientX, e.clientY));
    });

    dom.mapSvg.addEventListener('pointerleave', () => {
      updateHoverStatus(null);
    });

    dom.mapSvg.addEventListener('pointerdown', (e) => {
      const cell = clientToCell(e.clientX, e.clientY);
      if (!cell) {
        if (state.tool === 'select' && e.button === 0) {
          state.selectedElementId = null;
          state.activeCell = null;
          render();
        }
        return;
      }

      if (state.tool === 'erase') {
        startCellMaskAction(e, cell);
        return;
      }

      if (state.tool === 'height') {
        startFloorHeightAction(e, cell);
        return;
      }

      if (state.tool === 'place') {
        if (e.button === 0) {
          createElementAt(cell.x, cell.y, state.placeType);
        }
        return;
      }

      // Select tool
      if (e.button !== 0) return;

      const hitTarget = e.target.closest ? e.target.closest('[data-hit-el]') : null;
      if (hitTarget) {
        const elId = hitTarget.getAttribute('data-hit-el');
        const cx = parseInt(hitTarget.getAttribute('data-cell-x'), 10);
        const cy = parseInt(hitTarget.getAttribute('data-cell-y'), 10);
        const el = state.elements.find((item) => item.id === elId);
        if (el) {
          startElementPointerDown(e, el, cx, cy);
          return;
        }
      }

      const found = findTopElementAt(cell.x, cell.y);
      if (found) {
        startElementPointerDown(e, found, cell.x, cell.y);
      } else {
        state.selectedElementId = null;
        state.activeCell = null;
        render();
      }
    });

    // Keyboard shortcuts
    window.addEventListener('keydown', (e) => {
      const tag = document.activeElement ? document.activeElement.tagName : '';
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {
        return;
      }

      const key = e.key.toLowerCase();
      const ctrl = e.ctrlKey || e.metaKey;

      if (ctrl && key === 'z') {
        e.preventDefault();
        if (e.shiftKey) {
          redo();
        } else {
          undo();
        }
        return;
      }
      if (ctrl && key === 'y') {
        e.preventDefault();
        redo();
        return;
      }
      if (ctrl && key === 'd') {
        e.preventDefault();
        duplicateSelectedElement();
        return;
      }

      if (ctrl || e.altKey) return;

      if (key === 'v') {
        setTool('select');
      } else if (key === 'h') {
        setTool('height');
      } else if (key === 'e') {
        setTool('place');
      } else if (key === 'g') {
        setTool('erase');
      } else if (key === 'r') {
        rotateSelectedElement();
      } else if (e.key === 'Delete' || e.key === 'Backspace') {
        if (getSelectedElement()) {
          e.preventDefault();
          deleteSelectedElement();
        }
      } else if (e.key === '+' || e.key === '=') {
        setZoom(state.zoom + 0.15);
      } else if (e.key === '-') {
        setZoom(state.zoom - 0.15);
      }
    });
  }

  // Initialization
  function init() {
    restoreFromStorage();
    syncInputsFromState();
    bindEvents();
    updateHistoryButtons();
    render();
    requestAnimationFrame(fitZoom);
  }

  init();
})();
