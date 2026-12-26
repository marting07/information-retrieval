use proximidad::trace::Action;
use proximidad::{Dictionary, PermutationIndex, Search, levenshtein};
use std::num::NonZeroUsize;

fn n(i: usize) -> NonZeroUsize {
    NonZeroUsize::new(i).unwrap()
}

#[test]
fn inverse_ranks_and_ties_are_not_edit_distances() {
    let dict = Dictionary::from_text(include_str!("../ejemplos/animales.txt"));
    let index = PermutationIndex::new(&dict, n(3)).unwrap();
    assert_eq!(index.anchors(), [1, 2, 3]);
    assert_eq!(index.build_evaluations(), 21);
    assert_eq!(index.ranks(3).unwrap(), [1, 2, 0]);
    assert_eq!(index.ranks(5), index.ranks(7));
    assert!(index.ranks(0).is_none() && index.ranks(8).is_none());
    let mode = Search::Nearest(n(3));
    let (partial, t) = index.trace("palo", mode, n(3));
    assert_eq!(t.query_ranks, [1, 2, 0]);
    assert_eq!(t.scores, [(3, 0), (5, 0), (7, 0)]);
    assert_eq!(
        partial
            .results
            .hits
            .iter()
            .map(|h| (h.id, h.distance))
            .collect::<Vec<_>>(),
        [(7, 0), (3, 1), (5, 3)]
    );
    assert_eq!((partial.results.evaluations, partial.reuses), (5, 1));
    assert!(matches!(t.steps[3].action, Action::Rank));
    assert!(matches!(t.steps[4].action, Action::CachedCandidate));
    assert_eq!(
        index.search("palo", mode, n(5)).results.hits,
        dict.search("palo", mode).hits
    );
    assert!(
        index
            .search("palo", Search::Radius(0), n(2))
            .results
            .hits
            .is_empty()
    );
}

#[test]
fn empty_dictionary_and_limits() {
    let empty = Dictionary::from_text("");
    let idx = PermutationIndex::new(&empty, n(usize::MAX)).unwrap();
    let r = idx.search("", Search::Radius(0), n(usize::MAX));
    assert_eq!((r.candidates, r.results.evaluations), (0, 0));
    assert!(r.results.hits.is_empty());
    let dup = Dictionary::from_text("a\na\na\nb");
    assert!(PermutationIndex::new(&dup, n(3)).is_err());
    let idx = PermutationIndex::new(&dup, n(2)).unwrap();
    assert_eq!(idx.anchors(), [1, 4]);
    let r = idx.search("a", Search::Nearest(n(10)), n(usize::MAX));
    assert_eq!(r.results.hits, dup.search("a", Search::Nearest(n(10))).hits);
    assert_eq!((r.candidates, r.results.evaluations, r.reuses), (4, 4, 2));
}

// Oráculo de prueba: la posición se obtiene contando las referencias que
// preceden a cada una, sin usar el montículo ni las permutaciones del motor.
fn ranks(word: &str, anchors: &[&str]) -> Vec<u8> {
    let distances: Vec<_> = anchors
        .iter()
        .enumerate()
        .map(|(i, a)| (levenshtein(word, a), i))
        .collect();
    distances
        .iter()
        .map(|d| distances.iter().filter(|other| *other < d).count() as u8)
        .collect()
}

#[test]
fn all_prefixes_against_independent_order_and_scan() {
    let mut words = ["", "a", "b", "á", "a\u{301}", "aa", "ab", "a", "🦀", "bb"];
    for _ in 0..words.len() {
        words.rotate_left(1);
        let dict = Dictionary::from_text(&(words.join("\n") + "\n"));
        for p in [1, 2, 4, 9] {
            let index = PermutationIndex::new(&dict, n(p)).unwrap();
            let anchors: Vec<_> = index.anchors().iter().map(|i| words[i - 1]).collect();
            for q in ["", "a", "á", "a🦀", "bb", "ab", "z"] {
                let target = ranks(q, &anchors);
                let mut predicted: Vec<_> = words
                    .iter()
                    .enumerate()
                    .map(|(i, w)| {
                        let positions = ranks(w, &anchors);
                        assert_eq!(index.ranks(i + 1).unwrap(), positions);
                        let score: usize = positions
                            .iter()
                            .zip(&target)
                            .map(|(a, b)| usize::from(a.abs_diff(*b)).pow(2))
                            .sum();
                        (score, i + 1)
                    })
                    .collect();
                predicted.sort_unstable();
                for mode in [
                    Search::Radius(0),
                    Search::Radius(1),
                    Search::Radius(usize::MAX),
                    Search::Nearest(n(1)),
                    Search::Nearest(n(3)),
                    Search::Nearest(n(12)),
                ] {
                    let exact = dict.search(q, mode);
                    let mut recovered = 0;
                    for b in 1..=words.len() {
                        let r = index.search(q, mode, n(b));
                        let mut expected: Vec<_> = predicted[..b]
                            .iter()
                            .map(|&(_, id)| (levenshtein(q, words[id - 1]), id))
                            .collect();
                        expected.sort_unstable();
                        match mode {
                            Search::Radius(radius) => expected.retain(|&(d, _)| d <= radius),
                            Search::Nearest(k) => expected.truncate(k.get()),
                        }
                        assert_eq!(
                            r.results
                                .hits
                                .iter()
                                .map(|h| (h.distance, h.id))
                                .collect::<Vec<_>>(),
                            expected
                        );
                        let overlap = r
                            .results
                            .hits
                            .iter()
                            .filter(|h| exact.hits.contains(h))
                            .count();
                        assert!(overlap >= recovered);
                        recovered = overlap;
                        assert_eq!(r.results.evaluations, p + b - r.reuses);
                        assert!(r.results.evaluations <= words.len());
                        if b == words.len() {
                            assert_eq!(r.results.hits, exact.hits);
                        }
                    }
                }
            }
        }
    }
}

#[test]
fn byte_ranks_reach_256_references() {
    let words: Vec<_> = ('一'..).take(257).map(String::from).collect();
    let refs: Vec<_> = words.iter().map(String::as_str).collect();
    let dict = Dictionary::from_text(&(refs.join("\n") + "\n"));
    assert!(PermutationIndex::new(&dict, n(257)).is_err());
    let index = PermutationIndex::new(&dict, n(256)).unwrap();
    for id in [1, 128, 256, 257] {
        assert_eq!(index.ranks(id).unwrap(), ranks(refs[id - 1], &refs[..256]));
    }
}
