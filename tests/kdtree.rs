use proximidad::{DocumentIndex, KdTree, Projection, SimilarDocuments, Vectors};
use std::num::NonZeroUsize;

fn n(value: usize) -> NonZeroUsize {
    NonZeroUsize::new(value).unwrap()
}

/// Valores en una rejilla pequeña, para que haya empates, copias y vectores nulos.
fn grid(rows: usize, dims: usize, steps: u64) -> Vec<f32> {
    let mut state = 1729u64;
    let mut next = || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state % steps) as f32 - (steps / 2) as f32
    };
    (0..rows * dims).map(|_| next()).collect()
}

#[test]
fn the_tree_matches_the_scan_and_the_scan_matches_a_full_sort() {
    for (dims, steps) in [(1, 3), (2, 3), (2, 1000), (3, 5), (8, 3), (17, 1000)] {
        let rows = grid(300, dims, steps);
        let vectors = Vectors::new(n(dims), rows.clone());
        let tree = KdTree::new(&vectors);
        for id in 1..=300 {
            let mut expected = Vec::new();
            for other in (1..=300).filter(|&other| other != id) {
                if let (Some(a), Some(b)) = (vectors.get(id), vectors.get(other)) {
                    let square = |(x, y): (&f32, &f32)| (f64::from(*x) - f64::from(*y)).powi(2);
                    expected.push(a.iter().zip(b).map(square).sum::<f64>().sqrt());
                }
            }
            expected.sort_by(f64::total_cmp);
            for k in [1, 5, 299, 400] {
                let scan = vectors.scan(id, n(k));
                let found = tree.search(id, n(k));
                assert_eq!(found.hits, scan.hits, "{dims} {steps} {id} {k}");
                assert!(found.evaluations <= scan.evaluations);
                assert_eq!(scan.hits.len(), k.min(expected.len()));
                for (hit, d) in scan.hits.iter().zip(&expected) {
                    assert!((hit.distance - d).abs() < 1e-3);
                }
            }
        }
    }
}

#[test]
fn rows_are_unit_vectors_and_null_rows_have_no_neighbors() {
    let vectors = Vectors::new(n(2), vec![3.0, 4.0, 0.0, 0.0, 0.0, -2.0]);
    assert_eq!(vectors.len(), 2);
    assert_eq!(vectors.get(1), Some(&[0.6, 0.8][..]));
    assert_eq!((vectors.get(2), vectors.get(4)), (None, None));
    let tree = KdTree::new(&vectors);
    assert!(tree.search(2, n(1)).hits.is_empty() && vectors.scan(2, n(1)).hits.is_empty());
    assert_eq!(tree.search(1, n(5)).hits[0].id, 3);
    let empty = Vectors::new(n(2), Vec::new());
    assert!(empty.is_empty() && KdTree::new(&empty).search(1, n(1)).hits.is_empty());
}

#[test]
fn few_dimensions_prune_most_points() {
    let vectors = Vectors::new(n(2), grid(5000, 2, 100_000));
    let tree = KdTree::new(&vectors);
    assert!(tree.search(1, n(1)).evaluations < 100);
}

#[test]
fn projections_keep_the_cosine_order_when_nothing_is_lost() {
    let text = "sol mar\nsol sol luna\nluna rio\n\nmar mar sol\n";
    let index = DocumentIndex::from_text(text);
    let similar = SimilarDocuments::new(&index);
    // Con tantas coordenadas como términos la proyección conserva todo el vector.
    let vectors = similar.project(Projection::Terms, n(4));
    assert_eq!(vectors.len(), 4);
    for id in [1, 2, 3, 5] {
        let found = vectors.scan(id, n(9)).hits;
        for hit in similar.search(id, n(9)).unwrap().hits {
            let other = found.iter().find(|h| h.id == hit.id).unwrap();
            // Entre vectores unitarios, d² = 2 − 2 cos.
            assert!((other.distance.powi(2) - (2.0 - 2.0 * hit.score)).abs() < 1e-5);
        }
    }
    // Con menos se quedan los de mayor peso y «rio» o «luna» pueden desaparecer.
    assert!(similar.project(Projection::Terms, n(1)).len() < 4);
    let hashed = similar.project(Projection::Hashing, n(64));
    assert_eq!(hashed, similar.project(Projection::Hashing, n(64)));
    assert!(hashed.get(4).is_none() && hashed.get(1).is_some());
}
