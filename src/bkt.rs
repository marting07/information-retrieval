//! Árbol de Burkhard y Keller sobre Levenshtein. Los nodos usan índices
//! en un vector para evitar recursión incluso en árboles degenerados.
use super::{Candidates, Dictionary, Hit, Results, Search, distance, queue_children};
use crate::trace::{Action, NodeView, Step, capture};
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
        self.run(query, mode, |_, _, _, _, _| {})
    }

    /// Estructura del índice con identificadores de línea basados en uno.
    pub fn layout(&self) -> Vec<NodeView> {
        self.nodes
            .iter()
            .map(|node| NodeView {
                pivot: Some(node.pivot + 1),
                records: std::iter::once(&node.pivot)
                    .chain(&node.duplicates)
                    .map(|i| i + 1)
                    .collect(),
                children: node.children.clone(),
            })
            .collect()
    }

    /// La traza copia candidatos en cada paso. Reservar para ejemplos pequeños.
    pub fn trace(&self, query: &str, mode: Search) -> (BkResults, Vec<Step>) {
        let mut steps = Vec::new();
        let result = self.run(query, mode, |node, action, id, value, state| {
            capture(&mut steps, node, action, id, value, state);
        });
        (result, steps)
    }

    fn run(
        &self,
        query: &str,
        mode: Search,
        mut observe: impl FnMut(usize, Action, usize, usize, &Candidates),
    ) -> BkResults {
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
                observe(index, Action::Prune, 0, lower, &candidates);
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

            observe(index, Action::Bkt, node.pivot + 1, d, &candidates);
            pruned_branches += queue_children(
                &mut pending,
                &node.children,
                lower,
                d,
                candidates.radius(),
                |child, bound| observe(child, Action::Prune, 0, bound, &candidates),
            );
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
