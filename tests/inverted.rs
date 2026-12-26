use proximidad::{Dictionary, InvertedPermutations, Search, levenshtein};
use std::num::NonZeroUsize;

fn n(value: usize) -> NonZeroUsize {
    NonZeroUsize::new(value).unwrap()
}

// Oráculo de prueba: ordena todas las referencias sin límite ni montículo.
fn closest(word: &str, references: &[&str], k: usize) -> Vec<usize> {
    let mut order: Vec<_> = references
        .iter()
        .enumerate()
        .map(|(i, r)| (levenshtein(word, r), i))
        .collect();
    order.sort_unstable();
    order.into_iter().take(k).map(|(_, i)| i).collect()
}

#[test]
fn every_budget_against_independent_selection_and_scan() {
    let mut words = ["", "a", "b", "á", "a\u{301}", "aa", "ab", "a", "🦀", "bb"];
    for _ in 0..words.len() {
        words.rotate_left(1);
        let dict = Dictionary::from_text(&(words.join("\n") + "\n"));
        let mut references: Vec<&str> = Vec::new();
        for w in words {
            if !references.contains(&w) {
                references.push(w);
            }
        }
        for (m, k) in [(1, 1), (3, 1), (4, 2), (9, 4), (9, 9)] {
            let index = InvertedPermutations::new(&dict, n(m), n(k)).unwrap();
            assert_eq!(index.build_evaluations(), words.len() * m);
            for q in ["", "a", "á", "a🦀", "bb", "ab", "z"] {
                let target = closest(q, &references[..m], k);
                let mut order: Vec<_> = words
                    .iter()
                    .enumerate()
                    .map(|(i, w)| {
                        let own = closest(w, &references[..m], k);
                        let shared = own.iter().filter(|r| target.contains(r)).count();
                        (k - shared, i + 1)
                    })
                    .collect();
                let visited: usize = order.iter().map(|(missing, _)| k - missing).sum();
                order.sort_unstable();
                for mode in [
                    Search::Radius(0),
                    Search::Radius(1),
                    Search::Radius(usize::MAX),
                    Search::Nearest(n(1)),
                    Search::Nearest(n(3)),
                    Search::Nearest(n(12)),
                ] {
                    for budget in 1..=words.len() + 1 {
                        let r = index.search(q, mode, n(budget));
                        let mut expected: Vec<_> = order
                            .iter()
                            .take(budget)
                            .map(|&(_, id)| (levenshtein(q, words[id - 1]), id))
                            .collect();
                        expected.sort_unstable();
                        match mode {
                            Search::Radius(radius) => expected.retain(|(d, _)| *d <= radius),
                            Search::Nearest(count) => expected.truncate(count.get()),
                        }
                        let found: Vec<_> =
                            r.results.hits.iter().map(|h| (h.distance, h.id)).collect();
                        assert_eq!(found, expected);
                        assert_eq!(r.visited, visited);
                        assert_eq!(r.candidates, budget.min(words.len()));
                        assert_eq!(r.results.evaluations, m + r.candidates);
                        if budget >= words.len() {
                            assert_eq!(r.results.hits, dict.search(q, mode).hits);
                        }
                    }
                }
            }
        }
    }
}

#[test]
fn limits_and_empty_dictionary() {
    let dict = Dictionary::from_text("a\na\nb\n");
    assert!(InvertedPermutations::new(&dict, n(3), n(1)).is_err());
    assert!(InvertedPermutations::new(&dict, n(1), n(2)).is_err());
    assert!(InvertedPermutations::new(&dict, n(300), n(256)).is_err());
    let empty = Dictionary::from_text("");
    let index = InvertedPermutations::new(&empty, n(5), n(2)).unwrap();
    let r = index.search("a", Search::Nearest(n(2)), n(4));
    assert!(r.results.hits.is_empty());
    assert_eq!((r.visited, r.candidates, r.results.evaluations), (0, 0, 0));
}
