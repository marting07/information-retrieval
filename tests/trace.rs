use proximidad::trace::Action;
use proximidad::{BkTree, Dictionary, FqTree, Search};
use std::num::NonZeroUsize;

#[test]
fn fqt_shared_pivot_and_pruned_leaf() {
    let dict = Dictionary::from_text(include_str!("../ejemplos/fqt.txt"));
    let tree = FqTree::new(&dict, NonZeroUsize::MIN);
    let (found, trace) = tree.trace("ab", Search::Radius(1));
    use Action::*;
    let actions: Vec<_> = trace.iter().map(|s| s.action).collect();
    assert!(matches!(
        actions.as_slice(),
        [
            Pivot,
            Pivot,
            CachedLeaf,
            Leaf,
            CachedPivot,
            Prune,
            Leaf,
            CachedLeaf
        ]
    ));
    let shared = &trace[4];
    assert_ne!(shared.node, trace[1].node);
    assert_eq!(shared.id, trace[1].id);
    assert_eq!(shared.hits, trace[3].hits);
    assert_eq!(shared.hits.len(), 2);
    let cut = &trace[5];
    assert_eq!((cut.value, cut.radius), (2, 1));
    assert_eq!(tree.layout()[cut.node].records, [5]);
    assert_eq!(trace.last().unwrap().hits, found.results.hits);
    assert_eq!(found.results.evaluations, 4);
}

#[test]
fn bkt_shrinks_radius_before_pruning_pending_branch() {
    let dict = Dictionary::from_text(include_str!("../ejemplos/fqt.txt"));
    let tree = BkTree::new(&dict);
    let (found, trace) = tree.trace("ab", Search::Nearest(NonZeroUsize::MIN));
    assert_eq!(trace[0].radius, 1);
    assert_eq!(trace[1].radius, 0);
    assert_eq!(found.pruned_branches, 2);
    for step in &trace[2..] {
        assert!(matches!(step.action, Action::Prune));
        assert!(step.value > step.radius);
        assert_eq!(step.hits, found.results.hits);
    }
}
