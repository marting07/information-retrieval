//! Búsqueda exacta y aproximada por proximidad en texto. Los identificadores comienzan en 1.
#![forbid(unsafe_code)]

pub mod trace;
use trace::{Action, Step};
mod bkt;
mod documents;
mod fqa;
mod fqt;
mod graph;
mod inverted;
mod kdtree;
mod minhash;
mod permutants;
mod shingles;
pub use bkt::{BkResults, BkTree};
pub use documents::{
    DocumentHit, DocumentIndex, DocumentResults, Model, Projection, SimilarDocuments, tokenize,
};
pub use fqa::{FqArray, FqaResults};
pub use fqt::{FqResults, FqTree};
pub use graph::{Graph, GraphResults, Neighborhoods, VectorSpace};
pub use inverted::{InvertedPermutations, InvertedResults};
pub use kdtree::{KdTree, VectorHit, VectorResults, Vectors};
pub use minhash::{MinHashIndex, MinHashResults};
pub use permutants::{PermutationIndex, PermutationResults, PermutationTrace};
pub use shingles::{DocumentPair, PairResults, ShingleIndex};

/// Distancia de edición con costo unitario sobre valores escalares Unicode.
pub fn levenshtein(a: &str, b: &str) -> usize {
    distance(
        &a.chars().collect::<Vec<_>>(),
        &b.chars().collect::<Vec<_>>(),
        &mut Vec::new(),
    )
}

fn distance(a: &[char], b: &[char], row: &mut Vec<usize>) -> usize {
    let (short, long) = if a.len() <= b.len() { (a, b) } else { (b, a) };
    row.clear();
    row.extend(0..=short.len());
    for (i, x) in long.iter().enumerate() {
        let mut diagonal = row[0];
        row[0] = i + 1;
        for (j, y) in short.iter().enumerate() {
            let above = row[j + 1];
            row[j + 1] = (above + 1)
                .min(row[j] + 1)
                .min(diagonal + usize::from(x != y));
            diagonal = above;
        }
    }
    row[short.len()]
}

/// Distancia exacta si no supera `limit`, o `None` en cuanto se sabe que lo supera.
///
/// Alejarse c diagonales del inicio cuesta al menos |c| y volver a la que termina
/// en la última celda cuesta otro tanto. Solo se calcula la banda de diagonales
/// en la que ambos costos caben en el límite.
fn distance_within(a: &[char], b: &[char], limit: usize, row: &mut Vec<usize>) -> Option<usize> {
    let (short, long) = if a.len() <= b.len() { (a, b) } else { (b, a) };
    let gap = long.len() - short.len();
    if gap > limit {
        return None;
    }
    if limit >= long.len() {
        return Some(distance(short, long, row)); // nunca supera la longitud mayor
    }
    let above = (limit - gap) / 2;
    let below = gap + above;
    let far = limit + 1; // fuera de la banda
    row.clear();
    row.extend((0..=short.len()).map(|j| if j <= above { j } else { far }));
    for (i, x) in long.iter().enumerate() {
        let first = (i + 1).saturating_sub(below).max(1);
        let last = (i + 1 + above).min(short.len());
        let mut diagonal = row[first - 1];
        let mut left = far;
        if first == 1 {
            left = if i < below { i + 1 } else { far };
            row[0] = left;
        }
        let mut best = left;
        for (cell, y) in row[first..=last].iter_mut().zip(&short[first - 1..last]) {
            let value = (*cell + 1)
                .min(left + 1)
                .min(diagonal + usize::from(x != y));
            diagonal = *cell;
            *cell = value;
            left = value;
            best = best.min(value);
        }
        if best > limit {
            return None; // las filas siguientes no pueden bajar
        }
    }
    Some(row[short.len()]).filter(|&d| d <= limit)
}

#[derive(Debug, Clone, Copy)]
pub enum Search {
    Radius(usize),
    Nearest(std::num::NonZeroUsize),
}

/// El orden de los campos fija el desempate por línea original.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Hit {
    pub distance: usize,
    pub id: usize,
}

#[derive(Debug)]
pub struct Results {
    pub hits: Vec<Hit>,
    pub evaluations: usize,
}

pub struct Dictionary {
    words: Vec<Vec<char>>,
}

impl Dictionary {
    /// Cada línea es un registro independiente, incluso si está vacío o repetido.
    pub fn from_text(text: &str) -> Self {
        Self {
            words: text.lines().map(|s| s.chars().collect()).collect(),
        }
    }

    pub fn len(&self) -> usize {
        self.words.len()
    }

    pub fn is_empty(&self) -> bool {
        self.words.is_empty()
    }

    pub fn word(&self, id: usize) -> Option<String> {
        self.words
            .get(id.checked_sub(1)?)
            .map(|w| w.iter().collect())
    }

    pub fn search(&self, query: &str, mode: Search) -> Results {
        self.run(query, mode, |_, _, _| {})
    }

    /// Barrido que omite la distancia cuando la longitud basta para descartar y
    /// deja de calcularla cuando supera el radio.
    /// Pasar de m a n caracteres exige al menos |m − n| inserciones o borrados.
    pub fn filtered_search(&self, query: &str, mode: Search) -> Results {
        let query: Vec<_> = query.chars().collect();
        let mut row = Vec::new();
        let mut candidates = Candidates::new(mode);
        let mut evaluations = 0;
        for (index, word) in self.words.iter().enumerate() {
            // Una cota igual al radio puede ganar un empate por número de línea.
            let radius = candidates.radius();
            if query.len().abs_diff(word.len()) > radius {
                continue;
            }
            evaluations += 1;
            if let Some(distance) = distance_within(&query, word, radius, &mut row) {
                candidates.offer(Hit {
                    distance,
                    id: index + 1,
                });
            }
        }
        candidates.finish(evaluations)
    }

    /// Conserva una instantánea de los resultados por fila para el visor.
    pub fn trace(&self, query: &str, mode: Search) -> (Results, Vec<Step>) {
        let mut steps = Vec::new();
        let result = self.run(query, mode, |index, d, state| {
            trace::capture(&mut steps, index, Action::Scan, index + 1, d, state);
        });
        (result, steps)
    }

    fn run(
        &self,
        query: &str,
        mode: Search,
        mut observe: impl FnMut(usize, usize, &Candidates),
    ) -> Results {
        let query: Vec<_> = query.chars().collect();
        let mut row = Vec::new();
        let mut candidates = Candidates::new(mode);
        let mut evaluations = 0;
        for (index, word) in self.words.iter().enumerate() {
            let d = distance(&query, word, &mut row);
            evaluations += 1;
            candidates.offer(Hit {
                distance: d,
                id: index + 1,
            });
            observe(index, d, &candidates);
        }
        candidates.finish(evaluations)
    }
}

// Mismo orden y desempate para todos los recorridos.
struct Candidates {
    mode: Search,
    hits: Vec<Hit>,
}

impl Candidates {
    fn new(mode: Search) -> Self {
        Self {
            mode,
            hits: Vec::new(),
        }
    }

    fn radius(&self) -> usize {
        match self.mode {
            Search::Radius(r) => r,
            Search::Nearest(k) if self.hits.len() == k.get() => self.hits[0].distance,
            Search::Nearest(_) => usize::MAX,
        }
    }

    fn offer(&mut self, hit: Hit) {
        let hits = &mut self.hits;
        match self.mode {
            Search::Radius(radius) if hit.distance > radius => return,
            Search::Nearest(k) if hits.len() == k.get() => {
                if hit < hits[0] {
                    hits[0] = hit;
                    sift_down(hits);
                }
                return;
            }
            _ => {}
        }
        hits.push(hit);
        let mut child = hits.len() - 1;
        while child > 0 {
            let parent = (child - 1) / 2;
            if hits[parent] >= hits[child] {
                break;
            }
            hits.swap(parent, child);
            child = parent;
        }
    }

    fn finish(self, evaluations: usize) -> Results {
        let mut hits = self.hits;
        // Extraer máximos al final del arreglo da orden ascendente.
        for end in (1..hits.len()).rev() {
            hits.swap(0, end);
            sift_down(&mut hits[..end]);
        }
        Results { hits, evaluations }
    }
}

fn sift_down(heap: &mut [Hit]) {
    let mut root = 0;
    while root < heap.len() / 2 {
        let left = root * 2 + 1;
        let right = left + 1;
        let larger = if right < heap.len() && heap[right] > heap[left] {
            right
        } else {
            left
        };
        if heap[root] >= heap[larger] {
            break;
        }
        heap.swap(root, larger);
        root = larger;
    }
}

// Ramas por visitar. Con radio fijo el orden no cambia cuántas se visitan y
// basta una pila. En k-NN conviene seguir siempre la rama de menor cota de todo
// el árbol, porque acerca antes el radio a su valor final. Como las cotas son
// enteras, una cubeta por valor hace de cola de prioridad.
struct Frontier {
    nearest: bool,
    buckets: Vec<Vec<(usize, usize)>>, // (nodo, cota)
    lowest: usize,
}

impl Frontier {
    fn new(mode: Search) -> Self {
        Self {
            nearest: matches!(mode, Search::Nearest(_)),
            buckets: Vec::new(),
            lowest: 0,
        }
    }

    /// La cota de un hijo nunca es menor que la de su padre, así que `lowest` solo crece.
    fn push(&mut self, node: usize, bound: usize) {
        let bucket = if self.nearest { bound } else { 0 };
        if self.buckets.len() <= bucket {
            self.buckets.resize_with(bucket + 1, Vec::new);
        }
        self.buckets[bucket].push((node, bound));
    }

    /// Con radio fijo, deja arriba el hijo de menor cota para que las trazas
    /// empiecen por la rama más cercana. En k-NN ya lo garantizan las cubetas.
    fn raise_best(&mut self, added: usize) {
        if self.nearest || added == 0 {
            return;
        }
        let stack = &mut self.buckets[0];
        let last = stack.len() - 1;
        let first = stack.len() - added;
        let mut best = first;
        for i in first..=last {
            if stack[i].1 < stack[best].1 {
                best = i;
            }
        }
        stack.swap(best, last);
    }

    fn pop(&mut self) -> Option<(usize, usize)> {
        while let Some(bucket) = self.buckets.get_mut(self.lowest) {
            if let Some(next) = bucket.pop() {
                return Some(next);
            }
            self.lowest += 1;
        }
        None
    }
}

// Cada arista se etiqueta con la distancia de todos sus descendientes al pivote.
// Entre cotas iguales se visita primero lo último que se apiló.
fn queue_children(
    pending: &mut Frontier,
    children: &[(usize, usize)],
    lower: usize,
    d: usize,
    radius: usize,
    mut prune: impl FnMut(usize, usize),
) -> usize {
    let mut pruned = 0;
    for &(edge, child) in children {
        let bound = lower.max(d.abs_diff(edge));
        if bound <= radius {
            pending.push(child, bound);
        } else {
            prune(child, bound);
            pruned += 1;
        }
    }
    pending.raise_best(children.len() - pruned);
    pruned
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bounded_distance_matches_the_full_one_for_every_limit() {
        // Todas las cadenas de hasta cinco letras sobre dos símbolos, más pares largos.
        let mut words = vec![Vec::new()];
        for len in 1..=5 {
            for bits in 0..(1 << len) {
                words.push(
                    (0..len)
                        .map(|i| if bits & (1 << i) == 0 { 'a' } else { 'ñ' })
                        .collect(),
                );
            }
        }
        let long = [
            "recuperación",
            "recreación",
            "operaciones",
            "paralelepípedo",
        ];
        words.extend(long.iter().map(|w| w.chars().collect::<Vec<_>>()));
        let (mut full, mut banded) = (Vec::new(), Vec::new());
        for a in &words {
            for b in &words {
                let d = distance(a, b, &mut full);
                for limit in (0..=16).chain([usize::MAX]) {
                    let expected = (d <= limit).then_some(d);
                    assert_eq!(distance_within(a, b, limit, &mut banded), expected);
                }
            }
        }
    }
}
