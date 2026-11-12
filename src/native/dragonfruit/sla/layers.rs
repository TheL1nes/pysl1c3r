// SPDX-License-Identifier: AGPL-3.0-or-later
use dragonfruit_slicing_engine::geometry::Triangle;
use i_overlay::core::{
    fill_rule::FillRule,
    overlay::{Overlay, ShapeType},
    overlay_rule::OverlayRule,
};
use i_overlay::i_float::int::point::IntPoint;
use i_overlay::i_shape::int::shape::{IntShape, IntShapes};

use std::collections::BTreeSet;

/// Active triangle indices for increasing slice heights; each index is stored once.
pub struct TriangleSweep<'a> {
    triangles: &'a [Triangle],
    ordered: Vec<usize>,
    active: BTreeSet<usize>,
    cursor: usize,
    previous_z: f64,
}

impl<'a> TriangleSweep<'a> {
    pub fn new(triangles: &'a [Triangle]) -> Self {
        let mut ordered: Vec<_> = (0..triangles.len()).collect();
        ordered.sort_unstable_by(|&a, &b| {
            triangles[a]
                .z_min
                .total_cmp(&triangles[b].z_min)
                .then(a.cmp(&b))
        });
        Self {
            triangles,
            ordered,
            active: BTreeSet::new(),
            cursor: 0,
            previous_z: f64::NEG_INFINITY,
        }
    }

    pub fn at(&mut self, z: f64) -> Vec<&'a Triangle> {
        assert!(
            z >= self.previous_z,
            "TriangleSweep requires increasing slice heights"
        );
        self.previous_z = z;
        self.active
            .retain(|&id| self.triangles[id].z_max as f64 >= z);
        while let Some(&id) = self.ordered.get(self.cursor) {
            let triangle = &self.triangles[id];
            if triangle.z_min as f64 > z {
                break;
            }
            if triangle.z_max as f64 >= z {
                self.active.insert(id);
            }
            self.cursor += 1;
        }
        self.active.iter().map(|&id| &self.triangles[id]).collect()
    }
}

pub const COORDINATE_SCALE: f64 = 100_000.0;
pub type Shape = IntShape<i64>;

pub fn slice(triangles: &[&Triangle], z: f64, orientation: i32) -> IntShapes<i64> {
    let mut overlay = Overlay::new(3 * triangles.len());
    for triangle in triangles {
        let vertices = [&triangle.a, &triangle.b, &triangle.c];
        let mut intersections = [[0.0; 2]; 2];
        let mut count = 0;
        for (a, b) in [
            (vertices[0], vertices[1]),
            (vertices[1], vertices[2]),
            (vertices[2], vertices[0]),
        ] {
            if (a.z as f64 > z) == (b.z as f64 > z) {
                continue;
            }
            let t = (z - a.z as f64) / (b.z as f64 - a.z as f64);
            intersections[count] = [
                a.x as f64 + t * (b.x as f64 - a.x as f64),
                a.y as f64 + t * (b.y as f64 - a.y as f64),
            ];
            count += 1;
        }
        if count != 2 {
            continue;
        }
        let [mut a, mut b] = [intersections[0], intersections[1]];
        if (b[0] - a[0]) * triangle.dir_x as f64 + (b[1] - a[1]) * (triangle.dir_y as f64) < 0.0 {
            std::mem::swap(&mut a, &mut b);
        }
        let convert = |p: [f64; 2]| {
            IntPoint::new(
                (p[0] * COORDINATE_SCALE).round() as i64,
                (p[1] * COORDINATE_SCALE).round() as i64,
            )
        };
        let (a, b) = (convert(a), convert(b));
        if a != b {
            // Radial edges cancel between adjacent directed segments. Oriented
            // winding retains holes and unions intersecting shells without stitching.
            overlay.add_contour(&[IntPoint::new(0, 0), a, b], ShapeType::Subject);
        }
    }
    // Closed outer shells have one orientation. Opposite winding outside them
    // comes from folded/intersecting faces, not a separate solid island.
    let fill = if orientation > 0 {
        FillRule::Negative
    } else {
        FillRule::Positive
    };
    let mut shapes = overlay.overlay(OverlayRule::Subject, fill);
    shapes.retain(|shape| {
        let mut area = 0_i128;
        let mut uncertainty = 0_i128;
        for contour in shape {
            for (a, b) in contour
                .iter()
                .zip(contour.iter().cycle().skip(1))
                .take(contour.len())
            {
                area += a.x as i128 * b.y as i128 - a.y as i128 * b.x as i128;
                uncertainty += (b.x - a.x).abs() as i128 + (b.y - a.y).abs() as i128;
            }
        }
        // Quantization can leave slivers between coincident edges. Their area
        // is no larger than the rounding uncertainty of the contour.
        area.abs() > uncertainty
    });
    shapes
}

pub fn intersection(a: &Shape, b: &IntShapes<i64>) -> IntShapes<i64> {
    Overlay::from_subj_and_clip(a, b).overlay(OverlayRule::Intersect, FillRule::NonZero)
}

pub fn difference(a: &Shape, b: &IntShapes<i64>) -> IntShapes<i64> {
    Overlay::from_subj_and_clip(a, b).overlay(OverlayRule::Difference, FillRule::NonZero)
}

pub fn contacts(
    shape: &Shape,
    spacing: f64,
    minimum_samples: usize,
) -> impl Iterator<Item = [f64; 2]> + '_ {
    let (lower, upper) = shape
        .iter()
        .flatten()
        .fold((i64::MAX, i64::MIN), |(lo, hi), point| {
            (lo.min(point.y), hi.max(point.y))
        });
    let step = (spacing * COORDINATE_SCALE).max(1.0);
    let rows = if lower < upper {
        (((upper as f64 - lower as f64) / step).ceil() as usize).max(minimum_samples)
    } else {
        0
    };
    (0..rows).flat_map(move |row| {
        let y = lower as f64 + (row as f64 + 0.5) * (upper as f64 - lower as f64) / rows as f64;
        let mut xs = Vec::new();
        for contour in shape {
            for (a, b) in contour
                .iter()
                .zip(contour.iter().cycle().skip(1))
                .take(contour.len())
            {
                if (a.y as f64 > y) != (b.y as f64 > y) {
                    xs.push(
                        a.x as f64 + (y - a.y as f64) * (b.x - a.x) as f64 / (b.y - a.y) as f64,
                    );
                }
            }
        }
        xs.sort_by(f64::total_cmp);
        (0..xs.len() / 2).flat_map(move |pair| {
            let (left, right) = (xs[2 * pair], xs[2 * pair + 1]);
            let count = (((right - left) / step).ceil() as usize).max(minimum_samples);
            (0..count).map(move |col| {
                let x = left + (col as f64 + 0.5) * (right - left) / count as f64;
                [x / COORDINATE_SCALE, y / COORDINATE_SCALE]
            })
        })
    })
}

pub fn intersects_support(shape: &Shape, x: f64, y: f64, radius: f64) -> bool {
    let convert = |v: f64| (v * COORDINATE_SCALE).round() as i64;
    if shape[0].iter().all(|p| p.x < convert(x - radius))
        || shape[0].iter().all(|p| p.x > convert(x + radius))
        || shape[0].iter().all(|p| p.y < convert(y - radius))
        || shape[0].iter().all(|p| p.y > convert(y + radius))
    {
        return false;
    }
    let ring: Vec<_> = (0..32)
        .map(|side| {
            let angle = side as f64 * std::f64::consts::TAU / 32.0;
            IntPoint::new(
                convert(x + radius * angle.cos()),
                convert(y + radius * angle.sin()),
            )
        })
        .collect();
    !Overlay::from_subj_and_clip(shape, &vec![ring])
        .overlay(OverlayRule::Intersect, FillRule::NonZero)
        .is_empty()
}

pub fn contact_region(island: &Shape, future: &IntShapes<i64>, reach: f64) -> IntShapes<i64> {
    let min_x = island[0].iter().map(|p| p.x).min().unwrap();
    let max_x = island[0].iter().map(|p| p.x).max().unwrap();
    let min_y = island[0].iter().map(|p| p.y).min().unwrap();
    let max_y = island[0].iter().map(|p| p.y).max().unwrap();
    let r = (reach * COORDINATE_SCALE).ceil() as i64;
    let window = vec![
        IntPoint::new(min_x - r, min_y - r),
        IntPoint::new(max_x + r, min_y - r),
        IntPoint::new(max_x + r, max_y + r),
        IntPoint::new(min_x - r, max_y + r),
    ];
    Overlay::from_subj_and_clip(future, &vec![window])
        .overlay(OverlayRule::Intersect, FillRule::NonZero)
}
