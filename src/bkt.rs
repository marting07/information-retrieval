//! Árbol de Burkhard y Keller sobre Levenshtein. Los nodos usan índices
//! en un vector para evitar recursión incluso en árboles degenerados.
use super::{Candidates, Dictionary, Hit, Results, Search, distance};
use std::mem::size_of;

struct Node {
    pivot: usize, // índice interno basado en cero
    duplicates: Vec<usize>,
    children: Vec<(usize, usize)>, // (distancia al pivote, nodo hijo)
}

impl Node {
    fn new(pivot: usize) -> Self {
        Self {
            pivot,
            duplicates: Vec::new(),
            children: Vec::new(),
        }
    }
}

pub struct BkTree<'a> {
    dictionary: &'a Dictionary,
    nodes: Vec<Node>,
    build_evaluations: usize,
}

#[derive(Debug)]
pub struct BkResults {
    pub results: Results,
    /// Número de subárboles descartados, sin contar de nuevo sus descendientes.
    pub pruned_branches: usize,
}

impl<'a> BkTree<'a> {
    /// Inserta en orden de línea. El diccionario permanece inmutable.
    pub fn new(dictionary: &'a Dictionary) -> Self {
        let mut tree = Self {
            dictionary,
            nodes: Vec::new(),
            build_evaluations: 0,
        };
        let mut row = Vec::new();
        for index in 0..dictionary.words.len() {
            tree.insert(index, &mut row);
        }
        tree
    }

    fn insert(&mut self, index: usize, row: &mut Vec<usize>) {
        if self.nodes.is_empty() {
            self.nodes.push(Node::new(index));
            return;
        }
        let words = &self.dictionary.words;
        let mut current = 0;
        loop {
            let node = &self.nodes[current];
            let edge = distance(&words[index], &words[node.pivot], row);
            self.build_evaluations += 1;
            if edge == 0 {
                self.nodes[current].duplicates.push(index);
                return;
            }
            if let Some(&(_, child)) = node.children.iter().find(|&&(d, _)| d == edge) {
                current = child;
            } else {
                let child = self.nodes.len();
                self.nodes.push(Node::new(index));
                self.nodes[current].children.push((edge, child));
                return;
            }
        }
    }

    /// Una evaluación por nodo visitado, aunque incluya varios registros.
    pub fn search(&self, query: &str, mode: Search) -> BkResults {
        let query: Vec<_> = query.chars().collect();
        let mut row = Vec::new();
        let mut candidates = Candidates::new(mode);
        let mut evaluations = 0;
        let mut pruned_branches = 0;
        let mut pending = Vec::new();
        if !self.nodes.is_empty() {
            pending.push((0, 0));
        }
        while let Some((index, lower)) = pending.pop() {
            // El radio k-NN puede haber disminuido desde que se apiló esta rama.
            if lower > candidates.radius() {
                pruned_branches += 1;
                continue;
            }
            let node = &self.nodes[index];
            let d = distance(&query, &self.dictionary.words[node.pivot], &mut row);
            evaluations += 1;
            if d <= candidates.radius() {
                for &record in std::iter::once(&node.pivot).chain(&node.duplicates) {
                    candidates.offer(Hit {
                        distance: d,
                        id: record + 1,
                    });
                }
            }

            // Todo descendiente bajo la arista e dista e del pivote actual.
            // Se explora primero el hijo con menor cota para ajustar pronto el radio.
            let start = pending.len();
            let mut best = start;
            for &(edge, child) in &node.children {
                let bound = lower.max(d.abs_diff(edge));
                if bound > candidates.radius() {
                    pruned_branches += 1;
                    continue;
                }
                pending.push((child, bound));
                if bound < pending[best].1 {
                    best = pending.len() - 1;
                }
            }
            if pending.len() > start {
                let last = pending.len() - 1;
                pending.swap(best, last);
            }
        }
        BkResults {
            results: candidates.finish(evaluations),
            pruned_branches,
        }
    }

    pub fn node_count(&self) -> usize {
        self.nodes.len()
    }

    pub fn build_evaluations(&self) -> usize {
        self.build_evaluations
    }

    /// Capacidad reservada por los vectores del índice. Excluye el diccionario.
    pub fn allocated_bytes(&self) -> usize {
        self.nodes.capacity() * size_of::<Node>()
            + self
                .nodes
                .iter()
                .map(|n| {
                    n.children.capacity() * size_of::<(usize, usize)>()
                        + n.duplicates.capacity() * size_of::<usize>()
                })
                .sum::<usize>()
    }
}
