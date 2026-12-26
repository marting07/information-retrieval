//! Permutantes con índice invertido. Cada palabra guarda solo sus K referencias
//! más cercanas y cada referencia, la lista de palabras que la eligieron. La
//! consulta recorre K listas en vez de comparar todas las permutaciones.
use super::{Candidates, Dictionary, Hit, Results, Search, distance_within};
use std::collections::HashSet;
use std::mem::size_of;
use std::num::NonZeroUsize;

pub struct InvertedPermutations {
    references: Vec<Vec<char>>,
    nearest: usize,
    /// La lista de la referencia r es `postings[starts[r]..starts[r + 1]]`.
    starts: Vec<usize>,
    postings: Vec<u32>,
    /// Texto contiguo para verificar sin saltar entre asignaciones.
    text: Vec<char>,
    ends: Vec<usize>,
}

#[derive(Debug)]
pub struct InvertedResults {
    pub results: Results,
    /// Entradas recorridas en las listas.
    pub visited: usize,
    /// Palabras cuya distancia real se calculó.
    pub candidates: usize,
}

/// Las K referencias más cercanas. Los empates se resuelven por orden de selección.
fn closest(
    word: &[char],
    references: &[Vec<char>],
    count: NonZeroUsize,
    row: &mut Vec<usize>,
) -> Vec<Hit> {
    let mut best = Candidates::new(Search::Nearest(count));
    for (id, reference) in references.iter().enumerate() {
        if let Some(distance) = distance_within(word, reference, best.radius(), row) {
            best.offer(Hit { distance, id });
        }
    }
    best.finish(0).hits
}

/// Los `budget` identificadores con más referencias compartidas. A igual cuenta,
/// gana la línea menor. Un histograma evita ordenar todas las palabras.
fn select(shared: &[u8], most: usize, budget: usize) -> Vec<usize> {
    let mut histogram = vec![0; most + 1];
    for &count in shared {
        histogram[usize::from(count)] += 1;
    }
    let mut cut = most;
    let mut above = 0;
    while cut > 0 && above + histogram[cut] < budget {
        above += histogram[cut];
        cut -= 1;
    }
    let mut room = budget.saturating_sub(above);
    let mut chosen = Vec::with_capacity(budget.min(shared.len()));
    let mut tied = Vec::new();
    for (i, &count) in shared.iter().enumerate() {
        let count = usize::from(count);
        if count > cut {
            chosen.push(i);
        } else if count == cut && room > 0 {
            tied.push(i);
            room -= 1;
        }
    }
    // Primero los más prometedores, que reducen antes el radio de k vecinos.
    chosen.append(&mut tied);
    chosen
}

impl InvertedPermutations {
    /// Usa las primeras M cadenas distintas como referencias.
    pub fn new(
        dictionary: &Dictionary,
        count: NonZeroUsize,
        nearest: NonZeroUsize,
    ) -> Result<Self, &'static str> {
        if nearest > count || nearest.get() > 255 {
            return Err("K no puede pasar de M ni de 255 referencias cercanas.");
        }
        let words = &dictionary.words;
        if u32::try_from(words.len()).is_err() {
            return Err("Demasiadas líneas para el índice invertido.");
        }
        let mut seen = HashSet::new();
        let references: Vec<_> = words
            .iter()
            .filter(|word| seen.insert(word.as_slice()))
            .take(count.get())
            .cloned()
            .collect();
        if !words.is_empty() && references.len() != count.get() {
            return Err("Se requieren al menos M cadenas distintas para las referencias.");
        }
        let mut row = Vec::new();
        let mut chosen = Vec::new();
        let mut starts = vec![0; references.len() + 1];
        for word in words {
            for hit in closest(word, &references, nearest, &mut row) {
                chosen.push(hit.id as u32);
                starts[hit.id + 1] += 1;
            }
        }
        for r in 0..references.len() {
            starts[r + 1] += starts[r];
        }
        let mut next = starts.clone();
        let mut postings = vec![0; chosen.len()];
        for (i, &r) in chosen.iter().enumerate() {
            let slot = &mut next[r as usize];
            postings[*slot] = (i / nearest.get()) as u32;
            *slot += 1;
        }
        let mut text = Vec::with_capacity(words.iter().map(Vec::len).sum());
        let mut ends = Vec::with_capacity(words.len());
        for word in words {
            text.extend_from_slice(word);
            ends.push(text.len());
        }
        Ok(Self {
            references,
            nearest: nearest.get(),
            starts,
            postings,
            text,
            ends,
        })
    }

    pub fn reference_count(&self) -> usize {
        self.references.len()
    }

    pub fn build_evaluations(&self) -> usize {
        self.ends.len() * self.references.len()
    }

    pub fn allocated_bytes(&self) -> usize {
        self.postings.capacity() * size_of::<u32>()
            + (self.starts.capacity() + self.ends.capacity()) * size_of::<usize>()
            + self.references.capacity() * size_of::<Vec<char>>()
            + (self.text.capacity() + self.references.iter().map(Vec::capacity).sum::<usize>())
                * size_of::<char>()
    }

    pub fn search(&self, query: &str, mode: Search, budget: NonZeroUsize) -> InvertedResults {
        let query: Vec<_> = query.chars().collect();
        let mut row = Vec::new();
        let mut neighbors = Candidates::new(mode);
        let mut shared = vec![0u8; self.ends.len()];
        let mut visited = 0;
        if let Some(nearest) = NonZeroUsize::new(self.nearest) {
            for hit in closest(&query, &self.references, nearest, &mut row) {
                let list = &self.postings[self.starts[hit.id]..self.starts[hit.id + 1]];
                visited += list.len();
                for &i in list {
                    shared[i as usize] += 1;
                }
            }
        }
        let selected = select(&shared, self.nearest, budget.get());
        for &i in &selected {
            let from = if i == 0 { 0 } else { self.ends[i - 1] };
            let word = &self.text[from..self.ends[i]];
            if let Some(distance) = distance_within(&query, word, neighbors.radius(), &mut row) {
                neighbors.offer(Hit {
                    distance,
                    id: i + 1,
                });
            }
        }
        InvertedResults {
            results: neighbors.finish(self.references.len() + selected.len()),
            visited,
            candidates: selected.len(),
        }
    }
}
