//! Árboles de consultas fijas por capacidad (FQT) o altura (FHFQT). Cada nivel comparte un único pivote.
//! Los objetos, incluidos los pivotes, se recuperan solo desde las hojas.
use super::{Candidates, Dictionary, Frontier, Hit, Results, Search};
use super::{distance, distance_within, queue_children};
use crate::trace::{Action, NodeView, Step, capture};
use std::collections::HashMap;
use std::mem::size_of;
use std::num::NonZeroUsize;
use std::ops::Range;

/// Nodo provisional. Abarca un tramo de grupos que se reordena al partirlo.
struct Draft {
    groups: Range<usize>,
    level: usize,
    children: Vec<(usize, usize)>, // (distancia al pivote, nodo hijo). Vacío en las hojas
}

impl Draft {
    fn leaf(groups: Range<usize>) -> Self {
        Self {
            groups,
            level: 0,
            children: Vec::new(),
        }
    }
}

/// Inicio de sus tramos en los vectores compartidos. Terminan donde empiezan los
/// del nodo siguiente. Un centinela cierra el último. Solo las hojas tienen grupos.
struct Node {
    children: usize,
    groups: usize,
    level: usize, // solo tiene sentido en los nodos internos
}

/// Cadena distinta con todas sus líneas. Sus tramos terminan donde empiezan los
/// del grupo siguiente.
struct Group {
    text: usize,
    records: usize,
    pivot_level: Option<usize>,
}

#[derive(Clone, Copy)]
enum Stop {
    Capacity(NonZeroUsize),
    Height(usize),
}

/// Los nodos se guardan en preorden y las hojas con una copia contigua de sus
/// palabras. Así revisar una hoja lee memoria seguida en vez de saltar.
pub struct FqTree {
    nodes: Vec<Node>,
    children: Vec<(usize, usize)>, // (distancia al pivote, nodo hijo)
    groups: Vec<Group>,
    text: Vec<char>,
    records: Vec<usize>, // la primera aparición encabeza su tramo
    pivots: Vec<usize>,  // grupo elegido en cada nivel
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

impl FqTree {
    /// La capacidad cuenta cadenas distintas. El orden de los grupos sigue al archivo.
    pub fn new(dictionary: &Dictionary, capacity: NonZeroUsize) -> Self {
        Self::build(dictionary, &grouped(dictionary), Stop::Capacity(capacity))
    }

    /// FHFQT con un pivote distinto por nivel, incluso para ramas de un solo objeto.
    /// La altura cero deja todos los grupos en la raíz. El índice vacío no tiene niveles.
    pub fn fixed_height(dictionary: &Dictionary, height: usize) -> Result<Self, &'static str> {
        let lines = grouped(dictionary);
        if !lines.is_empty() && height > lines.len() {
            return Err("La altura del FHFQT supera el número de cadenas distintas.");
        }
        Ok(Self::build(dictionary, &lines, Stop::Height(height)))
    }

    fn build(dictionary: &Dictionary, lines: &[Vec<usize>], stop: Stop) -> Self {
        let word = |id: usize| dictionary.words[lines[id][0]].as_slice();
        let mut order: Vec<_> = (0..lines.len()).collect();
        let mut drafts = Vec::new();
        let mut active = Vec::new();
        if !lines.is_empty() {
            drafts.push(Draft::leaf(0..lines.len()));
            if !matches!(stop, Stop::Height(0)) {
                active.push(0);
            }
        }
        let mut pivots = Vec::new();
        let mut pivot_levels = vec![None; lines.len()];
        // Grupos que siguen en alguna rama activa, en el orden del archivo.
        let mut remaining = order.clone();
        let mut edges = vec![0; lines.len()];
        let mut settled = vec![false; lines.len()];
        let mut build_evaluations = 0;
        let mut row = Vec::new();
        let mut moved = Vec::new();
        while !active.is_empty() {
            let level = pivots.len();
            let mut largest = match stop {
                Stop::Height(_) => 0,
                Stop::Capacity(capacity) => capacity.get(),
            };
            // Cada pivote anterior quedó aislado en su arista cero. Al prolongar
            // ramas unitarias, omitirlo para elegir un pivote nuevo en cada nivel.
            let mut pivot = None;
            for &index in &active {
                let draft: &Draft = &drafts[index];
                let first = order[draft.groups.start];
                if draft.groups.len() > largest && pivot_levels[first].is_none() {
                    largest = draft.groups.len();
                    pivot = Some(first);
                }
            }
            let Some(pivot) = pivot else { break };
            pivots.push(pivot);
            pivot_levels[pivot] = Some(level);
            // El orden del archivo recorre las palabras en memoria contigua.
            for &id in &remaining {
                edges[id] = distance(word(pivot), word(id), &mut row);
            }
            build_evaluations += remaining.len();
            let mut next = Vec::new();
            for index in active {
                let groups = drafts[index].groups.clone();
                let ids = &mut order[groups.clone()];
                let mut children = Vec::new();
                for (edge, size) in partition(ids, &edges, &mut moved) {
                    let start = children
                        .last()
                        .map_or(groups.start, |&(_, child): &(usize, usize)| {
                            drafts[child].groups.end
                        });
                    let child = drafts.len();
                    let expand = match stop {
                        Stop::Height(h) => level + 1 < h,
                        Stop::Capacity(capacity) => size > capacity.get(),
                    };
                    if expand {
                        next.push(child);
                    } else {
                        for &id in &order[start..start + size] {
                            settled[id] = true;
                        }
                    }
                    children.push((edge, child));
                    drafts.push(Draft::leaf(start..start + size));
                }
                drafts[index].level = level;
                drafts[index].children = children;
            }
            remaining.retain(|&id| !settled[id]);
            active = next;
        }

        // Las particiones ya dejaron los grupos en el orden de las hojas en preorden.
        let mut tree = Self {
            nodes: Vec::with_capacity(drafts.len() + 1),
            children: Vec::with_capacity(drafts.len().saturating_sub(1)),
            groups: Vec::with_capacity(lines.len() + 1),
            text: Vec::with_capacity((0..lines.len()).map(|id| word(id).len()).sum()),
            records: Vec::with_capacity(dictionary.len()),
            pivots,
            build_evaluations,
        };
        for (position, &id) in order.iter().enumerate() {
            tree.close_group(pivot_levels[id]);
            if let Some(level) = pivot_levels[id] {
                tree.pivots[level] = position;
            }
            tree.text.extend(word(id));
            tree.records.extend(&lines[id]);
        }
        tree.close_group(None);
        tree.number(drafts);
        tree
    }

    fn close_group(&mut self, pivot_level: Option<usize>) {
        self.groups.push(Group {
            text: self.text.len(),
            records: self.records.len(),
            pivot_level,
        });
    }

    /// Numera en preorden sin cambiar el orden entre hermanos, del que dependen
    /// el recorrido y sus conteos.
    fn number(&mut self, mut drafts: Vec<Draft>) {
        // Cada pendiente recuerda qué arista debe apuntar a su nueva posición.
        let mut pending = Vec::new();
        if !drafts.is_empty() {
            pending.push((0, None));
        }
        let mut stored = 0; // grupos de las hojas ya numeradas
        while let Some((old, edge)) = pending.pop() {
            if let Some(edge) = edge {
                let edge: &mut (usize, usize) = &mut self.children[edge];
                edge.1 = self.nodes.len();
            }
            let draft = std::mem::replace(&mut drafts[old], Draft::leaf(0..0));
            let first = self.children.len();
            self.nodes.push(Node {
                children: first,
                groups: stored,
                level: draft.level,
            });
            if draft.children.is_empty() {
                stored = draft.groups.end;
            }
            self.children.extend(&draft.children);
            for (i, &(_, child)) in draft.children.iter().enumerate().rev() {
                pending.push((child, Some(first + i)));
            }
        }
        self.nodes.push(Node {
            children: self.children.len(),
            groups: stored,
            level: 0,
        });
    }

    fn children(&self, index: usize) -> &[(usize, usize)] {
        &self.children[self.nodes[index].children..self.nodes[index + 1].children]
    }

    fn leaf(&self, index: usize) -> Range<usize> {
        self.nodes[index].groups..self.nodes[index + 1].groups
    }

    fn word(&self, group: usize) -> &[char] {
        &self.text[self.groups[group].text..self.groups[group + 1].text]
    }

    fn records(&self, group: usize) -> &[usize] {
        &self.records[self.groups[group].records..self.groups[group + 1].records]
    }

    /// La caché vive solo durante esta consulta. Se llena al llegar por primera
    /// vez a cada nivel, incluso cuando el recorrido visita varias ramas.
    pub fn search(&self, query: &str, mode: Search) -> FqResults {
        self.run(query, mode, false, |_, _, _, _, _| {})
    }

    /// Estructura del índice con identificadores de línea basados en uno.
    pub fn layout(&self) -> Vec<NodeView> {
        (0..self.node_count())
            .map(|index| {
                let children = self.children(index).to_vec();
                NodeView {
                    pivot: (!children.is_empty())
                        .then(|| self.records(self.pivots[self.nodes[index].level])[0] + 1),
                    records: self
                        .leaf(index)
                        .flat_map(|group| self.records(group).iter().map(|i| i + 1))
                        .collect(),
                    children,
                }
            })
            .collect()
    }

    /// La traza copia candidatos en cada paso. Reservar para ejemplos pequeños.
    pub fn trace(&self, query: &str, mode: Search) -> (FqResults, Vec<Step>) {
        let mut steps = Vec::new();
        let result = self.run(query, mode, true, |node, action, id, value, state| {
            capture(&mut steps, node, action, id, value, state);
        });
        (result, steps)
    }

    fn run(
        &self,
        query: &str,
        mode: Search,
        exact: bool, // la traza muestra siempre la distancia real
        mut observe: impl FnMut(usize, Action, usize, usize, &Candidates),
    ) -> FqResults {
        let query: Vec<_> = query.chars().collect();
        let mut candidates = Candidates::new(mode);
        let mut cache = Vec::new();
        let mut row = Vec::new();
        let mut pending = Frontier::new(mode);
        let (mut pruned_branches, mut pivot_reuses) = (0, 0);
        let (mut leaf_evaluations, mut leaf_reuses) = (0, 0);
        if self.node_count() > 0 {
            pending.push(0, 0);
        }
        while let Some((index, lower)) = pending.pop() {
            if lower > candidates.radius() {
                observe(index, Action::Prune, 0, lower, &candidates);
                pruned_branches += 1;
                continue;
            }
            let children = self.children(index);
            if children.is_empty() {
                for id in self.leaf(index) {
                    let radius = candidates.radius();
                    // Para llegar a esta hoja ya se atravesó el nivel del pivote.
                    let (d, action) = if let Some(level) = self.groups[id].pivot_level {
                        leaf_reuses += 1;
                        (Some(cache[level]), Action::CachedLeaf)
                    } else {
                        leaf_evaluations += 1;
                        let limit = if exact { usize::MAX } else { radius };
                        let d = distance_within(&query, self.word(id), limit, &mut row);
                        (d, Action::Leaf)
                    };
                    let Some(d) = d else { continue };
                    let records = self.records(id);
                    if d <= radius {
                        for &record in records {
                            candidates.offer(Hit {
                                distance: d,
                                id: record + 1,
                            });
                        }
                    }
                    observe(index, action, records[0] + 1, d, &candidates);
                }
                continue;
            }
            let level = self.nodes[index].level;
            let pivot = self.pivots[level];
            let (d, action) = if let Some(&d) = cache.get(level) {
                pivot_reuses += 1;
                (d, Action::CachedPivot)
            } else {
                debug_assert_eq!(level, cache.len());
                let d = distance(&query, self.word(pivot), &mut row);
                cache.push(d);
                (d, Action::Pivot)
            };
            observe(index, action, self.records(pivot)[0] + 1, d, &candidates);
            pruned_branches += queue_children(
                &mut pending,
                children,
                lower,
                d,
                candidates.radius(),
                |child, bound| observe(child, Action::Prune, 0, bound, &candidates),
            );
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
        self.nodes.len() - 1 // sin el centinela
    }
    pub fn build_evaluations(&self) -> usize {
        self.build_evaluations
    }

    /// Capacidad de los vectores persistentes, incluida la copia de las palabras.
    /// Excluye el diccionario, la pila y la caché.
    pub fn allocated_bytes(&self) -> usize {
        self.nodes.capacity() * size_of::<Node>()
            + self.children.capacity() * size_of::<(usize, usize)>()
            + self.groups.capacity() * size_of::<Group>()
            + self.text.capacity() * size_of::<char>()
            + (self.records.capacity() + self.pivots.capacity()) * size_of::<usize>()
    }
}

/// Líneas de cada cadena distinta, en orden de primera aparición.
fn grouped(dictionary: &Dictionary) -> Vec<Vec<usize>> {
    let mut groups: Vec<Vec<usize>> = Vec::new();
    let mut seen: HashMap<&[char], usize> = HashMap::new();
    for (index, word) in dictionary.words.iter().enumerate() {
        if let Some(&group) = seen.get(word.as_slice()) {
            groups[group].push(index);
        } else {
            seen.insert(word, groups.len());
            groups.push(vec![index]);
        }
    }
    groups
}

/// Junta los grupos con la misma arista sin alterar su orden relativo. Devuelve
/// cada arista con su cantidad, en orden de aparición.
fn partition(ids: &mut [usize], edges: &[usize], moved: &mut Vec<usize>) -> Vec<(usize, usize)> {
    let mut bins: Vec<(usize, usize)> = Vec::new();
    for &id in &*ids {
        if let Some((_, size)) = bins.iter_mut().find(|(edge, _)| *edge == edges[id]) {
            *size += 1;
        } else {
            bins.push((edges[id], 1));
        }
    }
    moved.clear();
    moved.extend_from_slice(ids);
    let mut start = 0;
    let mut slots: Vec<_> = bins
        .iter()
        .map(|&(edge, size)| {
            start += size;
            (edge, start - size)
        })
        .collect();
    for &id in &*moved {
        if let Some((_, slot)) = slots.iter_mut().find(|(edge, _)| *edge == edges[id]) {
            ids[*slot] = id;
            *slot += 1;
        }
    }
    bins
}
