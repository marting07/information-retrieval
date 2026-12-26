//! Arreglo de consultas fijas (FQA). Es el FHFQT sin nodos: cada línea se
//! describe por sus distancias a H pivotes y las filas se guardan ordenadas.
//! Un subárbol es un tramo contiguo que se localiza con búsqueda binaria.
use super::{Candidates, Dictionary, Frontier, Hit, Results, Search, distance, distance_within};
use std::collections::HashSet;
use std::mem::size_of;

/// Con pocas filas sale más barato revisarlas que seguir partiendo el tramo.
const SHORT: usize = 32;

pub struct FqArray {
    height: usize,
    pivots: Vec<Vec<char>>,
    /// Una fila de H distancias por línea, en orden lexicográfico. Las mayores
    /// que 255 se recortan. Recortar ambos lados conserva la cota inferior.
    rows: Vec<u8>,
    records: Vec<usize>,
    text: Vec<char>, // palabras en el orden de las filas
    ends: Vec<usize>,
    build_evaluations: usize,
}

#[derive(Debug)]
pub struct FqaResults {
    pub results: Results,
    /// Líneas cuya distancia real se calculó, sin contar los pivotes.
    pub candidates: usize,
}

struct Span {
    start: usize,
    end: usize,
    level: usize,
}

fn clamp(distance: usize) -> u8 {
    distance.min(usize::from(u8::MAX)) as u8
}

impl FqArray {
    /// Usa como pivotes las primeras H cadenas distintas.
    pub fn new(dictionary: &Dictionary, height: usize) -> Result<Self, &'static str> {
        let words = &dictionary.words;
        let mut seen = HashSet::new();
        let pivots: Vec<_> = words
            .iter()
            .filter(|word| seen.len() < height && seen.insert(word.as_slice()))
            .cloned()
            .collect();
        if !words.is_empty() && pivots.len() < height {
            return Err("La altura del FQA supera el número de cadenas distintas.");
        }
        let height = pivots.len();
        let mut row = Vec::new();
        let mut unsorted = Vec::with_capacity(words.len() * height);
        for word in words {
            unsorted.extend(pivots.iter().map(|p| clamp(distance(p, word, &mut row))));
        }
        let records = sorted_records(&unsorted, words.len(), height);
        let mut index = Self {
            height,
            pivots,
            rows: Vec::with_capacity(unsorted.len()),
            text: Vec::with_capacity(words.iter().map(Vec::len).sum()),
            ends: Vec::with_capacity(words.len()),
            build_evaluations: unsorted.len(),
            records,
        };
        for &id in &index.records {
            index.rows.extend(&unsorted[id * height..(id + 1) * height]);
            index.text.extend(&words[id]);
            index.ends.push(index.text.len());
        }
        Ok(index)
    }

    pub fn search(&self, query: &str, mode: Search) -> FqaResults {
        let query: Vec<_> = query.chars().collect();
        let mut row = Vec::new();
        let mut candidates = Candidates::new(mode);
        if self.records.is_empty() {
            return FqaResults {
                results: candidates.finish(0),
                candidates: 0,
            };
        }
        let signature: Vec<u8> = self
            .pivots
            .iter()
            .map(|p| clamp(distance(&query, p, &mut row)))
            .collect();
        let mut verified = 0;
        let mut spans = vec![Span {
            start: 0,
            end: self.records.len(),
            level: 0,
        }];
        let mut pending = Frontier::new(mode);
        pending.push(0, 0);
        while let Some((index, lower)) = pending.pop() {
            if lower > candidates.radius() {
                // En k-NN las demás cotas son iguales o mayores.
                // Con radio fijo ningún tramo llega aquí.
                break;
            }
            let Span { start, end, level } = spans[index];
            if level == self.height || end - start <= SHORT {
                for i in start..end {
                    let radius = candidates.radius();
                    let row_start = i * self.height;
                    let rest = &self.rows[row_start + level..row_start + self.height];
                    let mut pairs = rest.iter().zip(&signature[level..]);
                    if pairs.any(|(a, b)| usize::from(a.abs_diff(*b)) > radius) {
                        continue;
                    }
                    let from = if i == 0 { 0 } else { self.ends[i - 1] };
                    let word = &self.text[from..self.ends[i]];
                    verified += 1;
                    if let Some(distance) = distance_within(&query, word, radius, &mut row) {
                        candidates.offer(Hit {
                            distance,
                            id: self.records[i] + 1,
                        });
                    }
                }
                continue;
            }
            // Saltar de un valor al siguiente equivale a recorrer las aristas.
            let radius = candidates.radius();
            let center = usize::from(signature[level]);
            let mut from = self.first_at_least(start, end, level, center.saturating_sub(radius));
            while from < end {
                let value = usize::from(self.rows[from * self.height + level]);
                let bound = lower.max(center.abs_diff(value));
                if bound > radius {
                    break;
                }
                let to = self.first_at_least(from, end, level, value + 1);
                pending.push(spans.len(), bound);
                spans.push(Span {
                    start: from,
                    end: to,
                    level: level + 1,
                });
                from = to;
            }
        }
        FqaResults {
            results: candidates.finish(self.height + verified),
            candidates: verified,
        }
    }

    /// Dentro del tramo la columna está ordenada porque coincide todo lo anterior.
    fn first_at_least(&self, start: usize, end: usize, level: usize, value: usize) -> usize {
        let (mut low, mut high) = (start, end);
        while low < high {
            let middle = low + (high - low) / 2;
            if usize::from(self.rows[middle * self.height + level]) < value {
                low = middle + 1;
            } else {
                high = middle;
            }
        }
        low
    }

    pub fn level_count(&self) -> usize {
        self.height
    }

    pub fn build_evaluations(&self) -> usize {
        self.build_evaluations
    }

    /// Capacidad de los vectores persistentes, incluida la copia de las palabras.
    pub fn allocated_bytes(&self) -> usize {
        self.rows.capacity()
            + (self.records.capacity() + self.ends.capacity()) * size_of::<usize>()
            + self.text.capacity() * size_of::<char>()
            + self.pivots.capacity() * size_of::<Vec<char>>()
            + self
                .pivots
                .iter()
                .map(|p| p.capacity() * size_of::<char>())
                .sum::<usize>()
    }
}

/// Ordenación por residuos: una pasada estable de conteo por columna, de la última
/// a la primera. Las filas iguales conservan el orden de línea.
fn sorted_records(rows: &[u8], count: usize, height: usize) -> Vec<usize> {
    let mut order: Vec<_> = (0..count).collect();
    let mut next = vec![0; count];
    for level in (0..height).rev() {
        let mut starts = [0; 257];
        for i in 0..count {
            starts[usize::from(rows[i * height + level]) + 1] += 1;
        }
        for value in 0..256 {
            starts[value + 1] += starts[value];
        }
        for &id in &order {
            let slot = &mut starts[usize::from(rows[id * height + level])];
            next[*slot] = id;
            *slot += 1;
        }
        std::mem::swap(&mut order, &mut next);
    }
    order
}
