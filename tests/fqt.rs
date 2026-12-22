use proximidad::{Dictionary, FqTree, Hit, Search};
use std::num::NonZeroUsize;

fn size(n: usize) -> NonZeroUsize {
    NonZeroUsize::new(n).unwrap()
}

#[test]
fn two_branches_share_one_pivot_and_verify_leaves_only_once() {
    let dict = Dictionary::from_text(include_str!("../ejemplos/fqt.txt"));
    let tree = FqTree::new(&dict, size(1));
    assert_eq!((tree.level_count(), tree.node_count()), (2, 8));
    assert_eq!(tree.build_evaluations(), 9);
    let found = tree.search("ab", Search::Radius(1));
    assert_eq!(
        found.results.hits,
        [
            Hit { distance: 0, id: 2 },
            Hit { distance: 1, id: 1 },
            Hit { distance: 1, id: 3 },
            Hit { distance: 1, id: 4 },
        ]
    );
    assert_eq!((found.pivot_evaluations, found.pivot_reuses), (2, 1));
    assert_eq!((found.leaf_evaluations, found.leaf_reuses), (2, 2));
    assert_eq!((found.results.evaluations, found.pruned_branches), (4, 1));
    // Otra consulta en el mismo árbol no hereda la caché anterior.
    let other = tree.search("aa", Search::Radius(0));
    assert_eq!((other.pivot_evaluations, other.leaf_evaluations), (1, 0));
    assert_eq!(other.results.hits, [Hit { distance: 0, id: 1 }]);
}

#[test]
fn buckets_stop_at_different_depths() {
    let dict = Dictionary::from_text(include_str!("../ejemplos/fqt.txt"));
    for (capacity, levels, nodes, cost) in [(1, 2, 8, 9), (2, 1, 4, 5), (5, 0, 1, 0)] {
        let tree = FqTree::new(&dict, size(capacity));
        assert_eq!(
            (
                tree.level_count(),
                tree.node_count(),
                tree.build_evaluations()
            ),
            (levels, nodes, cost)
        );
        let all = tree.search("z", Search::Radius(usize::MAX));
        assert_eq!(all.results.evaluations, 5);
        assert_eq!(all.pivot_evaluations, levels);
        assert_eq!(
            all.results.hits,
            dict.search("z", Search::Radius(usize::MAX)).hits
        );
    }
}

#[test]
fn equidistant_data_terminates_without_artificial_height() {
    let dict = Dictionary::from_text("a\nb\nc\nd\ne");
    let tree = FqTree::new(&dict, size(1));
    assert_eq!(tree.level_count(), 4);
    assert_eq!(tree.build_evaluations(), 5 + 4 + 3 + 2);
    assert_eq!(
        tree.search("e", Search::Nearest(size(1))).results.hits,
        [Hit { distance: 0, id: 5 }]
    );
}

#[test]
fn empty_and_duplicate_records_keep_their_line_numbers() {
    for text in ["", "\n", &"ñ\n".repeat(1000)] {
        let dict = Dictionary::from_text(text);
        let tree = FqTree::new(&dict, size(1));
        assert_eq!(tree.level_count(), 0);
        assert_eq!(tree.node_count(), usize::from(!text.is_empty()));
        for mode in [
            Search::Radius(0),
            Search::Nearest(size(3)),
            Search::Nearest(size(usize::MAX)),
        ] {
            let found = tree.search("ñ", mode);
            assert_eq!(found.results.hits, dict.search("ñ", mode).hits);
            assert_eq!(found.results.evaluations, tree.node_count());
        }
    }
}

#[test]
fn keep_boundary_ties_and_recheck_bounds_after_radius_shrinks() {
    let dict = Dictionary::from_text("aaa\naab\nabc");
    let result = FqTree::new(&dict, size(1)).search("abb", Search::Nearest(size(1)));
    assert_eq!(result.results.hits, [Hit { distance: 1, id: 2 }]);
    let exact = FqTree::new(&dict, size(1)).search("abc", Search::Nearest(size(1)));
    assert_eq!(exact.results.hits, [Hit { distance: 0, id: 3 }]);
    assert_eq!(exact.pruned_branches, 2);
}

#[test]
fn matches_scan_across_capacities_orders_and_modes() {
    let mut words = [
        "", "a", "b", "aa", "ab", "ba", "bb", "ab", "", "ñ", "n", "á", "a\u{301}", "🦀", "a b",
    ];
    for turn in 0..words.len() {
        words.rotate_left(1);
        let dict = Dictionary::from_text(&(words.join("\n") + "\n"));
        for capacity in [1, 2, 4, 8, 16] {
            let tree = FqTree::new(&dict, size(capacity));
            for q in words.iter().copied().chain(["x", "a🦀", "abba"]) {
                for mode in (0..=4)
                    .map(Search::Radius)
                    .chain((1..=words.len() + 1).map(|k| Search::Nearest(size(k))))
                {
                    let found = tree.search(q, mode);
                    assert_eq!(
                        found.results.hits,
                        dict.search(q, mode).hits,
                        "{turn} {capacity} {q:?} {mode:?}"
                    );
                    assert_eq!(
                        found.results.evaluations,
                        found.pivot_evaluations + found.leaf_evaluations
                    );
                    assert!(found.pivot_evaluations <= tree.level_count());
                    assert!(found.results.evaluations <= words.len() - 2);
                }
            }
        }
    }
}
