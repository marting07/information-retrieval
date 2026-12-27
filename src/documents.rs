//! Índice invertido de documentos. Cada término guarda la lista de documentos
//! que lo contienen y cuántas veces. Una consulta solo recorre sus términos.
use crate::Vectors;
use std::collections::HashMap;
use std::mem::size_of;
use std::num::NonZeroUsize;

/// Saturación de la frecuencia y peso de la longitud en BM25.
const K1: f64 = 1.2;
const B: f64 = 0.75;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Model {
    /// Coseno entre vectores con peso (1 + ln tf) · ln(N / df).
    TfIdf,
    Bm25,
}

/// Cómo reducir un vector TF-IDF a pocas coordenadas.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Projection {
    /// Conserva los términos con mayor peso total y descarta los demás.
    Terms,
    /// Suma o resta cada término a una coordenada elegida por dispersión.
    Hashing,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct DocumentHit {
    pub score: f64,
    /// Línea del documento, desde uno.
    pub id: usize,
}

#[derive(Debug)]
pub struct DocumentResults {
    pub hits: Vec<DocumentHit>,
    /// Entradas recorridas en las listas.
    pub visited: usize,
    /// Documentos con al menos un término de la consulta.
    pub matched: usize,
}

#[derive(Default)]
pub struct DocumentIndex {
    terms: HashMap<String, usize>,
    /// La lista del término t es `postings[starts[t]..starts[t + 1]]`.
    starts: Vec<usize>,
    /// Pares (documento desde cero, frecuencia), en orden de documento.
    postings: Vec<(u32, u32)>,
    lengths: Vec<u32>,
    /// Norma del vector TF-IDF de cada documento.
    norms: Vec<f64>,
    mean_length: f64,
}

/// Palabras en minúscula de letras y cifras. Quita los acentos y conserva la ñ,
/// para que «información» e «informacion» sean el mismo término.
pub fn tokenize(text: &str) -> Vec<String> {
    let mut tokens = Vec::new();
    let mut token = String::new();
    for c in text.chars().flat_map(char::to_lowercase) {
        let base = match c {
            'á' | 'à' | 'â' | 'ä' => 'a',
            'é' | 'è' | 'ê' | 'ë' => 'e',
            'í' | 'ì' | 'î' | 'ï' => 'i',
            'ó' | 'ò' | 'ô' | 'ö' => 'o',
            'ú' | 'ù' | 'û' | 'ü' => 'u',
            // Marcas combinantes. La tilde sobre n forma la ñ.
            '\u{303}' if token.ends_with('n') => {
                token.pop();
                'ñ'
            }
            '\u{300}'..='\u{36f}' => continue,
            _ => c,
        };
        if base.is_alphanumeric() {
            token.push(base);
        } else if !token.is_empty() {
            tokens.push(std::mem::take(&mut token));
        }
    }
    if !token.is_empty() {
        tokens.push(token);
    }
    tokens
}

/// Términos distintos con su frecuencia, en orden alfabético.
fn count(text: &str) -> Vec<(String, u32)> {
    let mut tokens = tokenize(text);
    tokens.sort_unstable();
    let mut counts: Vec<(String, u32)> = Vec::new();
    for token in tokens {
        match counts.last_mut() {
            Some((last, n)) if *last == token => *n += 1,
            _ => counts.push((token, 1)),
        }
    }
    counts
}

/// FNV-1a con una mezcla final, para que todos los bits dependan del término completo.
fn hash(term: &str) -> u64 {
    let mut h = 0xcbf2_9ce4_8422_2325u64;
    for byte in term.bytes() {
        h = (h ^ u64::from(byte)).wrapping_mul(0x0100_0000_01b3);
    }
    h = (h ^ (h >> 33)).wrapping_mul(0xff51_afd7_ed55_8ccd);
    h ^ (h >> 33)
}

fn log_frequency(tf: u32) -> f64 {
    1.0 + f64::from(tf).ln()
}

impl DocumentIndex {
    /// Un documento por línea. Una línea vacía conserva su número.
    pub fn from_text(text: &str) -> Self {
        let mut index = Self::default();
        let mut lists: Vec<Vec<(u32, u32)>> = Vec::new();
        for (doc, line) in text.lines().enumerate() {
            let doc = u32::try_from(doc).expect("menos de 2^32 documentos");
            let mut length = 0;
            for (term, tf) in count(line) {
                length += tf;
                let next = index.terms.len();
                let t = *index.terms.entry(term).or_insert(next);
                if t == lists.len() {
                    lists.push(Vec::new());
                }
                lists[t].push((doc, tf));
            }
            index.lengths.push(length);
        }
        index.starts.push(0);
        for list in lists {
            index.postings.extend(list);
            index.starts.push(index.postings.len());
        }
        let total: f64 = index.lengths.iter().copied().map(f64::from).sum();
        index.mean_length = total / index.lengths.len().max(1) as f64;
        index.norms = vec![0.0; index.lengths.len()];
        for t in 0..index.terms.len() {
            let list = &index.postings[index.starts[t]..index.starts[t + 1]];
            let idf = (index.lengths.len() as f64 / list.len() as f64).ln();
            for &(doc, tf) in list {
                index.norms[doc as usize] += (log_frequency(tf) * idf).powi(2);
            }
        }
        for norm in &mut index.norms {
            *norm = norm.sqrt();
        }
        index
    }

    pub fn len(&self) -> usize {
        self.lengths.len()
    }

    pub fn is_empty(&self) -> bool {
        self.lengths.is_empty()
    }

    pub fn term_count(&self) -> usize {
        self.terms.len()
    }

    pub fn posting_count(&self) -> usize {
        self.postings.len()
    }

    /// Capacidad de los vectores y texto de los términos, sin la tabla de dispersión.
    pub fn allocated_bytes(&self) -> usize {
        self.postings.capacity() * size_of::<(u32, u32)>()
            + self.starts.capacity() * size_of::<usize>()
            + self.lengths.capacity() * size_of::<u32>()
            + self.norms.capacity() * size_of::<f64>()
            + self.terms.keys().map(String::capacity).sum::<usize>()
    }

    /// Los k documentos de mayor puntaje. A igual puntaje gana la línea menor.
    /// Solo aparecen documentos con puntaje positivo.
    pub fn search(&self, query: &str, model: Model, k: NonZeroUsize) -> DocumentResults {
        let terms = count(query);
        let known = terms
            .iter()
            .filter_map(|(term, tf)| Some((*self.terms.get(term)?, *tf)));
        self.rank(known, model, k, None)
    }

    /// Vector TF-IDF unitario de un texto, con los términos que están en el índice.
    pub(crate) fn unit(&self, text: &str) -> Vec<(u32, f32)> {
        let terms = count(text);
        let known = terms.iter().filter_map(|(term, tf)| {
            let t = *self.terms.get(term)?;
            Some((t as u32, self.weight(t, *tf)))
        });
        let known: Vec<_> = known.collect();
        let norm = known.iter().map(|(_, w)| w * w).sum::<f64>().sqrt();
        let unit = known.iter().map(|&(t, w)| (t, (w / norm) as f32));
        unit.filter(|(_, w)| *w > 0.0).collect()
    }

    fn weight(&self, term: usize, tf: u32) -> f64 {
        let df = self.starts[term + 1] - self.starts[term];
        log_frequency(tf) * (self.len() as f64 / df as f64).ln()
    }

    /// Recorre las listas de los términos (número, frecuencia) y omite el documento `skip`, desde cero.
    fn rank(
        &self,
        terms: impl Iterator<Item = (usize, u32)>,
        model: Model,
        k: NonZeroUsize,
        skip: Option<usize>,
    ) -> DocumentResults {
        let n = self.lengths.len() as f64;
        let mut scores = vec![0.0; self.lengths.len()];
        let mut seen = vec![false; self.lengths.len()];
        let mut visited = 0;
        let mut query_norm = 0.0;
        for (t, query_tf) in terms {
            let list = &self.postings[self.starts[t]..self.starts[t + 1]];
            visited += list.len();
            let df = list.len() as f64;
            let query_weight = match model {
                Model::TfIdf => log_frequency(query_tf) * (n / df).ln(),
                Model::Bm25 => f64::from(query_tf) * (1.0 + (n - df + 0.5) / (df + 0.5)).ln(),
            };
            query_norm += query_weight.powi(2);
            let gain = |tf| query_weight * (log_frequency(tf) * (n / df).ln());
            // Casi todas las frecuencias son pequeñas. La tabla evita un logaritmo por entrada.
            let gains: [f64; 16] = std::array::from_fn(|tf| gain(tf as u32));
            for &(doc, tf) in list {
                let doc = doc as usize;
                seen[doc] = true;
                scores[doc] += match model {
                    Model::TfIdf => match gains.get(tf as usize) {
                        Some(&gain) => gain,
                        None => gain(tf),
                    },
                    Model::Bm25 => {
                        let tf = f64::from(tf);
                        let length = f64::from(self.lengths[doc]) / self.mean_length;
                        query_weight * (tf * (K1 + 1.0) / (tf + K1 * (1.0 - B + B * length)))
                    }
                };
            }
        }
        if let Some(doc) = skip {
            seen[doc] = false;
        }
        let mut matched = 0;
        let query_norm = query_norm.sqrt();
        let mut hits: Vec<DocumentHit> = Vec::new();
        for doc in (0..seen.len()).filter(|&doc| seen[doc]) {
            matched += 1;
            let score = match model {
                Model::TfIdf => scores[doc] / (query_norm * self.norms[doc]),
                Model::Bm25 => scores[doc],
            };
            // Un término presente en todos los documentos no aporta a TF-IDF.
            if score.is_nan() || score <= 0.0 {
                continue;
            }
            // Los documentos van en orden, así que en un empate pierde el que llega después.
            if hits.len() == k.get() && score <= hits[k.get() - 1].score {
                continue;
            }
            let hit = DocumentHit { score, id: doc + 1 };
            let better = |h: &DocumentHit| h.score > score || (h.score == score && h.id < hit.id);
            let place = hits.partition_point(better);
            if place < k.get() {
                hits.insert(place, hit);
                hits.truncate(k.get());
            }
        }
        DocumentResults {
            hits,
            visited,
            matched,
        }
    }
}

/// Vectores TF-IDF por documento, para buscar los más parecidos a uno dado.
pub struct SimilarDocuments<'a> {
    index: &'a DocumentIndex,
    /// Los términos del documento d son `terms[starts[d]..starts[d + 1]]`.
    starts: Vec<usize>,
    /// Pares (término, frecuencia), en orden de término.
    terms: Vec<(u32, u32)>,
}

impl<'a> SimilarDocuments<'a> {
    /// Traspone las listas del índice: de documentos por término a términos por documento.
    pub fn new(index: &'a DocumentIndex) -> Self {
        let mut starts = vec![0; index.len() + 1];
        for &(doc, _) in &index.postings {
            starts[doc as usize + 1] += 1;
        }
        for d in 0..index.len() {
            starts[d + 1] += starts[d];
        }
        let mut next = starts.clone();
        let mut terms = vec![(0, 0); index.postings.len()];
        for t in 0..index.terms.len() {
            for &(doc, tf) in &index.postings[index.starts[t]..index.starts[t + 1]] {
                let place = &mut next[doc as usize];
                terms[*place] = (u32::try_from(t).expect("menos de 2^32 términos"), tf);
                *place += 1;
            }
        }
        Self {
            index,
            starts,
            terms,
        }
    }

    pub(crate) fn index(&self) -> &'a DocumentIndex {
        self.index
    }

    /// Vector TF-IDF unitario del documento `doc`, desde cero. Omite los pesos nulos.
    pub(crate) fn unit(&self, doc: usize) -> impl Iterator<Item = (u32, f32)> {
        let norm = self.index.norms[doc];
        let own = &self.terms[self.starts[doc]..self.starts[doc + 1]];
        own.iter()
            .map(move |&(t, tf)| (t, (self.index.weight(t as usize, tf) / norm) as f32))
            .filter(|(_, w)| *w > 0.0)
    }

    /// Los k documentos con mayor coseno respecto al de la línea `id`, sin incluirlo.
    /// `None` si la línea no existe. Un vector nulo no se parece a ninguno.
    pub fn search(&self, id: usize, k: NonZeroUsize) -> Option<DocumentResults> {
        let doc = id.checked_sub(1).filter(|&d| d < self.index.len())?;
        let own = &self.terms[self.starts[doc]..self.starts[doc + 1]];
        let terms = own.iter().map(|&(t, tf)| (t as usize, tf));
        Some(self.index.rank(terms, Model::TfIdf, k, Some(doc)))
    }

    /// Un vector unitario por documento con `dims` coordenadas. Se normaliza después de proyectar.
    pub fn project(&self, projection: Projection, dims: NonZeroUsize) -> Vectors {
        let index = self.index;
        let dims = dims.get();
        let idf = |t: usize| {
            let df = index.starts[t + 1] - index.starts[t];
            (index.len() as f64 / df as f64).ln()
        };
        // Coordenada y signo de cada término, si se usa.
        let mut places = vec![None; index.terms.len()];
        match projection {
            Projection::Terms => {
                let mut totals: Vec<_> = index
                    .terms
                    .iter()
                    .map(|(term, &t)| {
                        let list = &index.postings[index.starts[t]..index.starts[t + 1]];
                        let share = |&(doc, tf): &(u32, u32)| {
                            let weight = log_frequency(tf) * idf(t);
                            // Con idf 0 la norma también puede ser 0.
                            if weight > 0.0 {
                                (weight / index.norms[doc as usize]).powi(2)
                            } else {
                                0.0
                            }
                        };
                        (list.iter().map(share).sum::<f64>(), term, t)
                    })
                    .collect();
                totals.sort_unstable_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(b.1)));
                for (place, &(_, _, t)) in totals.iter().take(dims).enumerate() {
                    places[t] = Some((place, 1.0));
                }
            }
            Projection::Hashing => {
                for (term, &t) in &index.terms {
                    let hash = hash(term);
                    let sign = if hash >> 63 == 0 { 1.0 } else { -1.0 };
                    let place = (hash & u64::from(u32::MAX)) % dims as u64;
                    places[t] = Some((place as usize, sign));
                }
            }
        }
        let mut rows = vec![0.0; index.len() * dims];
        for (doc, row) in rows.chunks_exact_mut(dims).enumerate() {
            for &(t, tf) in &self.terms[self.starts[doc]..self.starts[doc + 1]] {
                if let Some((place, sign)) = places[t as usize] {
                    row[place] += (sign * log_frequency(tf) * idf(t as usize)) as f32;
                }
            }
        }
        Vectors::new(NonZeroUsize::new(dims).expect("dims es positivo"), rows)
    }

    /// Capacidad de los vectores, sin contar el índice invertido.
    pub fn allocated_bytes(&self) -> usize {
        self.starts.capacity() * size_of::<usize>()
            + self.terms.capacity() * size_of::<(u32, u32)>()
    }
}
