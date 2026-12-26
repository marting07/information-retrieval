//! MinHash y LSH por bandas. Las firmas solo proponen parejas: cada una se
//! verifica con el Jaccard exacto, así que puede faltar alguna, pero no sobra.
use crate::shingles::{DocumentPair, numbered, windows};
use std::cmp::Ordering;
use std::mem::size_of;
use std::num::NonZeroUsize;

pub struct MinHashIndex {
    width: usize,
    rows: usize,
    /// Valores por firma: bandas por filas.
    size: usize,
    words: Vec<Vec<u32>>,
    /// Una firma por documento, seguidas.
    signatures: Vec<u32>,
}

#[derive(Debug)]
pub struct MinHashResults {
    /// En orden de `(first, second)`.
    pub pairs: Vec<DocumentPair>,
    /// Parejas distintas que coinciden en alguna banda y se verificaron.
    pub candidates: usize,
}

fn mix(mut h: u64) -> u64 {
    h = (h ^ (h >> 33)).wrapping_mul(0xff51_afd7_ed55_8ccd);
    h = (h ^ (h >> 33)).wrapping_mul(0xc4ce_b9fe_1a85_ec53);
    h ^ (h >> 33)
}

/// Resume una lista de números en 64 bits.
fn digest(values: &[u32]) -> u64 {
    values.iter().fold(values.len() as u64, |h, &v| {
        mix(h ^ u64::from(v)).wrapping_add(h << 7)
    })
}

/// Secuencias distintas en orden, para compararlas como conjuntos.
fn set(words: &[u32], width: usize) -> Vec<&[u32]> {
    let mut set: Vec<_> = windows(words, width).collect();
    set.sort_unstable();
    set.dedup();
    set
}

fn jaccard(a: &[&[u32]], b: &[&[u32]]) -> f64 {
    let (mut i, mut j, mut common) = (0, 0, 0);
    while i < a.len() && j < b.len() {
        match a[i].cmp(b[j]) {
            Ordering::Less => i += 1,
            Ordering::Greater => j += 1,
            Ordering::Equal => {
                common += 1;
                i += 1;
                j += 1;
            }
        }
    }
    f64::from(common) / (a.len() + b.len() - common as usize) as f64
}

impl MinHashIndex {
    /// Un documento por línea, con las mismas secuencias que `ShingleIndex`.
    pub fn from_text(
        text: &str,
        width: NonZeroUsize,
        bands: NonZeroUsize,
        rows: NonZeroUsize,
    ) -> Self {
        let words = numbered(text);
        let width = width.get();
        let size = bands.get() * rows.get();
        // Cada función multiplica por un impar, suma otro número y toma los 32 bits altos.
        let functions: Vec<_> = (0..size as u64)
            .map(|i| (mix(2 * i + 1) | 1, mix(2 * i + 2)))
            .collect();
        let mut signatures = vec![u32::MAX; words.len() * size];
        for (document, signature) in words.iter().zip(signatures.chunks_exact_mut(size)) {
            for sequence in windows(document, width) {
                let h = digest(sequence);
                for (least, &(factor, shift)) in signature.iter_mut().zip(&functions) {
                    let value = h.wrapping_mul(factor).wrapping_add(shift) >> 32;
                    *least = (*least).min(value as u32);
                }
            }
        }
        Self {
            width,
            rows: rows.get(),
            size,
            words,
            signatures,
        }
    }

    pub fn len(&self) -> usize {
        self.words.len()
    }

    pub fn is_empty(&self) -> bool {
        self.words.is_empty()
    }

    /// Los mínimos de una línea, desde uno. La parte igual entre dos firmas estima su Jaccard.
    pub fn signature(&self, id: usize) -> Option<&[u32]> {
        let doc = id.checked_sub(1).filter(|&d| d < self.len())?;
        Some(&self.signatures[doc * self.size..(doc + 1) * self.size])
    }

    pub fn allocated_bytes(&self) -> usize {
        let words: usize = self.words.iter().map(Vec::capacity).sum();
        (words + self.signatures.capacity()) * size_of::<u32>()
            + self.words.capacity() * size_of::<Vec<u32>>()
    }

    /// Parejas que coinciden en todas las filas de alguna banda y tienen Jaccard de al menos `threshold`.
    pub fn pairs(&self, threshold: f64) -> MinHashResults {
        let mut candidates: Vec<(u32, u32)> = Vec::new();
        for start in (0..self.size).step_by(self.rows) {
            let mut keys: Vec<(u64, u32)> = Vec::with_capacity(self.len());
            for (doc, words) in self.words.iter().enumerate() {
                if !words.is_empty() {
                    let from = doc * self.size + start;
                    let key = digest(&self.signatures[from..from + self.rows]);
                    keys.push((key, u32::try_from(doc).expect("menos de 2^32 documentos")));
                }
            }
            keys.sort_unstable();
            for group in keys.chunk_by(|a, b| a.0 == b.0) {
                for (i, &(_, first)) in group.iter().enumerate() {
                    candidates.extend(group[i + 1..].iter().map(|&(_, second)| (first, second)));
                }
            }
            // Una pareja puede coincidir en varias bandas.
            candidates.sort_unstable();
            candidates.dedup();
        }
        let mut pairs = Vec::new();
        for group in candidates.chunk_by(|a, b| a.0 == b.0) {
            let first = &self.words[group[0].0 as usize];
            let own = set(first, self.width);
            for &(a, b) in group {
                let second = &self.words[b as usize];
                let jaccard = jaccard(&own, &set(second, self.width));
                if jaccard >= threshold {
                    pairs.push(DocumentPair {
                        first: a as usize + 1,
                        second: b as usize + 1,
                        jaccard,
                        copy: first == second,
                    });
                }
            }
        }
        MinHashResults {
            pairs,
            candidates: candidates.len(),
        }
    }
}
