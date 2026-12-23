//! Exporta solo números y etiquetas estáticas. El texto lo gestiona el visor de Python.
#![forbid(unsafe_code)]
use proximidad::trace::{Action, NodeView, Step};
use proximidad::{BkTree, Dictionary, FqTree, Results, Search};
use std::io::{self, BufRead};
use std::num::NonZeroUsize;

fn layout(method: &str, nodes: Vec<NodeView>) {
    for n in nodes {
        let edges: Vec<_> = n
            .children
            .into_iter()
            .map(|(e, child)| [e, child])
            .collect();
        println!(
            "{method}\tnode\t[{},{:?},{:?}]",
            n.pivot.unwrap_or(0),
            n.records,
            edges
        );
    }
}

fn export(method: &str, key: &str, baseline: &Results, results: Results, steps: Vec<Step>) {
    assert_eq!(results.hits, baseline.hits);
    assert_eq!(steps.last().unwrap().hits, results.hits);
    let calculated = steps
        .iter()
        .filter(|s| {
            matches!(
                s.action,
                Action::Scan | Action::Bkt | Action::Pivot | Action::Leaf
            )
        })
        .count();
    assert_eq!(calculated, results.evaluations);
    for s in steps {
        let hits: Vec<_> = s.hits.iter().map(|hit| [hit.id, hit.distance]).collect();
        let radius = if s.radius == usize::MAX {
            "null".to_owned()
        } else {
            s.radius.to_string()
        };
        println!(
            "{method}\t{key}\t[{},\"{:?}\",{},{},{radius},{hits:?}]",
            s.node, s.action, s.id, s.value
        );
    }
}

fn main() -> io::Result<()> {
    let text = std::fs::read_to_string(std::env::args().nth(1).expect("Diccionario de ejemplo"))?;
    let n = text.lines().count();
    assert!((1..=12).contains(&n), "El visor usa diccionarios pequeños");
    let dict = Dictionary::from_text(&text);
    let bk = BkTree::new(&dict);
    let mut fixed = [1, 2, 4]
        .map(|capacity| {
            (
                format!("fqt{capacity}"),
                FqTree::new(&dict, NonZeroUsize::new(capacity).unwrap()),
            )
        })
        .into_iter()
        .collect::<Vec<_>>();
    for height in 1..=4 {
        let tree = FqTree::fixed_height(&dict, height).map_err(io::Error::other)?;
        fixed.push((format!("fhfqt{height}"), tree));
    }
    layout(
        "scan",
        (1..=n)
            .map(|id| NodeView {
                pivot: None,
                records: vec![id],
                children: vec![],
            })
            .collect(),
    );
    layout("bkt", bk.layout());
    for (name, tree) in &fixed {
        layout(name, tree.layout());
    }
    for (i, q) in io::stdin().lock().lines().enumerate() {
        let q = q?;
        for (mode, key) in (0..=3)
            .map(|r| (Search::Radius(r), format!("{i}-r{r}")))
            .chain((1..=n).map(|k| {
                (
                    Search::Nearest(NonZeroUsize::new(k).unwrap()),
                    format!("{i}-k{k}"),
                )
            }))
        {
            let baseline = dict.search(&q, mode);
            let (scan, steps) = dict.trace(&q, mode);
            export("scan", &key, &baseline, scan, steps);
            let (found, steps) = bk.trace(&q, mode);
            assert_eq!(found.results.hits, bk.search(&q, mode).results.hits);
            export("bkt", &key, &baseline, found.results, steps);
            for (name, tree) in &fixed {
                let (found, steps) = tree.trace(&q, mode);
                let check = tree.search(&q, mode);
                assert_eq!(found.results.hits, check.results.hits);
                assert_eq!(
                    found.pivot_reuses,
                    steps
                        .iter()
                        .filter(|s| matches!(s.action, Action::CachedPivot))
                        .count()
                );
                assert_eq!(
                    found.pruned_branches,
                    steps
                        .iter()
                        .filter(|s| matches!(s.action, Action::Prune))
                        .count()
                );
                assert_eq!(
                    found.leaf_reuses + found.leaf_evaluations,
                    steps
                        .iter()
                        .filter(|s| matches!(s.action, Action::Leaf | Action::CachedLeaf))
                        .count()
                );
                export(name, &key, &baseline, found.results, steps);
            }
        }
    }
    Ok(())
}
