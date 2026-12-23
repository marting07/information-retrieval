//! Observación opcional de búsquedas para ejemplos didácticos pequeños.
//! El recorrido normal se compila con un observador vacío sin copias de resultados.
use super::{Candidates, Hit};

pub struct NodeView {
    pub pivot: Option<usize>,
    pub records: Vec<usize>,
    pub children: Vec<(usize, usize)>,
}

#[derive(Clone, Copy, Debug)]
pub enum Action {
    Anchor,
    Rank,
    Verify,
    CachedCandidate,
    Scan,
    Bkt,
    Pivot,
    CachedPivot,
    Leaf,
    CachedLeaf,
    Prune,
}

pub struct Step {
    pub node: usize,
    pub action: Action,
    /// Línea del objeto o cero al podar o comparar permutaciones.
    pub id: usize,
    /// Distancia calculada o reutilizada. Para una poda indica la cota. Para Rank indica el número de filas.
    pub value: usize,
    pub radius: usize,
    pub hits: Vec<Hit>,
}

pub(crate) fn capture(
    out: &mut Vec<Step>,
    node: usize,
    action: Action,
    id: usize,
    value: usize,
    state: &Candidates,
) {
    let snapshot = Candidates {
        mode: state.mode,
        hits: state.hits.clone(),
    };
    out.push(Step {
        node,
        action,
        id,
        value,
        radius: state.radius(),
        hits: snapshot.finish(0).hits,
    });
}
