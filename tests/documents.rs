use proximidad::{DocumentIndex, Model, SimilarDocuments, tokenize};
use std::num::NonZeroUsize;

fn n(value: usize) -> NonZeroUsize {
    NonZeroUsize::new(value).unwrap()
}

const DOCS: [&str; 6] = [
    "Los espacios métricos permiten buscar por distancia.",
    "El índice invertido permite buscar por términos.",
    "",
    "Espacios, espacios y más espacios.",
    "La distancia entre espacios métricos cumple la desigualdad triangular.",
    "Los espacios métricos permiten buscar por distancia.",
];

#[test]
fn tokens_fold_accents_and_keep_the_letter_n_with_tilde() {
    assert_eq!(
        tokenize("¡NIÑO, nin\u{303}o! Pingüino e\u{301}xito-2026 co\u{303}"),
        ["niño", "niño", "pinguino", "exito", "2026", "co"]
    );
    assert!(tokenize(" .,;¿? ").is_empty());
}

// Oráculo de prueba: recorre cada documento sin índice, término por término.
fn exhaustive(query: &str, model: Model) -> Vec<(f64, usize)> {
    let docs: Vec<_> = DOCS.iter().map(|d| tokenize(d)).collect();
    let q = tokenize(query);
    let mut terms = q.clone();
    terms.sort();
    terms.dedup();
    let total = docs.len() as f64;
    let tf = |d: &[String], t: &String| d.iter().filter(|w| *w == t).count() as f64;
    let df = |t: &String| docs.iter().filter(|d| d.contains(t)).count() as f64;
    let mean = docs.iter().map(Vec::len).sum::<usize>() as f64 / total;
    let weight = |d: &[String], t: &String| match tf(d, t) {
        0.0 => 0.0,
        f => (1.0 + f.ln()) * (total / df(t)).ln(),
    };
    let norm = |d: &[String]| {
        let mut own = d.to_vec();
        own.sort();
        own.dedup();
        let squares = own.iter().filter(|t| df(t) > 0.0);
        squares.map(|t| weight(d, t).powi(2)).sum::<f64>().sqrt()
    };
    let mut found = Vec::new();
    for (i, d) in docs.iter().enumerate() {
        let shared = terms.iter().filter(|t| d.contains(t));
        let score = match model {
            Model::TfIdf => {
                let dot: f64 = shared.map(|t| weight(&q, t) * weight(d, t)).sum();
                if dot == 0.0 {
                    0.0
                } else {
                    dot / norm(&q) / norm(d)
                }
            }
            Model::Bm25 => shared
                .map(|t| {
                    let idf = (1.0 + (total - df(t) + 0.5) / (df(t) + 0.5)).ln();
                    let f = tf(d, t);
                    let length = 0.25 + 0.75 * d.len() as f64 / mean;
                    tf(&q, t) * idf * f * 2.2 / (f + 1.2 * length)
                })
                .sum(),
        };
        if score > 0.0 {
            found.push((score, i + 1));
        }
    }
    found.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
    found
}

#[test]
fn index_matches_the_exhaustive_scores_for_every_cutoff() {
    let index = DocumentIndex::from_text(&(DOCS.join("\n") + "\n"));
    assert_eq!(index.len(), 6);
    for model in [Model::TfIdf, Model::Bm25] {
        for query in [
            "espacios métricos",
            "ESPACIOS metricos espacios",
            "buscar por distancia desconocida",
            "y",
            "nada",
            "",
        ] {
            let expected = exhaustive(query, model);
            for k in 1..=7 {
                let r = index.search(query, model, n(k));
                let ids: Vec<_> = r.hits.iter().map(|h| h.id).collect();
                let wanted: Vec<_> = expected.iter().take(k).map(|(_, id)| *id).collect();
                assert_eq!(ids, wanted, "{query} {model:?} {k}");
                for (hit, (score, _)) in r.hits.iter().zip(&expected) {
                    assert!((hit.score - score).abs() < 1e-12);
                }
            }
        }
    }
    let same = index.search(DOCS[0], Model::TfIdf, n(2));
    assert!((same.hits[0].score - 1.0).abs() < 1e-12);
    assert_eq!((same.hits[0].id, same.hits[1].id), (1, 6));
}

#[test]
fn a_term_in_every_document_has_no_tfidf_weight() {
    let index = DocumentIndex::from_text("a b\na c\n");
    assert!(index.search("a", Model::TfIdf, n(5)).hits.is_empty());
    let r = index.search("a", Model::Bm25, n(5));
    assert_eq!((r.hits.len(), r.visited, r.matched), (2, 2, 2));
    let empty = DocumentIndex::from_text("");
    assert!(empty.is_empty() && empty.search("a", Model::Bm25, n(1)).hits.is_empty());
}

#[test]
fn similar_documents_match_the_comparison_with_all_others() {
    let index = DocumentIndex::from_text(&DOCS.join("\n"));
    let similar = SimilarDocuments::new(&index);
    for id in 1..=DOCS.len() {
        let mut expected = exhaustive(DOCS[id - 1], Model::TfIdf);
        expected.retain(|(_, other)| *other != id);
        for k in 1..=7 {
            let r = similar.search(id, n(k)).unwrap();
            let ids: Vec<_> = r.hits.iter().map(|h| h.id).collect();
            let wanted: Vec<_> = expected.iter().take(k).map(|(_, other)| *other).collect();
            assert_eq!(ids, wanted, "{id} {k}");
            for (hit, (score, _)) in r.hits.iter().zip(&expected) {
                assert!((hit.score - score).abs() < 1e-12);
            }
        }
    }
    // La copia aparece con coseno 1 y el documento de consulta nunca.
    let copy = similar.search(1, n(1)).unwrap().hits[0];
    assert!(copy.id == 6 && (copy.score - 1.0).abs() < 1e-12);
    assert!(similar.search(0, n(1)).is_none() && similar.search(7, n(1)).is_none());
}

#[test]
fn a_document_without_weight_resembles_nothing() {
    // El primero solo tiene el término común. Los otros no comparten nada más.
    let index = DocumentIndex::from_text("a\na b\na c\n");
    let similar = SimilarDocuments::new(&index);
    for id in 1..=3 {
        assert!(similar.search(id, n(3)).unwrap().hits.is_empty());
    }
    let index = DocumentIndex::from_text("\na b\nb c\n");
    let empty = SimilarDocuments::new(&index).search(1, n(3)).unwrap();
    assert_eq!((empty.hits.len(), empty.visited, empty.matched), (0, 0, 0));
}
