//! Búsqueda por permutaciones. La diferencia de posiciones solo selecciona
//! candidatos. Las distancias de salida siempre son distancias de Levenshtein.
use super::{Candidates, Dictionary, Hit, Results, Search, distance, distance_within};
use crate::trace::{Action, Step, capture};
use std::collections::HashSet;
use std::mem::size_of;
use std::num::NonZeroUsize;

pub struct PermutationIndex<'a> {
    dictionary: &'a Dictionary,
    // Identificadores de línea (desde 1) de las referencias en orden de selección.
    anchors: Vec<usize>,
    // Para cada línea, índice de su referencia o usize::MAX si no es referencia.
    slots: Vec<usize>,
    // Una fila por línea, una columna por referencia. Posiciones desde cero.
    // Un byte por posición mantiene la matriz compacta y admite hasta 256 referencias.
    ranks: Vec<u8>,
}

#[derive(Debug)]
pub struct PermutationResults {
    pub results: Results,
    pub candidates: usize,
    pub reuses: usize,
}

#[derive(Default)]
pub struct PermutationTrace {
    pub steps: Vec<Step>,
    pub query_ranks: Vec<u8>,
    /// Pares (identificador de línea, suma de diferencias de posición al cuadrado).
    pub scores: Vec<(usize, usize)>,
}

// El mismo montículo manual ordena referencias, candidatos y vecinos.
// El id de referencia desempata porque se seleccionan en orden de línea.
fn positions(distances: &[usize], out: &mut [u8]) {
    let mut order = Candidates::new(Search::Radius(usize::MAX));
    for (i, &distance) in distances.iter().enumerate() {
        order.offer(Hit { distance, id: i });
    }
    for (position, hit) in order.finish(0).hits.iter().enumerate() {
        out[hit.id] = position as u8; // A lo sumo 255, new limita P a 256.
    }
}

/// Rho de Spearman sin raíz ni normalización, que no cambian el orden.
fn rho(a: &[u8], b: &[u8]) -> u32 {
    let square = |(x, y): (&u8, &u8)| u32::from(u16::from(x.abs_diff(*y)).pow(2));
    a.iter().zip(b).map(square).sum()
}

/// Índices de los `budget` puntajes menores. A igual puntaje gana la línea menor.
/// Un histograma localiza el corte y solo la cubeta del corte necesita ordenarse.
fn select(scores: &[u32], budget: NonZeroUsize) -> Vec<usize> {
    if budget.get() >= scores.len() {
        return (0..scores.len()).collect();
    }
    let most = scores.iter().copied().max().unwrap_or(0);
    // Como mucho una cubeta por línea, también con diccionarios pequeños.
    let mut shift = 0;
    while (most >> shift) as usize >= scores.len() {
        shift += 1;
    }
    let mut histogram = vec![0usize; (most >> shift) as usize + 1];
    for &score in scores {
        histogram[(score >> shift) as usize] += 1;
    }
    let (mut cut, mut below) = (0, 0);
    while below + histogram[cut] < budget.get() {
        below += histogram[cut];
        cut += 1;
    }
    let room = NonZeroUsize::new(budget.get() - below).expect("el corte deja al menos un lugar");
    let mut chosen = Vec::with_capacity(budget.get());
    let mut tied = Candidates::new(Search::Nearest(room));
    for (id, &score) in scores.iter().enumerate() {
        let bucket = (score >> shift) as usize;
        if bucket < cut {
            chosen.push(id);
        } else if bucket == cut {
            let distance = score as usize;
            tied.offer(Hit { distance, id });
        }
    }
    chosen.extend(tied.finish(0).hits.iter().map(|hit| hit.id));
    chosen
}

impl<'a> PermutationIndex<'a> {
    /// Usa las primeras P cadenas distintas. Cada línea conserva su propia fila.
    pub fn new(dictionary: &'a Dictionary, count: NonZeroUsize) -> Result<Self, &'static str> {
        let words = &dictionary.words;
        if !words.is_empty() && count.get() > 256 {
            return Err("Se admiten hasta 256 permutantes.");
        }
        let mut seen = HashSet::new();
        let mut anchors = Vec::new();
        let mut slots = vec![usize::MAX; words.len()];
        for (i, word) in words.iter().enumerate() {
            if seen.insert(word.as_slice()) {
                slots[i] = anchors.len();
                anchors.push(i + 1);
                if anchors.len() == count.get() {
                    break;
                }
            }
        }
        if !words.is_empty() && anchors.len() != count.get() {
            return Err("Se requieren al menos P cadenas distintas para los permutantes.");
        }
        let p = anchors.len();
        let cells = words
            .len()
            .checked_mul(p)
            .ok_or("Matriz de posiciones demasiado grande.")?;
        let mut ranks = Vec::new();
        ranks
            .try_reserve_exact(cells)
            .map_err(|_| "No hay memoria para la matriz de posiciones.")?;
        ranks.resize(cells, 0);
        let mut row = Vec::new();
        let mut distances = vec![0; p];
        for (i, word) in words.iter().enumerate() {
            for (j, &id) in anchors.iter().enumerate() {
                distances[j] = distance(word, &words[id - 1], &mut row);
            }
            positions(&distances, &mut ranks[i * p..(i + 1) * p]);
        }
        Ok(Self {
            dictionary,
            anchors,
            slots,
            ranks,
        })
    }

    pub fn anchors(&self) -> &[usize] {
        &self.anchors
    }

    pub fn ranks(&self, id: usize) -> Option<&[u8]> {
        let p = self.anchors.len();
        if id == 0 || id > self.slots.len() {
            return None;
        }
        Some(&self.ranks[(id - 1) * p..id * p])
    }

    pub fn build_evaluations(&self) -> usize {
        self.ranks.len()
    }

    pub fn allocated_bytes(&self) -> usize {
        self.ranks.capacity()
            + (self.anchors.capacity() + self.slots.capacity()) * size_of::<usize>()
    }

    pub fn search(&self, query: &str, mode: Search, budget: NonZeroUsize) -> PermutationResults {
        self.run(query, mode, budget, None)
    }

    /// Solo para diccionarios pequeños. Conserva los resultados de cada prefijo.
    pub fn trace(
        &self,
        query: &str,
        mode: Search,
        budget: NonZeroUsize,
    ) -> (PermutationResults, PermutationTrace) {
        let mut trace = PermutationTrace::default();
        let found = self.run(query, mode, budget, Some(&mut trace));
        (found, trace)
    }

    fn run(
        &self,
        query: &str,
        mode: Search,
        budget: NonZeroUsize,
        mut trace: Option<&mut PermutationTrace>,
    ) -> PermutationResults {
        let q: Vec<_> = query.chars().collect();
        let mut row = Vec::new();
        let mut neighbors = Candidates::new(mode);
        let mut distances = Vec::with_capacity(self.anchors.len());
        for &id in &self.anchors {
            let d = distance(&q, &self.dictionary.words[id - 1], &mut row);
            distances.push(d);
            if let Some(t) = &mut trace {
                capture(&mut t.steps, id - 1, Action::Anchor, id, d, &neighbors);
            }
        }
        let mut ranks = vec![0; distances.len()];
        positions(&distances, &mut ranks);
        // Hay una fila de P posiciones por línea. Sin líneas tampoco hay referencias.
        let scores: Vec<_> = self
            .ranks
            .chunks_exact(ranks.len().max(1))
            .map(|row| rho(&ranks, row))
            .collect();
        let mut selected = select(&scores, budget);
        if let Some(t) = &mut trace {
            t.query_ranks = ranks;
            // La respuesta no depende del orden de verificación. El visor muestra el de puntaje.
            selected.sort_unstable_by_key(|&i| (scores[i], i));
            t.scores = selected
                .iter()
                .map(|&i| (i + 1, scores[i] as usize))
                .collect();
            capture(
                &mut t.steps,
                0,
                Action::Rank,
                0,
                self.slots.len(),
                &neighbors,
            );
        }
        let mut reuses = 0;
        for &i in &selected {
            let id = i + 1;
            let (d, action) = if let Some(&d) = distances.get(self.slots[id - 1]) {
                reuses += 1;
                (d, Action::CachedCandidate)
            } else {
                // El visor muestra la distancia exacta de cada candidato.
                let limit = if trace.is_some() {
                    usize::MAX
                } else {
                    neighbors.radius()
                };
                let word = &self.dictionary.words[id - 1];
                let Some(d) = distance_within(&q, word, limit, &mut row) else {
                    continue;
                };
                (d, Action::Verify)
            };
            neighbors.offer(Hit { id, distance: d });
            if let Some(t) = &mut trace {
                capture(&mut t.steps, id - 1, action, id, d, &neighbors);
            }
        }
        PermutationResults {
            results: neighbors.finish(distances.len() + selected.len() - reuses),
            candidates: selected.len(),
            reuses,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{rho, select};
    use std::num::NonZeroUsize;

    #[test]
    fn rho_fits_the_largest_permutation() {
        let up: Vec<_> = (0..=255).collect();
        let down: Vec<_> = (0..=255).rev().collect();
        assert_eq!(rho(&up, &down), 255 * 256 * 257 / 3);
        assert_eq!(rho(&up, &up), 0);
    }

    #[test]
    fn selection_matches_a_full_sort_for_every_budget() {
        // Puntajes repetidos, amplios (cubetas con varios valores) y constantes.
        for (factor, modulus) in [(7, 5), (7919, 5_592_320), (104_729, 1_000), (0, 1)] {
            let scores: Vec<u32> = (0..97).map(|i| i * factor % modulus).collect();
            let mut order: Vec<_> = (0..scores.len()).collect();
            order.sort_by_key(|&i| (scores[i], i));
            for budget in 1..=scores.len() + 2 {
                let mut chosen = select(&scores, NonZeroUsize::new(budget).unwrap());
                chosen.sort_by_key(|&i| (scores[i], i));
                assert_eq!(chosen, order[..budget.min(scores.len())]);
            }
        }
        assert!(select(&[], NonZeroUsize::MIN).is_empty());
    }
}
