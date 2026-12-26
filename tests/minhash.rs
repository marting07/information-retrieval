use proximidad::{MinHashIndex, ShingleIndex};
use std::num::NonZeroUsize;

fn n(value: usize) -> NonZeroUsize {
    NonZeroUsize::new(value).unwrap()
}

/// Cien textos de 60 palabras. Cada uno copia al anterior y cambia algunas.
fn corpus() -> String {
    let mut state = 1729u64;
    let mut next = |below: u64| {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        state % below
    };
    let mut words: Vec<u64> = (0..60).map(|_| next(500)).collect();
    let mut text = String::from("\n");
    for i in 0..100 {
        for _ in 0..i % 7 {
            words[next(60) as usize] = next(500);
        }
        let line: Vec<_> = words.iter().map(|w| format!("p{w}")).collect();
        text += &(line.join(" ") + "\n");
    }
    text + "corto\ncorto\n\n"
}

#[test]
fn every_pair_is_correct_and_many_bands_recover_the_exact_answer() {
    let text = corpus();
    let exact = ShingleIndex::from_text(&text, n(3)).pairs(0.3).pairs;
    assert!(exact.len() > 100);
    // Con filas de uno y 512 bandas es casi imposible perder un Jaccard de 0,3.
    let all = MinHashIndex::from_text(&text, n(3), n(512), n(1)).pairs(0.3);
    assert_eq!(all.pairs, exact);
    let few = MinHashIndex::from_text(&text, n(3), n(4), n(8)).pairs(0.3);
    assert!(few.pairs.len() < exact.len() && few.candidates < all.candidates);
    assert!(few.pairs.iter().all(|p| exact.contains(p)));
    // Dos documentos iguales tienen la misma firma y siempre coinciden.
    let copies = exact.iter().filter(|p| p.copy);
    assert!(copies.clone().any(|p| (p.first, p.second) == (102, 103)));
    assert!(copies.clone().all(|p| few.pairs.contains(p)));
}

#[test]
fn equal_minimums_estimate_the_jaccard() {
    let text = corpus();
    let index = MinHashIndex::from_text(&text, n(3), n(1), n(1024));
    let pairs = ShingleIndex::from_text(&text, n(3)).pairs(0.1).pairs;
    let mut bias = 0.0;
    for p in &pairs {
        let (a, b) = (index.signature(p.first), index.signature(p.second));
        let equal = a.unwrap().iter().zip(b.unwrap()).filter(|(x, y)| x == y);
        let error = equal.count() as f64 / 1024.0 - p.jaccard;
        // La desviación máxima es 1 / (2 √1024) = 0,016.
        assert!(error.abs() < 0.08, "{p:?} {error}");
        bias += error / pairs.len() as f64;
    }
    assert!(bias.abs() < 0.01, "{bias}");
}

#[test]
fn empty_documents_have_no_pairs() {
    let index = MinHashIndex::from_text("\n\n...\n", n(2), n(8), n(1));
    assert_eq!(index.len(), 3);
    let found = index.pairs(0.1);
    assert!(found.pairs.is_empty() && found.candidates == 0);
    assert!(index.signature(0).is_none() && index.signature(4).is_none());
    assert!(MinHashIndex::from_text("", n(2), n(8), n(1)).is_empty());
}
