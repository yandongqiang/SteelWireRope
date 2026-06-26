const { invoke } = window.__TAURI__.core;

let specs = [];
let currentTable = null;

const elStructure = document.getElementById("structure");
const elDiameter = document.getElementById("diameter");
const elGrade = document.getElementById("grade");
const elCore = document.getElementById("core");
const elTableWrap = document.getElementById("table-wrap");

const elMinForce = document.getElementById("min-force");
const elRvStructure = document.getElementById("rv-structure");
const elRvGrade = document.getElementById("rv-grade");
const elRvCore = document.getElementById("rv-core");
const elRvSearch = document.getElementById("rv-search");
const elRvCount = document.getElementById("rv-count");
const elRvResults = document.getElementById("rv-results");

function isMobile() {
  return window.innerWidth <= 768;
}

function curSub() {
  const val = elStructure.value;
  for (const s of specs) {
    const sub = s.sub_structures.find(sub => sub.name === val);
    if (sub) return { spec: s, sub };
  }
  return null;
}

function populateDiameters() {
  const cur = curSub();
  if (!cur) return;
  elDiameter.innerHTML = "";
  cur.sub.diameters.forEach(d => {
    const opt = document.createElement("option");
    opt.value = d;
    opt.textContent = d;
    elDiameter.appendChild(opt);
  });
}

function populateGrades() {
  const cur = curSub();
  if (!cur) return;
  elGrade.innerHTML = "";
  cur.spec.grades.forEach(g => {
    const opt = document.createElement("option");
    opt.value = g;
    opt.textContent = g;
    elGrade.appendChild(opt);
  });
}

function populateCores() {
  const cur = curSub();
  if (!cur) return;
  elCore.innerHTML = "";
  cur.spec.core_types.forEach(c => {
    const opt = document.createElement("option");
    opt.value = c;
    opt.textContent = c;
    elCore.appendChild(opt);
  });
}

function fmtForce(v) {
  if (v === 0 || v === null || v === undefined) return "—";
  if (v >= 10000) return v.toLocaleString("zh-CN", { maximumFractionDigits: 0 });
  if (v >= 100) return v % 1 === 0 ? v.toFixed(0) : v.toFixed(1);
  if (v >= 10) return v % 1 === 0 ? v.toFixed(0) : v.toFixed(1);
  return v % 1 === 0 ? v.toFixed(0) : v.toFixed(2);
}

function fmtWeight(v) {
  if (v === 0 || v === null || v === undefined) return "—";
  if (v >= 100) return v % 1 === 0 ? v.toFixed(0) : v.toFixed(1);
  return v % 1 === 0 ? v.toFixed(0) : v.toFixed(2);
}

function buildForceColumns(table) {
  const hasFc = table.core_types.some(c => c.includes("纤维芯"));
  const hasSingle = table.core_types.some(c => c.includes("单股"));
  const hasWs = table.core_types.some(c => c.includes("钢芯") || c.includes("IWRC"));
  const onlyWs = hasWs && !hasFc && !hasSingle;
  const fcLabel = hasSingle ? "单股" : "纤维芯";
  const cols = [];
  for (const g of table.grades) {
    if (hasFc || hasSingle) cols.push({ grade: g, core: "fc", label: fcLabel });
    if (hasWs) cols.push({ grade: g, core: onlyWs ? "fc" : "ws", label: "钢芯" });
  }
  return cols;
}

function renderMobileResult() {
  if (!currentTable) { elTableWrap.innerHTML = ""; return; }

  const table = currentTable;
  const selDia = parseFloat(elDiameter.value);
  const selGrade = parseInt(elGrade.value);
  const selCore = elCore.value;
  const isWs = selCore.includes("钢芯") || selCore.includes("IWRC") || selCore.includes("WSC");

  const row = table.rows.find(r => r.diameter === selDia);
  const gi = table.grades.indexOf(selGrade);

  if (!row || gi < 0) {
    elTableWrap.innerHTML = '<div class="mobile-no-data">无数据</div>';
    return;
  }

  let weight, force;
  if (isWs) {
    weight = row.weight_ws != null && row.weight_ws > 0 ? row.weight_ws : row.weight_fc;
    force = row.force_ws ? row.force_ws[gi] : row.force_fc[gi];
  } else {
    weight = row.weight_fc;
    force = row.force_fc[gi];
  }

  if (!force || force === 0) {
    elTableWrap.innerHTML = '<div class="mobile-no-data">该规格无数据</div>';
    return;
  }

  const cur = curSub();
  const strand = cur ? cur.sub.strand : "";

  elTableWrap.innerHTML = `
    <div class="mobile-result">
      <div class="mr-row"><span class="mr-lbl">结构型式</span><span class="mr-val">${elStructure.value}</span></div>
      <div class="mr-row"><span class="mr-lbl">股结构</span><span class="mr-val">${strand}</span></div>
      <div class="mr-row"><span class="mr-lbl">公称直径</span><span class="mr-val">${selDia} mm</span></div>
      <div class="mr-row"><span class="mr-lbl">芯类型</span><span class="mr-val">${selCore}</span></div>
      <div class="mr-row"><span class="mr-lbl">钢丝绳级别</span><span class="mr-val">${selGrade}</span></div>
      <div class="mr-row"><span class="mr-lbl">参考重量</span><span class="mr-val">${fmtWeight(weight)} kg/100m</span></div>
      <div class="mr-row mr-highlight"><span class="mr-lbl">最小破断拉力</span><span class="mr-val">${fmtForce(force)} kN</span></div>
    </div>
  `;
}

function renderTable() {
  if (isMobile()) {
    renderMobileResult();
    return;
  }

  if (!currentTable) { elTableWrap.innerHTML = ""; return; }

  const table = currentTable;
  const forceCols = buildForceColumns(table);
  const selDia = parseFloat(elDiameter.value);
  const selGrade = parseInt(elGrade.value);
  const selCore = elCore.value;
  const isWs = selCore.includes("钢芯") || selCore.includes("IWRC") || selCore.includes("WSC");

  const hasFc = table.core_types.some(c => c.includes("纤维芯"));
  const hasSingle = table.core_types.some(c => c.includes("单股"));
  const hasWs = table.core_types.some(c => c.includes("钢芯") || c.includes("IWRC"));
  const hasWeightWs = table.rows.some(r => r.weight_ws != null && r.weight_ws > 0);

  const cur = curSub();
  const diaMin = cur ? cur.sub.diameters[0] : -Infinity;
  const diaMax = cur ? cur.sub.diameters[cur.sub.diameters.length - 1] : Infinity;

  let html = '<table class="data-table"><thead>';

  html += "<tr><th rowspan='2'>直径</th>";
  if (hasWeightWs) {
    html += "<th rowspan='2'>重量(FC)</th><th rowspan='2'>重量(WS)</th>";
  } else {
    html += "<th rowspan='2'>参考重量</th>";
  }
  html += `<th colspan='${forceCols.length}'>钢丝绳最小破断拉力 kN</th></tr>`;

  html += "<tr>";
  for (const col of forceCols) {
    html += `<th>${col.grade}<br/>${col.label}</th>`;
  }
  html += "</tr></thead><tbody>";

  for (const row of table.rows) {
    const inRange = row.diameter >= diaMin && row.diameter <= diaMax;
    const isMatchedRow = row.diameter === selDia;
    const rowCls = !inRange ? "row-dim" : "";
    html += `<tr class='${rowCls}'>`;
    html += `<td class='dia-cell${isMatchedRow ? " dia-hl" : ""}'>${fmtForce(row.diameter)}</td>`;

    if (hasWeightWs) {
      html += `<td>${fmtWeight(row.weight_fc)}</td>`;
      html += `<td>${row.weight_ws ? fmtWeight(row.weight_ws) : "—"}</td>`;
    } else {
      html += `<td>${fmtWeight(row.weight_fc)}</td>`;
    }

    for (const col of forceCols) {
      const gi = table.grades.indexOf(col.grade);
      let val;
      if (col.core === "ws") {
        val = row.force_ws ? row.force_ws[gi] : undefined;
      } else {
        val = row.force_fc[gi];
      }
      const isColWs = col.label === "钢芯";
      const isCellHl = isMatchedRow && col.grade === selGrade && (isColWs === isWs);
      const display = (val === 0 || val === null || val === undefined) ? "—" : fmtForce(val);
      html += `<td class='${isCellHl ? "cell-hl" : ""}'>${display}</td>`;
    }
    html += "</tr>";
  }

  html += "</tbody></table>";
  elTableWrap.innerHTML = html;
}

async function loadTable() {
  const name = elStructure.value;
  if (!name) { currentTable = null; renderTable(); return; }
  try {
    currentTable = await invoke("get_table", { structure: name });
  } catch {
    currentTable = null;
  }
  renderTable();
}

function populateReverseFilters() {
  elRvStructure.innerHTML = '<option value="">全部</option>';
  const subStructures = [];
  specs.forEach(s => {
    s.sub_structures.forEach(sub => subStructures.push(sub.name));
  });
  subStructures.forEach(s => {
    const opt = document.createElement("option");
    opt.value = s;
    opt.textContent = s;
    elRvStructure.appendChild(opt);
  });

  elRvGrade.innerHTML = '<option value="">全部</option>';
  const grades = [...new Set(specs.flatMap(s => s.grades))].sort();
  grades.forEach(g => {
    const opt = document.createElement("option");
    opt.value = g;
    opt.textContent = g;
    elRvGrade.appendChild(opt);
  });

  elRvCore.innerHTML = '<option value="">全部</option>';
  const cores = [...new Set(specs.flatMap(s => s.core_types))];
  cores.forEach(c => {
    const opt = document.createElement("option");
    opt.value = c;
    opt.textContent = c;
    elRvCore.appendChild(opt);
  });
}

async function doReverseLookup() {
  const minForce = parseFloat(elMinForce.value);
  if (isNaN(minForce) || minForce <= 0) {
    elRvCount.textContent = "请输入有效的破断拉力";
    elRvCount.classList.remove("hidden");
    elRvResults.innerHTML = "";
    return;
  }

  const structure = elRvStructure.value || null;
  const grade = elRvGrade.value ? parseInt(elRvGrade.value) : null;
  const coreType = elRvCore.value || null;

  try {
    const results = await invoke("reverse_lookup", {
      minForce,
      structure,
      grade,
      coreType,
    });

    elRvCount.textContent = `共 ${results.length} 条结果`;
    elRvCount.classList.remove("hidden");

    elRvResults.innerHTML = "";
    results.forEach(r => {
      const card = document.createElement("div");
      card.className = "rv-card";
      card.innerHTML = `
        <div class="rv-head">${r.structure} (${r.strand}) - ${r.diameter}mm - ${r.core_type} - ${r.grade}</div>
        <div class="rv-row"><span>参考重量</span><span>${r.weight} kg/100m</span></div>
        <div class="rv-row"><span>最小破断拉力</span><span>${r.breaking_force} kN</span></div>
      `;
      elRvResults.appendChild(card);
    });
  } catch (e) {
    elRvCount.textContent = "查询失败: " + e;
    elRvCount.classList.remove("hidden");
    elRvResults.innerHTML = "";
  }
}

function switchTab(tabName) {
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".tab-content").forEach(c => c.classList.add("hidden"));
  document.querySelector(`[data-tab="${tabName}"]`).classList.add("active");
  document.getElementById(`tab-${tabName}`).classList.remove("hidden");
}

async function init() {
  specs = await invoke("list_specs");

  elStructure.innerHTML = "";
  specs.forEach(s => {
    s.sub_structures.forEach(sub => {
      const opt = document.createElement("option");
      opt.value = sub.name;
      opt.textContent = sub.name + " (" + sub.strand + ")";
      elStructure.appendChild(opt);
    });
  });

  populateDiameters();
  populateGrades();
  populateCores();
  populateReverseFilters();
  await loadTable();
}

document.querySelectorAll(".tab").forEach(t => {
  t.addEventListener("click", () => switchTab(t.dataset.tab));
});

elStructure.addEventListener("change", () => {
  populateDiameters();
  populateGrades();
  populateCores();
  loadTable();
});
elDiameter.addEventListener("change", renderTable);
elGrade.addEventListener("change", renderTable);
elCore.addEventListener("change", renderTable);

elRvSearch.addEventListener("click", doReverseLookup);
elMinForce.addEventListener("keydown", e => { if (e.key === "Enter") doReverseLookup(); });

window.addEventListener("DOMContentLoaded", init);
window.addEventListener("resize", () => { if (currentTable) renderTable(); });
