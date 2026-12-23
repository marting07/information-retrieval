use proximidad::trace::Action;
use proximidad::{Dictionary, FqTree, Search, levenshtein};
use std::num::NonZeroUsize;

#[test]
fn every_path_has_h_distinct_shared_pivots_and_correct_edges() {
    let text = "aa\nab\nac\nbb\ncc\naa\n";
    let dict = Dictionary::from_text(text);
    for h in 0..=5 {
        let tree = FqTree::fixed_height(&dict, h).unwrap();
        assert_eq!(tree.level_count(), h);
        assert_eq!(tree.build_evaluations(), 5 * h);
        let nodes = tree.layout();
        let mut pivots = vec![None; h];
        let mut seen = vec![false; 6];
        let mut stack = vec![(0, Vec::<(usize, usize)>::new())];
        while let Some((idx, path)) = stack.pop() {
            let node = &nodes[idx];
            if let Some(p) = node.pivot {
                let depth = path.len();
                assert!(node.records.is_empty() && !node.children.is_empty());
                assert_eq!(*pivots[depth].get_or_insert(p), p);
                assert!(!path.iter().any(|&(id, _)| id == p));
                for &(edge, child) in &node.children {
                    let mut route = path.clone();
                    route.push((p, edge));
                    stack.push((child, route));
                }
            } else {
                assert_eq!(path.len(), h);
                assert!(!node.records.is_empty() && node.children.is_empty());
                for &id in &node.records {
                    assert!(!std::mem::replace(&mut seen[id - 1], true));
                    for &(p, edge) in &path {
                        assert_eq!(
                            levenshtein(&dict.word(p).unwrap(), &dict.word(id).unwrap()),
                            edge
                        );
                    }
                }
            }
        }
        assert!(seen.into_iter().all(|v| v));
    }
}

#[test]
fn shared_pivot_extends_singletons_and_prunes_cc() {
    let dict = Dictionary::from_text(include_str!("../ejemplos/fqt.txt"));
    let one = FqTree::fixed_height(&dict, 1)
        .unwrap()
        .search("ab", Search::Radius(1));
    let tree = FqTree::fixed_height(&dict, 2).unwrap();
    let (two, trace) = tree.trace("ab", Search::Radius(1));
    assert_eq!(one.results.hits, two.results.hits);
    assert_eq!((one.results.evaluations, two.results.evaluations), (5, 4));
    assert_eq!((tree.node_count(), tree.build_evaluations()), (9, 10));
    assert_eq!((two.pivot_evaluations, two.pivot_reuses), (2, 2));
    assert_eq!((two.leaf_evaluations, two.leaf_reuses), (2, 2));
    assert_eq!(trace.len(), 9);
    assert!(matches!(trace[5].action, Action::Prune));
    assert_eq!(tree.layout()[trace[5].node].records, [5]);
    assert!(matches!(trace[7].action, Action::CachedPivot));
    assert_eq!(trace[7].id, 2);
    assert_eq!(trace[8].id, 1);
}

#[test]
fn height_limits_empty_and_early_stop() {
    let empty = Dictionary::from_text("");
    let tree = FqTree::fixed_height(&empty, 3).unwrap();
    assert_eq!((tree.level_count(), tree.node_count()), (0, 0));
    assert!(tree.search("", Search::Radius(0)).results.hits.is_empty());
    let dict = Dictionary::from_text("a\na\nb");
    assert!(FqTree::fixed_height(&dict, 3).is_err());
    assert!(FqTree::fixed_height(&dict, usize::MAX).is_err());
    let tree = FqTree::fixed_height(&dict, 2).unwrap();
    let miss = tree.search("abc", Search::Radius(0));
    assert_eq!((miss.pivot_evaluations, miss.pruned_branches), (1, 2));
    assert!(miss.results.hits.is_empty());
    let all = tree.search("", Search::Radius(usize::MAX));
    assert_eq!((all.leaf_evaluations, all.leaf_reuses), (0, 2));
    assert_eq!(all.results.hits.len(), 3);
}

#[test]
fn exact_for_all_heights_orders_ties_and_unicode() {
    let mut words = [
        "", "a", "b", "aa", "ab", "ba", "bb", "ab", "", "ñ", "n", "á", "a\u{301}", "🦀", "a b",
    ];
    for _ in 0..words.len() {
        words.rotate_left(1);
        let dict = Dictionary::from_text(&(words.join("\n") + "\n"));
        for h in 0..=13 {
            let tree = FqTree::fixed_height(&dict, h).unwrap();
            for q in words.iter().copied().chain(["x", "a🦀", "abba"]) {
                for mode in (0..=4)
                    .map(Search::Radius)
                    .chain((1..=16).map(|k| Search::Nearest(NonZeroUsize::new(k).unwrap())))
                {
                    let found = tree.search(q, mode);
                    assert_eq!(
                        found.results.hits,
                        dict.search(q, mode).hits,
                        "{h} {q:?} {mode:?}"
                    );
                    assert_eq!(
                        found.results.evaluations,
                        found.pivot_evaluations + found.leaf_evaluations
                    );
                    assert!(found.results.evaluations <= 13 && found.pivot_evaluations <= h);
                    assert!(found.leaf_reuses <= found.pivot_evaluations);
                }
            }
        }
    }
}
