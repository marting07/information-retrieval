use proximidad::{BkTree, Dictionary, Hit, Search};
use std::num::NonZeroUsize;

fn nearest(k: usize) -> Search {
    Search::Nearest(NonZeroUsize::new(k).unwrap())
}

#[test]
fn example_prunes_an_entire_branch() {
    let dictionary = Dictionary::from_text(include_str!("../ejemplos/palabras.txt"));
    let tree = BkTree::new(&dictionary);
    assert_eq!(tree.node_count(), 4);
    assert_eq!(tree.build_evaluations(), 4);
    for (mode, expected) in [
        (Search::Radius(0), 1),
        (Search::Radius(1), 3),
        (nearest(2), 3),
        (Search::Radius(usize::MAX), 4),
    ] {
        let found = tree.search("casa", mode);
        assert_eq!(found.results.hits, dictionary.search("casa", mode).hits);
        assert_eq!(found.results.evaluations, expected);
        assert_eq!(
            found.pruned_branches,
            match expected {
                1 => 2,
                3 => 1,
                _ => 0,
            }
        );
    }
    let found = tree.search("perro", Search::Radius(0));
    assert_eq!(found.pruned_branches, 1);
    assert_eq!(found.results.evaluations, 2);
}

#[test]
fn tied_candidate_from_pending_branch_wins_by_line_number() {
    // d(abb,aaa)=2. La rama 2 (abc) va primero. La rama 1 (aab)
    // queda en el límite exacto y gana el empate aunque se visite después.
    let dictionary = Dictionary::from_text("aaa\naab\nabc");
    let found = BkTree::new(&dictionary).search("abb", nearest(1));
    assert_eq!(found.results.hits, [Hit { distance: 1, id: 2 }]);
    assert_eq!(found.results.evaluations, 3);
}

#[test]
fn tighter_radius_prunes_an_already_queued_branch() {
    let dictionary = Dictionary::from_text("aaa\naab\nabb");
    let found = BkTree::new(&dictionary).search("abb", nearest(1));
    assert_eq!(found.results.hits, [Hit { distance: 0, id: 3 }]);
    assert_eq!(found.results.evaluations, 2);
    assert_eq!(found.pruned_branches, 1);
}

#[test]
fn identical_words_use_one_node_and_keep_all_ids() {
    let dictionary = Dictionary::from_text(&"ñ\n".repeat(1000));
    let tree = BkTree::new(&dictionary);
    assert_eq!(tree.node_count(), 1);
    assert_eq!(tree.build_evaluations(), 999);
    for mode in [nearest(3), nearest(usize::MAX), Search::Radius(0)] {
        let r = tree.search("ñ", mode);
        assert_eq!(r.results.hits, dictionary.search("ñ", mode).hits);
        assert_eq!(r.results.evaluations, 1);
        assert_eq!(r.pruned_branches, 0);
    }
}

#[test]
fn matches_scan_across_insertion_orders_and_cutoffs() {
    let mut words = [
        "", "a", "b", "aa", "ab", "ba", "bb", "ab", "", "ñ", "n", "á", "a\u{301}", "🦀", "a b",
    ];
    for turn in 0..words.len() {
        words.rotate_left(1);
        let dictionary = Dictionary::from_text(&(words.join("\n") + "\n"));
        let tree = BkTree::new(&dictionary);
        assert_eq!(tree.node_count(), words.len() - 2);
        for q in words.iter().copied().chain(["x", "a🦀", "abba"]) {
            for mode in (0..=4)
                .map(Search::Radius)
                .chain((1..=words.len() + 1).map(nearest))
            {
                let found = tree.search(q, mode);
                assert_eq!(
                    found.results.hits,
                    dictionary.search(q, mode).hits,
                    "{turn} {q:?} {mode:?}"
                );
                assert!(found.results.evaluations <= tree.node_count());
                assert!(found.pruned_branches <= tree.node_count() - found.results.evaluations);
            }
        }
    }
}

#[test]
fn nearest_visits_only_nodes_within_final_radius() {
    // Seguir la menor cota de todo el árbol evita evaluar cualquier nodo que una
    // búsqueda por radio con la distancia del último vecino habría descartado.
    let words: Vec<String> = (0..4usize.pow(5))
        .map(|mut n| {
            (0..5)
                .map(|_| {
                    let letter = b"abcd"[n % 4] as char;
                    n = n / 4 * 5 % 1024;
                    letter
                })
                .collect()
        })
        .collect();
    let dictionary = Dictionary::from_text(&words.join("\n"));
    let tree = BkTree::new(&dictionary);
    for query in ["abcda", "ddddd", "acbdca", "zz"] {
        for k in [1, 3, 10] {
            let found = tree.search(query, nearest(k)).results;
            assert_eq!(found.hits, dictionary.search(query, nearest(k)).hits);
            let radius = found.hits.last().unwrap().distance;
            let ball = tree.search(query, Search::Radius(radius)).results;
            assert!(found.evaluations <= ball.evaluations, "{query} {k}");
        }
    }
}

#[test]
fn nodes_are_stored_in_preorder_with_original_edges() {
    let dictionary = Dictionary::from_text("aaaa\naaab\naabb\nabbb\naaac\naaab");
    let nodes = BkTree::new(&dictionary).layout();
    let records: Vec<_> = nodes.iter().map(|n| n.records.clone()).collect();
    let children: Vec<_> = nodes.iter().map(|n| n.children.clone()).collect();
    // aaac cuelga de aaab y se insertó después que aabb. En preorden la precede.
    assert_eq!(records, [vec![1], vec![2, 6], vec![5], vec![3], vec![4]]);
    assert_eq!(
        children,
        [
            vec![(1, 1), (2, 3), (3, 4)],
            vec![(1, 2)],
            vec![],
            vec![],
            vec![]
        ]
    );
}

#[test]
fn empty_and_single_entry_dictionaries() {
    for text in ["", "\n", "palabra"] {
        let dictionary = Dictionary::from_text(text);
        let tree = BkTree::new(&dictionary);
        assert_eq!(tree.build_evaluations(), 0);
        for mode in [nearest(2), Search::Radius(0)] {
            let found = tree.search("", mode);
            assert_eq!(found.results.hits, dictionary.search("", mode).hits);
            assert_eq!(found.results.evaluations, tree.node_count());
        }
    }
}
