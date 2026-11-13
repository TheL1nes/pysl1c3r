// Extracted from DragonFruit dragonfruit-cli/src/io.rs; see SOURCES.json.
use std::path::Path;
use serde::Serialize;
use dragonfruit_slicing_engine::geometry::Triangle;
#[derive(Debug, Clone, Serialize, serde::Deserialize)]
pub struct BBox {
    pub min_x: f32,
    pub max_x: f32,
    pub min_y: f32,
    pub max_y: f32,
    pub min_z: f32,
    pub max_z: f32,
}

pub fn load_binary_stl(path: &Path) -> Result<Vec<f32>, String> {
    let data = std::fs::read(path).map_err(|e| format!("Failed to read STL: {e}"))?;
    if data.len() < 84 {
        return Err("STL file too small (< 84 bytes)".into());
    }

    let num_triangles = u32::from_le_bytes([data[80], data[81], data[82], data[83]]) as usize;
    let expected = 84 + num_triangles * 50;
    if data.len() < expected {
        return Err(format!(
            "STL file truncated: expected {} bytes for {} triangles, got {}",
            expected, num_triangles, data.len()
        ));
    }

    let mut flat = Vec::with_capacity(num_triangles * 9);
    let mut offset = 84;
    for _ in 0..num_triangles {
        offset += 12; // skip normal
        for _ in 0..3 {
            flat.push(f32::from_le_bytes([
                data[offset],
                data[offset + 1],
                data[offset + 2],
                data[offset + 3],
            ]));
            flat.push(f32::from_le_bytes([
                data[offset + 4],
                data[offset + 5],
                data[offset + 6],
                data[offset + 7],
            ]));
            flat.push(f32::from_le_bytes([
                data[offset + 8],
                data[offset + 9],
                data[offset + 10],
                data[offset + 11],
            ]));
            offset += 12;
        }
        offset += 2; // attribute byte count
    }
    Ok(flat)
}

pub fn read_positions_bin(path: &Path) -> Result<Vec<f32>, String> {
    let bytes = std::fs::read(path).map_err(|e| format!("Failed to read positions.bin: {e}"))?;
    if bytes.len() % 4 != 0 {
        return Err(format!("positions.bin size {} not multiple of 4", bytes.len()));
    }
    let count = bytes.len() / 4;
    let mut floats = vec![0.0f32; count];
    #[cfg(target_endian = "little")]
    {
        unsafe {
            std::ptr::copy_nonoverlapping(bytes.as_ptr(), floats.as_mut_ptr() as *mut u8, bytes.len());
        }
    }
    #[cfg(not(target_endian = "little"))]
    {
        for (i, chunk) in bytes.chunks_exact(4).enumerate() {
            floats[i] = f32::from_le_bytes([chunk[0], chunk[1], chunk[2], chunk[3]]);
        }
    }
    Ok(floats)
}

pub fn compute_bbox(triangles: &[Triangle]) -> BBox {
    let mut bb = BBox {
        min_x: f32::MAX,
        max_x: f32::MIN,
        min_y: f32::MAX,
        max_y: f32::MIN,
        min_z: f32::MAX,
        max_z: f32::MIN,
    };
    for tri in triangles {
        for v in &[tri.a, tri.b, tri.c] {
            bb.min_x = bb.min_x.min(v.x);
            bb.max_x = bb.max_x.max(v.x);
            bb.min_y = bb.min_y.min(v.y);
            bb.max_y = bb.max_y.max(v.y);
            bb.min_z = bb.min_z.min(v.z);
            bb.max_z = bb.max_z.max(v.z);
        }
    }
    bb
}

fn binary_stl_data(positions: &[f32]) -> Result<Vec<u8>, String> {
    if positions.len() % 9 != 0 {
        return Err(format!(
            "Position count {} is not a multiple of 9",
            positions.len()
        ));
    }

    let num_triangles = positions.len() / 9;
    let mut buf = Vec::with_capacity(84 + num_triangles * 50);

    // 80-byte header
    buf.extend_from_slice(&[0u8; 80]);
    buf.extend_from_slice(&(num_triangles as u32).to_le_bytes());

    for t in 0..num_triangles {
        let base = t * 9;
        let ax = positions[base];
        let ay = positions[base + 1];
        let az = positions[base + 2];
        let bx = positions[base + 3];
        let by = positions[base + 4];
        let bz = positions[base + 5];
        let cx = positions[base + 6];
        let cy = positions[base + 7];
        let cz = positions[base + 8];

        // Face normal via cross product
        let ux = bx - ax;
        let uy = by - ay;
        let uz = bz - az;
        let vx = cx - ax;
        let vy = cy - ay;
        let vz = cz - az;
        let nx = uy * vz - uz * vy;
        let ny = uz * vx - ux * vz;
        let nz = ux * vy - uy * vx;
        let len = (nx * nx + ny * ny + nz * nz).sqrt();
        let (nx, ny, nz) = if len > 0.0 {
            (nx / len, ny / len, nz / len)
        } else {
            (0.0, 0.0, 0.0)
        };

        buf.extend_from_slice(&nx.to_le_bytes());
        buf.extend_from_slice(&ny.to_le_bytes());
        buf.extend_from_slice(&nz.to_le_bytes());
        for j in 0..9 {
            buf.extend_from_slice(&positions[base + j].to_le_bytes());
        }
        buf.extend_from_slice(&0u16.to_le_bytes());
    }

    Ok(buf)
}

pub fn write_binary_stl(path: &Path, positions: &[f32]) -> Result<(), String> {
    let data = binary_stl_data(positions)?;
    std::fs::write(path, data).map_err(|e| format!("Failed to write STL: {e}"))
}

pub fn write_new_binary_stl(path: &Path, positions: &[f32]) -> Result<(), String> {
    use std::io::Write;
    let data = binary_stl_data(positions)?;
    let mut file = std::fs::OpenOptions::new().write(true).create_new(true).open(path)
        .map_err(|e| format!("Failed to create STL: {e}"))?;
    file.write_all(&data).map_err(|e| format!("Failed to write STL: {e}"))
}

pub fn write_3mf(path: &Path, positions: &[f32]) -> Result<(), String> {
    use std::io::Write;

    if positions.len() % 9 != 0 {
        return Err(format!(
            "Position count {} is not a multiple of 9",
            positions.len()
        ));
    }

    let num_triangles = positions.len() / 9;

    // Deduplicate vertices for compact 3MF (hash position to index)
    let mut vertices: Vec<[f32; 3]> = Vec::new();
    let mut vertex_map: std::collections::HashMap<[u32; 3], usize> = std::collections::HashMap::new();
    let mut tri_indices: Vec<[usize; 3]> = Vec::with_capacity(num_triangles);

    for t in 0..num_triangles {
        let base = t * 9;
        let mut face = [0usize; 3];
        for v in 0..3 {
            let vb = base + v * 3;
            let key = [
                positions[vb].to_bits(),
                positions[vb + 1].to_bits(),
                positions[vb + 2].to_bits(),
            ];
            let idx = vertex_map.entry(key).or_insert_with(|| {
                let i = vertices.len();
                vertices.push([positions[vb], positions[vb + 1], positions[vb + 2]]);
                i
            });
            face[v] = *idx;
        }
        tri_indices.push(face);
    }

    // Build XML model
    let mut model_xml = String::new();
    model_xml.push_str(r#"<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
  <resources>
    <object id="1" type="model">
      <mesh>
        <vertices>
"#);
    for v in &vertices {
        model_xml.push_str(&format!(
            "          <vertex x=\"{}\" y=\"{}\" z=\"{}\" />\n",
            v[0], v[1], v[2]
        ));
    }
    model_xml.push_str("        </vertices>\n        <triangles>\n");
    for tri in &tri_indices {
        model_xml.push_str(&format!(
            "          <triangle v1=\"{}\" v2=\"{}\" v3=\"{}\" />\n",
            tri[0], tri[1], tri[2]
        ));
    }
    model_xml.push_str(
        r#"        </triangles>
      </mesh>
    </object>
  </resources>
  <build>
    <item objectid="1" />
  </build>
</model>
"#,
    );

    let content_types = r#"<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />
  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml" />
</Types>
"#;

    let rels = r#"<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" />
</Relationships>
"#;

    let file = std::fs::File::create(path)
        .map_err(|e| format!("Failed to create 3MF: {e}"))?;
    let mut zip = zip::ZipWriter::new(file);
    let options = zip::write::FileOptions::default()
        .compression_method(zip::CompressionMethod::Deflated);

    zip.start_file("[Content_Types].xml", options)
        .map_err(|e| format!("3MF zip: {e}"))?;
    zip.write_all(content_types.as_bytes())
        .map_err(|e| format!("3MF write: {e}"))?;

    zip.start_file("_rels/.rels", options)
        .map_err(|e| format!("3MF zip: {e}"))?;
    zip.write_all(rels.as_bytes())
        .map_err(|e| format!("3MF write: {e}"))?;

    zip.start_file("3D/3dmodel.model", options)
        .map_err(|e| format!("3MF zip: {e}"))?;
    zip.write_all(model_xml.as_bytes())
        .map_err(|e| format!("3MF write: {e}"))?;

    zip.finish().map_err(|e| format!("3MF finalize: {e}"))?;
    Ok(())
}
