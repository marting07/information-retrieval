//! Parejas de documentos casi iguales. Cada documento es el conjunto de sus
//! secuencias de W palabras seguidas y se compara con el índice de Jaccard.
use crate::tokenize;
use std::collections::HashMap;
use std::mem::size_of;
use std::num::NonZeroUsize;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct DocumentPair {
    /// Líneas de ambos documentos, desde uno, con `first < second`.
    pub first: usize,
    pub second: usize,
    /// Secuencias en común entre secuencias distintas de ambos.
    pub jaccard: f64,
    /// Las mismas palabras en el mismo orden. No distingue mayúsculas, acentos ni puntuación.
    pub copy: bool,
}

#[derive(Debug)]
pub struct PairResults {
    /// En orden de `(first, second)`.
    pub pairs: Vec<DocumentPair>,
    /// Parejas con al menos una secuencia en común.
    pub candidates: usize,
    /// Entradas recorridas en las listas.
    pub visited: usize,
}

pub struct ShingleIndex {
    /// Palabras de cada documento, como números.
    words: Vec<Vec<u32>>,
    /// Secuencias distintas de cada documento.
    sizes: Vec<u32>,
    /// La lista de la secuencia s es `postings[starts[s]..starts[s + 1]]`, en orden de documento.
    starts: Vec<usize>,
    postings: Vec<u32>,
}

/// Las palabras de cada línea como números, en orden de aparición.
pub(crate) fn numbered(text: &str) -> Vec<Vec<u32>> {
    let mut numbers = HashMap::new();
    let mut number = |word| {
        let next = u32::try_from(numbers.len()).expect("menos de 2^32 términos");
        *numbers.entry(word).or_insert(next)
    };
    text.lines()
        .map(|line| tokenize(line).into_iter().map(&mut number).collect())
        .collect()
}

/// Secuencias de `width` palabras, o el texto completo si es más corto. Un texto vacío no tiene.
pub(crate) fn windows(words: &[u32], width: usize) -> impl Iterator<Item = &[u32]> {
    words.windows(width.min(words.len()).max(1))
}

impl ShingleIndex {
    /// Un documento por línea. Si tiene menos de `width` palabras, su única secuencia es el texto completo.
    pub fn from_text(text: &str, width: NonZeroUsize) -> Self {
        let words = numbered(text);
        let mut lists: Vec<Vec<u32>> = Vec::new();
        let mut sizes = Vec::with_capacity(words.len());
        let mut sequences: HashMap<&[u32], usize> = HashMap::new();
        for (doc, document) in words.iter().enumerate() {
            let doc = u32::try_from(doc).expect("menos de 2^32 documentos");
            let mut size = 0;
            for sequence in windows(document, width.get()) {
                let next = lists.len();
                let s = *sequences.entry(sequence).or_insert(next);
                if s == next {
                    lists.push(Vec::new());
                }
                if lists[s].last() != Some(&doc) {
                    lists[s].push(doc);
                    size += 1;
                }
            }
            sizes.push(size);
        }
        drop(sequences);
        let mut starts = vec![0];
        let mut postings = Vec::with_capacity(lists.iter().map(Vec::len).sum());
        for list in lists {
            postings.extend(list);
            starts.push(postings.len());
        }
        Self {
            words,
            sizes,
            starts,
            postings,
        }
    }

    pub fn len(&self) -> usize {
        self.words.len()
    }

    pub fn is_empty(&self) -> bool {
        self.words.is_empty()
    }

    pub fn shingle_count(&self) -> usize {
        self.starts.len() - 1
    }

    pub fn posting_count(&self) -> usize {
        self.postings.len()
    }

    /// Capacidad de los vectores.
    pub fn allocated_bytes(&self) -> usize {
        let words: usize = self.words.iter().map(Vec::capacity).sum();
        (words + self.sizes.capacity() + self.postings.capacity()) * size_of::<u32>()
            + self.words.capacity() * size_of::<Vec<u32>>()
            + self.starts.capacity() * size_of::<usize>()
    }

    /// Todas las parejas con Jaccard de al menos `threshold`, que debe ser mayor que cero.
    pub fn pairs(&self, threshold: f64) -> PairResults {
        // Secuencias de cada documento que aparecen en más de uno, como posiciones en `postings`.
        let mut own: Vec<Vec<(usize, usize)>> = vec![Vec::new(); self.len()];
        for bounds in self.starts.windows(2) {
            for place in bounds[0]..bounds[1].saturating_sub(1) {
                own[self.postings[place] as usize].push((place + 1, bounds[1]));
            }
        }
        let mut shared = vec![0u32; self.len()];
        let mut touched = Vec::new();
        let mut found = PairResults {
            pairs: Vec::new(),
            candidates: 0,
            visited: 0,
        };
        for (first, lists) in own.iter().enumerate() {
            // Solo los documentos posteriores, para contar cada pareja una vez.
            for &(from, to) in lists {
                found.visited += to - from;
                for &second in &self.postings[from..to] {
                    if shared[second as usize] == 0 {
                        touched.push(second as usize);
                    }
                    shared[second as usize] += 1;
                }
            }
            touched.sort_unstable();
            found.candidates += touched.len();
            for second in touched.drain(..) {
                let common = std::mem::take(&mut shared[second]);
                let union = self.sizes[first] + self.sizes[second] - common;
                let jaccard = f64::from(common) / f64::from(union);
                if jaccard >= threshold {
                    found.pairs.push(DocumentPair {
                        first: first + 1,
                        second: second + 1,
                        jaccard,
                        copy: self.words[first] == self.words[second],
                    });
                }
            }
        }
        found
    }
}
