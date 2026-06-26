mod data;

use data::get_all_specs;
use serde::Serialize;

fn parse_diameter_range(range: &str) -> (f64, f64) {
    let parts: Vec<&str> = range.split('~').collect();
    if parts.len() == 2 {
        let min: f64 = parts[0].trim().parse().unwrap_or(0.0);
        let max: f64 = parts[1].trim().parse().unwrap_or(f64::MAX);
        (min, max)
    } else {
        (0.0, f64::MAX)
    }
}

#[derive(Serialize)]
struct SubStructureInfo {
    name: String,
    strand: String,
    outer_wires_total: u32,
    outer_wires_per_strand: u32,
    diameter_range: String,
    diameters: Vec<f64>,
}

#[derive(Serialize)]
struct SpecInfo {
    core_types: Vec<String>,
    grades: Vec<u32>,
    sub_structures: Vec<SubStructureInfo>,
}

#[derive(Serialize)]
struct LookupResult {
    structure: String,
    strand: String,
    diameter: f64,
    weight: f64,
    breaking_force: f64,
    wire_sum: f64,
    grade: u32,
    core_type: String,
    conversion: f64,
}

#[derive(Serialize)]
struct TableRow {
    diameter: f64,
    weight_fc: f64,
    weight_ws: Option<f64>,
    force_fc: Vec<f64>,
    force_ws: Option<Vec<f64>>,
}

#[derive(Serialize)]
struct TableData {
    core_types: Vec<String>,
    grades: Vec<u32>,
    rows: Vec<TableRow>,
}

#[tauri::command]
fn get_table(structure: &str) -> Result<TableData, String> {
    let specs = get_all_specs();
    let spec = find_spec(&specs, structure).ok_or_else(|| format!("未知结构: {}", structure))?;
    Ok(TableData {
        core_types: spec.core_types.iter().map(|c| c.to_string()).collect(),
        grades: spec.grades.to_vec(),
        rows: spec
            .rows
            .iter()
            .map(|r| TableRow {
                diameter: r.diameter,
                weight_fc: r.weight_fc,
                weight_ws: r.weight_ws,
                force_fc: r.force_fc.to_vec(),
                force_ws: r.force_ws.map(|f| f.to_vec()),
            })
            .collect(),
    })
}

#[derive(Serialize)]
struct ReverseResult {
    structure: String,
    strand: String,
    diameter: f64,
    weight: f64,
    breaking_force: f64,
    wire_sum: f64,
    grade: u32,
    core_type: String,
}

fn find_spec<'a>(specs: &'a [data::RopeSpec], name: &str) -> Option<&'a data::RopeSpec> {
    specs
        .iter()
        .find(|s| s.sub_structures.iter().any(|sub| sub.name == name))
}

fn find_sub<'a>(spec: &'a data::RopeSpec, name: &str) -> Option<&'a data::SubStructure> {
    spec.sub_structures.iter().find(|sub| sub.name == name)
}

#[tauri::command]
fn list_specs() -> Vec<SpecInfo> {
    get_all_specs()
        .into_iter()
        .map(|s| {
            let all_diameters: Vec<f64> = s.rows.iter().map(|r| r.diameter).collect();
            SpecInfo {
                core_types: s.core_types.iter().map(|c| c.to_string()).collect(),
                grades: s.grades.to_vec(),
                sub_structures: s
                    .sub_structures
                    .iter()
                    .map(|sub| {
                        let (min_d, max_d) = parse_diameter_range(sub.diameter_range);
                        let diameters: Vec<f64> = all_diameters
                            .iter()
                            .filter(|&&d| d >= min_d && d <= max_d)
                            .copied()
                            .collect();
                        SubStructureInfo {
                            name: sub.name.to_string(),
                            strand: sub.strand.to_string(),
                            outer_wires_total: sub.outer_wires_total,
                            outer_wires_per_strand: sub.outer_wires_per_strand,
                            diameter_range: sub.diameter_range.to_string(),
                            diameters,
                        }
                    })
                    .collect(),
            }
        })
        .collect()
}

#[tauri::command]
fn lookup(
    structure: &str,
    diameter: f64,
    grade: u32,
    core_type: &str,
) -> Result<LookupResult, String> {
    let specs = get_all_specs();
    let spec = find_spec(&specs, structure).ok_or_else(|| format!("未知结构: {}", structure))?;
    let sub = find_sub(spec, structure).ok_or_else(|| format!("未知子结构: {}", structure))?;

    let (min_d, max_d) = parse_diameter_range(sub.diameter_range);
    let df = diameter;
    if df < min_d || df > max_d {
        return Err(format!(
            "直径 {} mm 不在 {} 范围内",
            diameter, sub.diameter_range
        ));
    }

    let row = spec
        .rows
        .iter()
        .find(|r| r.diameter == diameter)
        .ok_or_else(|| format!("直径 {} mm 不在 {} 范围内", diameter, sub.diameter_range))?;

    if !spec.grades.contains(&grade) {
        return Err(format!("级别 {} 不适用于 {} 钢丝绳", grade, structure));
    }

    let is_ws =
        core_type.contains("钢芯") || core_type.contains("WSC") || core_type.contains("IWR");
    if is_ws && row.force_ws.is_none() && !spec.core_types.contains(&"纤维芯(FC)") {
        // Spec only has WS core type, force_fc contains WS data
    } else if is_ws && row.force_ws.is_none() {
        return Err(format!("{} 钢丝绳无钢芯规格", structure));
    }

    let grade_idx = spec.grades.iter().position(|g| *g == grade).unwrap();

    let only_ws = is_ws && row.force_ws.is_none() && !spec.core_types.contains(&"纤维芯(FC)");
    let force = if is_ws && !only_ws {
        row.force_ws
            .as_ref()
            .and_then(|f| f.get(grade_idx))
            .ok_or_else(|| "数据索引错误".to_string())?
    } else {
        row.force_fc
            .get(grade_idx)
            .ok_or_else(|| "数据索引错误".to_string())?
    };

    if *force == 0.0 {
        return Err(format!(
            "{} {}mm {}级 {} 无数据",
            structure, diameter, grade, core_type
        ));
    }

    let weight = if is_ws {
        row.weight_ws.unwrap_or(row.weight_fc)
    } else {
        row.weight_fc
    };
    let conversion = if is_ws {
        spec.conversion_ws.unwrap_or(spec.conversion_fc)
    } else {
        spec.conversion_fc
    };

    Ok(LookupResult {
        structure: sub.name.to_string(),
        strand: sub.strand.to_string(),
        diameter,
        weight,
        breaking_force: *force,
        wire_sum: *force * conversion,
        grade,
        core_type: if is_ws {
            "钢芯(IWRC)".to_string()
        } else {
            "纤维芯(FC)".to_string()
        },
        conversion,
    })
}

#[tauri::command]
fn reverse_lookup(
    min_force: f64,
    structure: Option<&str>,
    grade: Option<u32>,
    _core_type: Option<&str>,
) -> Vec<ReverseResult> {
    let specs = get_all_specs();
    let mut results = Vec::new();

    for spec in &specs {
        for sub in spec.sub_structures {
            if let Some(s) = structure {
                if sub.name != s {
                    continue;
                }
            }

            let (min_d, max_d) = parse_diameter_range(sub.diameter_range);

            for row in spec.rows {
                let df = row.diameter;
                if df < min_d || df > max_d {
                    continue;
                }

                for (gi, &grade_val) in spec.grades.iter().enumerate() {
                    if let Some(g) = grade {
                        if grade_val != g {
                            continue;
                        }
                    }

                    if let Some(&force) = row.force_fc.get(gi) {
                        if force >= min_force && force > 0.0 {
                            let weight = row.weight_fc;
                            if weight > 0.0 {
                                let conversion = spec.conversion_fc;
                                let ct = if spec.core_types.contains(&"纤维芯(FC)") {
                                    "纤维芯(FC)"
                                } else {
                                    spec.core_types.first().unwrap_or(&"")
                                };
                                results.push(ReverseResult {
                                    structure: sub.name.to_string(),
                                    strand: sub.strand.to_string(),
                                    diameter: row.diameter,
                                    weight,
                                    breaking_force: force,
                                    wire_sum: force * conversion,
                                    grade: grade_val,
                                    core_type: ct.to_string(),
                                });
                            }
                        }
                    }

                    if let Some(ws_forces) = &row.force_ws {
                        if let Some(&force) = ws_forces.get(gi) {
                            if force >= min_force && force > 0.0 {
                                let weight = row.weight_ws.unwrap_or(row.weight_fc);
                                if weight > 0.0 {
                                    let conversion =
                                        spec.conversion_ws.unwrap_or(spec.conversion_fc);
                                    results.push(ReverseResult {
                                        structure: sub.name.to_string(),
                                        strand: sub.strand.to_string(),
                                        diameter: row.diameter,
                                        weight,
                                        breaking_force: force,
                                        wire_sum: force * conversion,
                                        grade: grade_val,
                                        core_type: "钢芯(IWRC)".to_string(),
                                    });
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    results.sort_by(|a, b| a.breaking_force.partial_cmp(&b.breaking_force).unwrap());
    results
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .invoke_handler(tauri::generate_handler![
            list_specs,
            lookup,
            reverse_lookup,
            get_table
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
