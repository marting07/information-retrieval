use proximidad::{Dictionary, Hit, Search, levenshtein};

// Oráculo para cadenas cortas. Enumera las ediciones de prefijos sin reutilizar la fila.
fn brute(a: &[char], b: &[char]) -> usize {
    match (a, b) {
        ([], _) => b.len(),
        (_, []) => a.len(),
        ([x, xs @ ..], [y, ys @ ..]) => (brute(xs, ys) + usize::from(x != y))
            .min(1 + brute(xs, b))
            .min(1 + brute(a, ys)),
    }
}

fn sample() -> Vec<String> {
    let mut words = vec![String::new()];
    for len in 1..=3 {
        for bits in 0..(1 << len) {
            words.push(
                (0..len)
                    .map(|i| if bits & (1 << i) == 0 { 'a' } else { 'ñ' })
                    .collect(),
            );
        }
    }
    words
}

#[test]
fn unit_cost_and_unicode() {
    for (a, b, d) in [
        ("kitten", "sitting", 3),
        ("casa", "perro", 5),
        ("", "🦀", 1),
        ("casa", "Casa", 1),
        ("niño", "nino", 1),
        ("á", "a\u{301}", 2),
        ("ab", "ba", 2),
        ("casa", "casas", 1),
    ] {
        assert_eq!(levenshtein(a, b), d);
    }
}

#[test]
fn metric_axioms_and_independent_oracle() {
    let words = sample();
    for a in &words {
        for b in &words {
            let d = levenshtein(a, b);
            assert_eq!(d == 0, a == b);
            assert_eq!(d, levenshtein(b, a));
            assert_eq!(
                d,
                brute(
                    &a.chars().collect::<Vec<_>>(),
                    &b.chars().collect::<Vec<_>>()
                )
            );
            for c in &words {
                assert!(d <= levenshtein(a, c) + levenshtein(c, b));
            }
        }
    }
}

#[test]
fn manual_heap_matches_full_order_for_every_k_and_radius() {
    let mut words = sample();
    words.extend(["ñ".to_string(), "a".to_string(), String::new()]);
    let dictionary = Dictionary::from_text(&(words.join("\n") + "\n"));
    for query in sample() {
        let mut expected: Vec<_> = words
            .iter()
            .enumerate()
            .map(|(i, word)| Hit {
                id: i + 1,
                distance: levenshtein(&query, word),
            })
            .collect();
        // Solo en pruebas se usa la ordenación de la biblioteca estándar.
        expected.sort_by_key(|h| (h.distance, h.id));
        for k in 1..=words.len() + 1 {
            let found = dictionary.search(&query, Search::Nearest(k.try_into().unwrap()));
            assert_eq!(found.evaluations, words.len());
            assert_eq!(found.hits, expected[..k.min(words.len())]);
            let filtered =
                dictionary.filtered_search(&query, Search::Nearest(k.try_into().unwrap()));
            assert_eq!(filtered.hits, found.hits);
            assert!(filtered.evaluations <= words.len());
        }
        for r in 0..=4 {
            let found = dictionary.search(&query, Search::Radius(r));
            let filtered = dictionary.filtered_search(&query, Search::Radius(r));
            assert_eq!(filtered.hits, found.hits);
            let length = query.chars().count();
            let near = |w: &&String| w.chars().count().abs_diff(length) <= r;
            assert_eq!(filtered.evaluations, words.iter().filter(near).count());
            assert_eq!(found.evaluations, words.len());
            assert_eq!(
                found.hits,
                expected
                    .iter()
                    .copied()
                    .filter(|h| h.distance <= r)
                    .collect::<Vec<_>>()
            );
        }
    }
}

#[test]
fn empty_dictionary_and_empty_word_are_distinct() {
    let empty = Dictionary::from_text("");
    assert!(empty.search("", Search::Radius(0)).hits.is_empty());
    assert_eq!(empty.word(0), None);
    let dictionary = Dictionary::from_text("\r\n\r\nabc\r\n");
    assert_eq!(dictionary.word(1).as_deref(), Some(""));
    assert_eq!(dictionary.word(3).as_deref(), Some("abc"));
    assert_eq!(dictionary.word(4), None);
    assert_eq!(dictionary.search("", Search::Radius(0)).hits.len(), 2);
}
