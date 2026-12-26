use proximidad::{DocumentIndex, Model, Neighborhoods, SimilarDocuments, VectorSpace};
use std::collections::BTreeSet;
use std::num::NonZeroUsize;

fn n(value: usize) -> NonZeroUsize {
    NonZeroUsize::new(value).unwrap()
}

/// Textos al azar. Los temas comparten vocabulario y dejan parecidos muy distintos.
fn corpus() -> String {
    let mut state = 1729u64;
    let mut next = |below: u64| {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        state % below
    };
    let mut text = String::new();
    for i in 0..150 {
        for _ in 0..12 {
            let word = if next(3) == 0 {
                next(40)
            } else {
                40 + 10 * (i % 8) + next(10)
            };
            text += &format!("p{word} ");
        }
        text += "\n";
    }
    text + "\nunico\n"
}

#[test]
fn an_unlimited_budget_gives_the_exact_answer() {
    let text = corpus();
    let index = DocumentIndex::from_text(&text);
    let similar = SimilarDocuments::new(&index);
    let vectors = VectorSpace::new(&similar);
    let space = Neighborhoods::new(&vectors, &similar, n(20));
    let order: Vec<u32> = (0..index.len() as u32).rev().collect();
    let small_world = vectors.small_world(&order, n(3), n(9));
    for graph in [space.half_space(), space.nearest(n(3)), small_world] {
        for query in ["p1 p45 p46", "p50 p50 p51 p2", "unico", "nada", ""] {
            let exact = index.search(query, Model::TfIdf, n(10)).hits;
            let found = graph.search(query, n(10), n(10_000));
            assert_eq!(found.evaluations, index.len());
            assert_eq!(found.hits.len(), exact.len());
            for (a, b) in found.hits.iter().zip(&exact) {
                assert!((a.score - b.score).abs() < 1e-5);
            }
            let short = graph.search(query, n(10), n(7));
            assert_eq!(short.evaluations, 7);
        }
    }
}

#[test]
fn few_visits_find_the_neighbors() {
    let text = corpus();
    let index = DocumentIndex::from_text(&text);
    let similar = SimilarDocuments::new(&index);
    let vectors = VectorSpace::new(&similar);
    let space = Neighborhoods::new(&vectors, &similar, n(20));
    let graph = space.half_space();
    let mut found = 0;
    for query in text.lines().take(150) {
        // El propio documento está en la colección y debe ser el primero.
        let best = graph.search(query, n(1), n(75)).hits[0];
        found += usize::from((best.score - 1.0).abs() < 1e-5);
    }
    assert!(found >= 140, "{found} de 150");
}

#[test]
fn links_follow_the_definition_in_both_directions() {
    let text = corpus();
    let index = DocumentIndex::from_text(&text);
    let similar = SimilarDocuments::new(&index);
    let vectors = VectorSpace::new(&similar);
    let space = Neighborhoods::new(&vectors, &similar, n(20));
    let near = |id| similar.search(id, n(20)).unwrap().hits;
    let cosine = |a, b| {
        let all = similar.search(a, n(1000)).unwrap().hits;
        all.iter().find(|h| h.id == b).map_or(0.0, |h| h.score)
    };
    let mut nearest = vec![BTreeSet::new(); index.len() + 1];
    let mut half_space = nearest.clone();
    for id in 1..=index.len() {
        for hit in near(id).iter().take(3) {
            nearest[id].insert(hit.id);
            nearest[hit.id].insert(id);
        }
        // Un vecino se conserva si ningún enlace anterior está más cerca de él que el documento.
        let mut links: Vec<usize> = Vec::new();
        for hit in near(id) {
            if links.iter().all(|&link| cosine(link, hit.id) <= hit.score) {
                links.push(hit.id);
            }
        }
        for link in links {
            half_space[id].insert(link);
            half_space[link].insert(id);
        }
    }
    for (graph, expected) in [
        (space.nearest(n(3)), nearest),
        (space.half_space(), half_space),
    ] {
        for (id, links) in expected.iter().enumerate().skip(1) {
            assert_eq!(
                graph.links(id).unwrap(),
                Vec::from_iter(links.clone()),
                "{id}"
            );
        }
        assert!(graph.links(0).is_none() && graph.links(index.len() + 1).is_none());
        assert_eq!(
            graph.link_count(),
            expected.iter().map(BTreeSet::len).sum::<usize>()
        );
    }
}

#[test]
fn an_empty_collection_has_no_answers() {
    let index = DocumentIndex::from_text("");
    let similar = SimilarDocuments::new(&index);
    let vectors = VectorSpace::new(&similar);
    let space = Neighborhoods::new(&vectors, &similar, n(4));
    for graph in [space.half_space(), vectors.small_world(&[], n(2), n(5))] {
        let found = graph.search("a", n(3), n(5));
        assert!(found.hits.is_empty() && found.evaluations == 0);
    }
}

#[test]
fn small_world_links_each_document_with_the_best_inserted_before() {
    let text = corpus();
    let index = DocumentIndex::from_text(&text);
    let similar = SimilarDocuments::new(&index);
    let vectors = VectorSpace::new(&similar);
    // Un orden que mezcla los temas. 61 no divide al total.
    let total = index.len();
    let order: Vec<u32> = (0..total).map(|i| (i * 61 % total) as u32).collect();
    // Sin límite de visitas, los enlaces son los mejores entre los ya insertados.
    let graph = vectors.small_world(&order, n(4), n(total));
    let mut expected = vec![BTreeSet::new(); total + 1];
    for (count, &doc) in order.iter().enumerate() {
        let id = doc as usize + 1;
        let before = &order[..count];
        let hits = similar.search(id, n(total)).unwrap().hits;
        let best = hits.iter().filter(|h| before.contains(&(h.id as u32 - 1)));
        for hit in best.take(4) {
            expected[id].insert(hit.id);
            expected[hit.id].insert(id);
        }
    }
    for (id, links) in expected.iter().enumerate().skip(1) {
        assert_eq!(
            graph.links(id).unwrap(),
            Vec::from_iter(links.clone()),
            "{id}"
        );
    }
    // Con pocas visitas al construir y al buscar, casi siempre se llega al propio documento.
    let graph = vectors.small_world(&order, n(8), n(60));
    let found = text.lines().take(150).filter(|query| {
        let best = graph.search(query, n(1), n(75)).hits[0];
        (best.score - 1.0).abs() < 1e-5
    });
    assert!(found.count() >= 140);
}
