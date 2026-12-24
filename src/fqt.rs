//! Árboles de consultas fijas por capacidad (FQT) o altura (FHFQT). Cada nivel comparte un único pivote.
//! Los objetos, incluidos los pivotes, se recuperan solo desde las hojas.
use super::{Candidates, Dictionary, Frontier, Hit, Results, Search, distance, queue_children};
use crate::trace::{Action, NodeView, Step, capture};
use std::collections::HashMap;
use std::mem::size_of;
use std::num::NonZeroUsize;

struct Group {
    first: usize,
    duplicates: Vec<usize>,
    pivot_level: Option<usize>,
}

enum Node {
    Leaf(Vec<usize>),
    Split {
        level: usize,
        children: Vec<(usize, usize)>,
    },
}

#[derive(Clone, Copy)]
enum Stop {
    Capacity(NonZeroUsize),
    Height(usize),
}

pub struct FqTree<'a> {
    dictionary: &'a Dictionary,
    groups: Vec<Group>,
    nodes: Vec<Node>,
    pivots: Vec<usize>,
    build_evaluations: usize,
}

#[derive(Debug)]
pub struct FqResults {
    pub results: Results,
    pub pruned_branches: usize,
    pub pivot_evaluations: usize,
    /// Nodos internos que usaron una distancia ya calculada en el mismo nivel.
    pub pivot_reuses: usize,
    pub leaf_evaluations: usize,
    /// Grupos que también eran pivotes y no necesitaron otra evaluación.
    pub leaf_reuses: usize,
}

impl<'a> FqTree<'a> {
    /// La capacidad cuenta cadenas distintas. El orden de los grupos sigue al archivo.
    pub fn new(dictionary: &'a Dictionary, capacity: NonZeroUsize) -> Self {
        let mut tree = Self::grouped(dictionary);
        tree.build(Stop::Capacity(capacity));
        tree
    }

    /// FHFQT con un pivote distinto por nivel, incluso para ramas de un solo objeto.
    /// La altura cero deja todos los grupos en la raíz. El índice vacío no tiene niveles.
    pub fn fixed_height(dictionary: &'a Dictionary, height: usize) -> Result<Self, &'static str> {
        let mut tree = Self::grouped(dictionary);
        if !tree.groups.is_empty() && height > tree.groups.len() {
            return Err("La altura del FHFQT supera el número de cadenas distintas.");
        }
        tree.build(Stop::Height(height));
        Ok(tree)
    }

    fn grouped(dictionary: &'a Dictionary) -> Self {
        let mut groups: Vec<Group> = Vec::new();
        let mut seen: HashMap<&[char], usize> = HashMap::new();
        for (index, word) in dictionary.words.iter().enumerate() {
            if let Some(&group) = seen.get(word.as_slice()) {
                groups[group].duplicates.push(index);
            } else {
                seen.insert(word, groups.len());
                groups.push(Group {
                    first: index,
                    duplicates: Vec::new(),
                    pivot_level: None,
                });
            }
        }
        drop(seen);
        Self {
            dictionary,
            groups,
            nodes: Vec::new(),
            pivots: Vec::new(),
            build_evaluations: 0,
        }
    }

    fn build(&mut self, stop: Stop) {
        if self.groups.is_empty() {
            return;
        }
        // Los grupos se mantienen en las hojas mientras esperan su partición.
        self.nodes
            .push(Node::Leaf((0..self.groups.len()).collect()));
        if matches!(stop, Stop::Height(0)) {
            return;
        }
        let mut active = vec![0];
        let mut row = Vec::new();
        while !active.is_empty() {
            let level = self.pivots.len();
            let mut largest = match stop {
                Stop::Height(_) => 0,
                Stop::Capacity(capacity) => capacity.get(),
            };
            // Cada pivote anterior quedó aislado en su arista cero. Al prolongar
            // ramas unitarias, omitirlo para elegir un pivote nuevo en cada nivel.
            let mut pivot = None;
            for &index in &active {
                if let Node::Leaf(ids) = &self.nodes[index] {
                    if ids.len() > largest && self.groups[ids[0]].pivot_level.is_none() {
                        largest = ids.len();
                        pivot = Some(ids[0]);
                    }
                }
            }
            let Some(pivot) = pivot else { break };
            self.pivots.push(pivot);
            self.groups[pivot].pivot_level = Some(level);
            let words = &self.dictionary.words;
            let p = &words[self.groups[pivot].first];
            let mut next = Vec::new();
            for index in active {
                let Node::Leaf(ids) = &mut self.nodes[index] else {
                    unreachable!()
                };
                let mut bins: Vec<(usize, Vec<usize>)> = Vec::new();
                for id in std::mem::take(ids) {
                    let edge = distance(p, &words[self.groups[id].first], &mut row);
                    self.build_evaluations += 1;
                    if let Some((_, bin)) = bins.iter_mut().find(|(e, _)| *e == edge) {
                        bin.push(id);
                    } else {
                        bins.push((edge, vec![id]));
                    }
                }
                let mut children = Vec::with_capacity(bins.len());
                for (edge, ids) in bins {
                    let child = self.nodes.len();
                    let expand = match stop {
                        Stop::Height(h) => level + 1 < h,
                        Stop::Capacity(capacity) => ids.len() > capacity.get(),
                    };
                    if expand {
                        next.push(child);
                    }
                    children.push((edge, child));
                    self.nodes.push(Node::Leaf(ids));
                }
                self.nodes[index] = Node::Split { level, children };
            }
            active = next;
        }
    }

    /// La caché vive solo durante esta consulta. Se llena al llegar por primera
    /// vez a cada nivel, incluso cuando el recorrido visita varias ramas.
    pub fn search(&self, query: &str, mode: Search) -> FqResults {
        self.run(query, mode, |_, _, _, _, _| {})
    }

    /// Estructura del índice con identificadores de línea basados en uno.
    pub fn layout(&self) -> Vec<NodeView> {
        self.nodes
            .iter()
            .map(|node| match node {
                Node::Split { level, children } => NodeView {
                    pivot: Some(self.groups[self.pivots[*level]].first + 1),
                    records: Vec::new(),
                    children: children.clone(),
                },
                Node::Leaf(ids) => NodeView {
                    pivot: None,
                    records: ids
                        .iter()
                        .flat_map(|&id| {
                            let g = &self.groups[id];
                            std::iter::once(&g.first)
                                .chain(&g.duplicates)
                                .map(|i| i + 1)
                        })
                        .collect(),
                    children: Vec::new(),
                },
            })
            .collect()
    }

    /// La traza copia candidatos en cada paso. Reservar para ejemplos pequeños.
    pub fn trace(&self, query: &str, mode: Search) -> (FqResults, Vec<Step>) {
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
    ) -> FqResults {
        let query: Vec<_> = query.chars().collect();
        let mut candidates = Candidates::new(mode);
        let mut cache = Vec::new();
        let mut row = Vec::new();
        let mut pending = Frontier::new(mode);
        let (mut pruned_branches, mut pivot_reuses) = (0, 0);
        let (mut leaf_evaluations, mut leaf_reuses) = (0, 0);
        if !self.nodes.is_empty() {
            pending.push(0, 0);
        }
        while let Some((index, lower)) = pending.pop() {
            if lower > candidates.radius() {
                observe(index, Action::Prune, 0, lower, &candidates);
                pruned_branches += 1;
                continue;
            }
            match &self.nodes[index] {
                Node::Split { level, children } => {
                    let cached = *level < cache.len();
                    let d = if let Some(&d) = cache.get(*level) {
                        pivot_reuses += 1;
                        d
                    } else {
                        debug_assert_eq!(*level, cache.len());
                        let pivot = &self.groups[self.pivots[*level]];
                        let d = distance(&query, &self.dictionary.words[pivot.first], &mut row);
                        cache.push(d);
                        d
                    };
                    let action = if cached {
                        Action::CachedPivot
                    } else {
                        Action::Pivot
                    };
                    observe(
                        index,
                        action,
                        self.groups[self.pivots[*level]].first + 1,
                        d,
                        &candidates,
                    );
                    pruned_branches += queue_children(
                        &mut pending,
                        children,
                        lower,
                        d,
                        candidates.radius(),
                        |child, bound| observe(child, Action::Prune, 0, bound, &candidates),
                    );
                }
                Node::Leaf(ids) => {
                    for &id in ids {
                        let group = &self.groups[id];
                        let d = if let Some(level) = group.pivot_level {
                            // Para llegar a esta hoja ya se atravesó el nivel del pivote.
                            leaf_reuses += 1;
                            cache[level]
                        } else {
                            leaf_evaluations += 1;
                            distance(&query, &self.dictionary.words[group.first], &mut row)
                        };
                        if d <= candidates.radius() {
                            for &record in std::iter::once(&group.first).chain(&group.duplicates) {
                                candidates.offer(Hit {
                                    distance: d,
                                    id: record + 1,
                                });
                            }
                        }
                        let action = if group.pivot_level.is_some() {
                            Action::CachedLeaf
                        } else {
                            Action::Leaf
                        };
                        observe(index, action, group.first + 1, d, &candidates);
                    }
                }
            }
        }
        FqResults {
            results: candidates.finish(cache.len() + leaf_evaluations),
            pruned_branches,
            pivot_evaluations: cache.len(),
            pivot_reuses,
            leaf_evaluations,
            leaf_reuses,
        }
    }

    pub fn level_count(&self) -> usize {
        self.pivots.len()
    }
    pub fn node_count(&self) -> usize {
        self.nodes.len()
    }
    pub fn build_evaluations(&self) -> usize {
        self.build_evaluations
    }

    /// Capacidad de los vectores persistentes, sin diccionario, pila ni caché.
    pub fn allocated_bytes(&self) -> usize {
        self.nodes.capacity() * size_of::<Node>()
            + self.pivots.capacity() * size_of::<usize>()
            + self.groups.capacity() * size_of::<Group>()
            + self
                .groups
                .iter()
                .map(|g| g.duplicates.capacity() * size_of::<usize>())
                .sum::<usize>()
            + self
                .nodes
                .iter()
                .map(|node| match node {
                    Node::Leaf(ids) => ids.capacity() * size_of::<usize>(),
                    Node::Split { children, .. } => {
                        children.capacity() * size_of::<(usize, usize)>()
                    }
                })
                .sum::<usize>()
    }
}
