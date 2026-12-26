//! Árbol de Burkhard y Keller sobre Levenshtein. Los nodos usan índices
//! en un vector para evitar recursión incluso en árboles degenerados.
use super::{Candidates, Dictionary, Frontier, Hit, Results, Search};
use super::{distance, distance_within, queue_children};
use crate::trace::{Action, NodeView, Step, capture};
use std::mem::size_of;
use std::ops::Range;

/// Nodo provisional. Crece durante la inserción y se descarta al compactar.
struct Draft {
    pivot: usize, // índice interno basado en cero
    duplicates: Vec<usize>,
    children: Vec<(usize, usize)>, // (distancia al pivote, nodo hijo)
}

impl Draft {
    fn new(pivot: usize) -> Self {
        Self {
            pivot,
            duplicates: Vec::new(),
            children: Vec::new(),
        }
    }
}

/// Inicio de cada tramo en los vectores compartidos. Termina donde empieza
/// el del nodo siguiente. Un centinela cierra el último.
#[derive(Default)]
struct Node {
    text: usize,
    records: usize,
    children: usize,
}

/// Los nodos se guardan en preorden y con una copia contigua de sus palabras.
/// Así una consulta avanza por memoria cercana en vez de saltar en cada visita.
pub struct BkTree {
    nodes: Vec<Node>,
    text: Vec<char>,
    records: Vec<usize>, // el pivote encabeza su tramo, seguido de los duplicados
    children: Vec<(usize, usize)>, // (distancia al pivote, nodo hijo)
    build_evaluations: usize,
}

#[derive(Debug)]
pub struct BkResults {
    pub results: Results,
    /// Número de subárboles descartados, sin contar de nuevo sus descendientes.
    pub pruned_branches: usize,
}

impl BkTree {
    /// Inserta en orden de línea y luego compacta. El índice conserva su propia
    /// copia de las palabras.
    pub fn new(dictionary: &Dictionary) -> Self {
        let words = &dictionary.words;
        let mut drafts = Vec::new();
        let mut build_evaluations = 0;
        let mut row = Vec::new();
        for index in 0..words.len() {
            build_evaluations += insert(&mut drafts, words, index, &mut row);
        }
        Self::compact(drafts, words, build_evaluations)
    }

    /// Renumera en preorden sin cambiar las aristas ni el orden entre hermanos,
    /// del que dependen el recorrido y sus conteos.
    fn compact(mut drafts: Vec<Draft>, words: &[Vec<char>], build_evaluations: usize) -> Self {
        let mut tree = Self {
            nodes: Vec::with_capacity(drafts.len() + 1),
            text: Vec::with_capacity(drafts.iter().map(|n| words[n.pivot].len()).sum()),
            records: Vec::with_capacity(words.len()),
            children: Vec::with_capacity(drafts.len().saturating_sub(1)),
            build_evaluations,
        };
        // Cada pendiente recuerda qué arista debe apuntar a su nueva posición.
        let mut pending = Vec::new();
        if !drafts.is_empty() {
            pending.push((0, None));
        }
        while let Some((old, edge)) = pending.pop() {
            if let Some(edge) = edge {
                let edge: &mut (usize, usize) = &mut tree.children[edge];
                edge.1 = tree.nodes.len();
            }
            let draft = std::mem::replace(&mut drafts[old], Draft::new(0));
            tree.nodes.push(tree.end());
            tree.text.extend(&words[draft.pivot]);
            tree.records.push(draft.pivot);
            tree.records.extend(draft.duplicates);
            let first = tree.children.len();
            tree.children.extend(&draft.children);
            for (i, &(_, child)) in draft.children.iter().enumerate().rev() {
                pending.push((child, Some(first + i)));
            }
        }
        tree.nodes.push(tree.end());
        tree
    }

    fn end(&self) -> Node {
        Node {
            text: self.text.len(),
            records: self.records.len(),
            children: self.children.len(),
        }
    }

    fn span(&self, index: usize, field: impl Fn(&Node) -> usize) -> Range<usize> {
        field(&self.nodes[index])..field(&self.nodes[index + 1])
    }

    fn records(&self, index: usize) -> &[usize] {
        &self.records[self.span(index, |n| n.records)]
    }

    fn children(&self, index: usize) -> &[(usize, usize)] {
        &self.children[self.span(index, |n| n.children)]
    }

    /// Una evaluación por nodo visitado, aunque incluya varios registros.
    pub fn search(&self, query: &str, mode: Search) -> BkResults {
        self.run(query, mode, false, |_, _, _, _| {})
    }

    /// Estructura del índice con identificadores de línea basados en uno.
    pub fn layout(&self) -> Vec<NodeView> {
        (0..self.node_count())
            .map(|index| {
                let records = self.records(index);
                NodeView {
                    pivot: Some(records[0] + 1),
                    records: records.iter().map(|i| i + 1).collect(),
                    children: self.children(index).to_vec(),
                }
            })
            .collect()
    }

    /// La traza copia candidatos en cada paso. Reservar para ejemplos pequeños.
    pub fn trace(&self, query: &str, mode: Search) -> (BkResults, Vec<Step>) {
        let mut steps = Vec::new();
        let result = self.run(query, mode, true, |node, action, value, state| {
            let id = match action {
                Action::Bkt => self.records(node)[0] + 1,
                _ => 0,
            };
            capture(&mut steps, node, action, id, value, state);
        });
        (result, steps)
    }

    fn run(
        &self,
        query: &str,
        mode: Search,
        exact: bool, // la traza muestra siempre la distancia real
        mut observe: impl FnMut(usize, Action, usize, &Candidates),
    ) -> BkResults {
        let query: Vec<_> = query.chars().collect();
        let mut row = Vec::new();
        let mut candidates = Candidates::new(mode);
        let mut evaluations = 0;
        let mut pruned_branches = 0;
        let mut pending = Frontier::new(mode);
        if self.node_count() > 0 {
            pending.push(0, 0);
        }
        while let Some((index, lower)) = pending.pop() {
            // El radio k-NN puede haber disminuido desde que se apiló esta rama.
            if lower > candidates.radius() {
                observe(index, Action::Prune, lower, &candidates);
                pruned_branches += 1;
                continue;
            }
            let word = &self.text[self.span(index, |n| n.text)];
            let children = self.children(index);
            // Más allá de la arista mayor más el radio no hay coincidencia ni
            // hijo que visitar. En una hoja basta el radio.
            let limit = if exact {
                usize::MAX
            } else {
                let widest = children.iter().map(|&(edge, _)| edge).max().unwrap_or(0);
                candidates.radius().saturating_add(widest)
            };
            evaluations += 1;
            let Some(d) = distance_within(&query, word, limit, &mut row) else {
                pruned_branches += children.len();
                continue;
            };
            if d <= candidates.radius() {
                for &record in self.records(index) {
                    candidates.offer(Hit {
                        distance: d,
                        id: record + 1,
                    });
                }
            }

            observe(index, Action::Bkt, d, &candidates);
            pruned_branches += queue_children(
                &mut pending,
                children,
                lower,
                d,
                candidates.radius(),
                |child, bound| observe(child, Action::Prune, bound, &candidates),
            );
        }
        BkResults {
            results: candidates.finish(evaluations),
            pruned_branches,
        }
    }

    pub fn node_count(&self) -> usize {
        self.nodes.len() - 1 // sin el centinela
    }

    pub fn build_evaluations(&self) -> usize {
        self.build_evaluations
    }

    /// Capacidad reservada por los vectores del índice, incluida su copia de las
    /// palabras. Excluye el diccionario.
    pub fn allocated_bytes(&self) -> usize {
        self.nodes.capacity() * size_of::<Node>()
            + self.text.capacity() * size_of::<char>()
            + self.records.capacity() * size_of::<usize>()
            + self.children.capacity() * size_of::<(usize, usize)>()
    }
}

/// Devuelve cuántas distancias costó ubicar el registro.
fn insert(
    nodes: &mut Vec<Draft>,
    words: &[Vec<char>],
    index: usize,
    row: &mut Vec<usize>,
) -> usize {
    if nodes.is_empty() {
        nodes.push(Draft::new(index));
        return 0;
    }
    let mut current = 0;
    let mut evaluations = 0;
    loop {
        let node = &nodes[current];
        let edge = distance(&words[index], &words[node.pivot], row);
        evaluations += 1;
        if edge == 0 {
            nodes[current].duplicates.push(index);
            return evaluations;
        }
        if let Some(&(_, child)) = node.children.iter().find(|&&(d, _)| d == edge) {
            current = child;
        } else {
            let child = nodes.len();
            nodes.push(Draft::new(index));
            nodes[current].children.push((edge, child));
            return evaluations;
        }
    }
}
