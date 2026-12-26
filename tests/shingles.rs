use proximidad::{ShingleIndex, tokenize};
use std::collections::HashSet;
use std::num::NonZeroUsize;

const DOCS: [&str; 9] = [
    "El índice invertido guarda una lista por término.",
    "el INDICE invertido, guarda una lista por termino",
    "El índice invertido conserva una lista por término.",
    "Una lista por término guarda el índice invertido.",
    "",
    "Índice invertido",
    "¡Índice invertido!",
    "a b a b a b a b",
    "a b a b",
];

// Oráculo de prueba: compara los conjuntos de todas las parejas, sin índice.
fn exhaustive(width: usize, threshold: f64) -> Vec<(usize, usize, f64, bool)> {
    let words: Vec<_> = DOCS.iter().map(|d| tokenize(d)).collect();
    let sets: Vec<HashSet<Vec<String>>> = words
        .iter()
        .map(|w| match w.len() {
            0 => HashSet::new(),
            n => w.windows(width.min(n)).map(<[_]>::to_vec).collect(),
        })
        .collect();
    let mut found = Vec::new();
    for a in 0..DOCS.len() {
        for b in a + 1..DOCS.len() {
            let common = sets[a].intersection(&sets[b]).count();
            let jaccard = common as f64 / sets[a].union(&sets[b]).count() as f64;
            if common > 0 && jaccard >= threshold {
                found.push((a + 1, b + 1, jaccard, words[a] == words[b]));
            }
        }
    }
    found
}

#[test]
fn pairs_match_the_comparison_of_every_set() {
    for width in 1..=9 {
        let index = ShingleIndex::from_text(&DOCS.join("\n"), NonZeroUsize::new(width).unwrap());
        assert_eq!(index.len(), DOCS.len());
        for threshold in [f64::MIN_POSITIVE, 0.25, 0.5, 1.0] {
            let found = index.pairs(threshold);
            let pairs: Vec<_> = found
                .pairs
                .iter()
                .map(|p| (p.first, p.second, p.jaccard, p.copy))
                .collect();
            assert_eq!(pairs, exhaustive(width, threshold), "{width} {threshold}");
            assert_eq!(found.candidates, exhaustive(width, 0.0).len());
        }
    }
}

#[test]
fn jaccard_one_is_not_always_a_copy() {
    let index = ShingleIndex::from_text(&DOCS.join("\n"), NonZeroUsize::new(2).unwrap());
    let same: Vec<_> = index
        .pairs(1.0)
        .pairs
        .iter()
        .map(|p| (p.first, p.second, p.copy))
        .collect();
    assert_eq!(same, [(1, 2, true), (6, 7, true), (8, 9, false)]);
    let empty = ShingleIndex::from_text("", NonZeroUsize::MIN);
    assert!(empty.is_empty() && empty.pairs(0.5).pairs.is_empty());
}
