use proximidad::{Dictionary, FqArray, Hit, Search};
use std::num::NonZeroUsize;

fn nearest(k: usize) -> Search {
    Search::Nearest(NonZeroUsize::new(k).unwrap())
}

#[test]
fn example_opens_only_compatible_rows() {
    // Filas (d a aa, d a ab): aa 01, ab 10, ac 11, bb 21, cc 22. La consulta es 10.
    let dictionary = Dictionary::from_text(include_str!("../ejemplos/fqt.txt"));
    let index = FqArray::new(&dictionary, 2).unwrap();
    assert_eq!(index.build_evaluations(), 10);
    let found = index.search("ab", Search::Radius(1));
    let hits = [(0, 2), (1, 1), (1, 3), (1, 4)].map(|(distance, id)| Hit { distance, id });
    assert_eq!(found.results.hits, hits);
    // Solo cc queda fuera. Dos pivotes más cuatro candidatos.
    assert_eq!((found.candidates, found.results.evaluations), (4, 6));
}

#[test]
fn matches_scan_for_every_height_and_cutoff() {
    let mut words: Vec<String> = [
        "", "a", "ab", "ab", "", "ñ", "á", "a\u{301}", "🦀", "a b", "abcdefgh",
    ]
    .map(String::from)
    .to_vec();
    // Suficientes filas para que haya que partir tramos.
    words.extend((0..243).map(|n| {
        (0..5)
            .map(|i| ["a", "b", "ñ"][n / 3usize.pow(i) % 3])
            .collect()
    }));
    for turn in [0, 7, 100] {
        words.rotate_left(turn);
        let dictionary = Dictionary::from_text(&(words.join("\n") + "\n"));
        for height in [0, 1, 2, 5, 12] {
            let index = FqArray::new(&dictionary, height).unwrap();
            assert_eq!(index.build_evaluations(), words.len() * height);
            for query in ["", "ab", "aabbñ", "ñañaña", "zzz", "🦀"] {
                for mode in (0..=6)
                    .map(Search::Radius)
                    .chain([1, 2, 9, 300].map(nearest))
                {
                    let found = index.search(query, mode);
                    let expected = dictionary.search(query, mode).hits;
                    assert_eq!(found.results.hits, expected, "{height} {query:?} {mode:?}");
                    assert_eq!(found.results.evaluations, height + found.candidates);
                    assert!(found.candidates <= words.len());
                }
            }
        }
    }
}

#[test]
fn distances_over_a_byte_keep_exact_answers() {
    let long = "a".repeat(300);
    let longer = "a".repeat(700);
    let dictionary = Dictionary::from_text(&format!("a\n{long}\n{longer}\nb"));
    let index = FqArray::new(&dictionary, 2).unwrap();
    for query in ["a", &long, &longer, &"a".repeat(560)] {
        for mode in [0, 140, 260, 400, 1000].map(Search::Radius) {
            assert_eq!(
                index.search(query, mode).results.hits,
                dictionary.search(query, mode).hits
            );
        }
        assert_eq!(
            index.search(query, nearest(2)).results.hits,
            dictionary.search(query, nearest(2)).hits
        );
    }
}

#[test]
fn empty_dictionary_and_height_limit() {
    let empty = Dictionary::from_text("");
    let index = FqArray::new(&empty, 5).unwrap();
    assert_eq!(index.level_count(), 0);
    assert_eq!(index.search("a", nearest(1)).results.evaluations, 0);
    let repeated = Dictionary::from_text("a\na\nb");
    assert!(FqArray::new(&repeated, 3).is_err());
    assert!(FqArray::new(&repeated, 2).is_ok());
}
