//! Grafos de vecinos cercanos sobre documentos TF-IDF. La búsqueda salta de un
//! documento a otro parecido y se detiene al agotar un presupuesto de cosenos.
use crate::documents::{DocumentHit, DocumentIndex, SimilarDocuments};
use std::cmp::Ordering;
use std::collections::BinaryHeap;
use std::mem::size_of;
use std::num::NonZeroUsize;

/// Documentos con los que empieza cada búsqueda.
const ENTRIES: usize = 32;

/// Vectores TF-IDF unitarios y los vecinos más parecidos de cada documento.
pub struct Neighborhoods<'a> {
    index: &'a DocumentIndex,
    /// El vector del documento d es `weights[starts[d]..starts[d + 1]]`.
    starts: Vec<usize>,
    /// Pares (término, peso), en orden de término.
    weights: Vec<(u32, f32)>,
    /// Vecinos exactos de cada documento, del más al menos parecido.
    near: Vec<Vec<(u32, f32)>>,
}

/// Grafo sin dirección: si a enlaza con b, b enlaza con a.
pub struct Graph<'a> {
    space: &'a Neighborhoods<'a>,
    starts: Vec<usize>,
    links: Vec<u32>,
}

#[derive(Debug)]
pub struct GraphResults {
    pub hits: Vec<DocumentHit>,
    /// Cosenos calculados, nunca más que el presupuesto.
    pub evaluations: usize,
}

/// Se ordena por parecido y, a igual parecido, primero la línea menor.
#[derive(Clone, Copy, PartialEq)]
struct Scored(f32, u32);

impl Eq for Scored {}
impl PartialOrd for Scored {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}
impl Ord for Scored {
    fn cmp(&self, other: &Self) -> Ordering {
        self.0.total_cmp(&other.0).then(other.1.cmp(&self.1))
    }
}

/// Reparte `0..count` entre los procesadores y conserva el orden de los resultados.
fn parallel<T: Send>(count: usize, work: impl Fn(&mut Vec<f32>, usize) -> T + Sync) -> Vec<T> {
    let threads = std::thread::available_parallelism().map_or(1, NonZeroUsize::get);
    let size = count.div_ceil(threads).max(1);
    std::thread::scope(|scope| {
        let work = &work;
        let tasks: Vec<_> = (0..count)
            .step_by(size)
            .map(|from| {
                scope.spawn(move || {
                    let mut scratch = Vec::new();
                    (from..count.min(from + size))
                        .map(|i| work(&mut scratch, i))
                        .collect::<Vec<T>>()
                })
            })
            .collect();
        let finished = tasks.into_iter().map(|task| task.join());
        finished
            .flat_map(|part| part.expect("un hilo falló"))
            .collect()
    })
}

impl<'a> Neighborhoods<'a> {
    /// Busca los `count` vecinos exactos de cada documento con el índice invertido.
    pub fn new(similar: &SimilarDocuments<'a>, count: NonZeroUsize) -> Self {
        let index = similar.index();
        let mut starts = vec![0];
        let mut weights = Vec::with_capacity(index.posting_count());
        for doc in 0..index.len() {
            weights.extend(similar.unit(doc));
            starts.push(weights.len());
        }
        let near = parallel(index.len(), |_, doc| {
            let found = similar.search(doc + 1, count).expect("el documento existe");
            let pair = |hit: DocumentHit| ((hit.id - 1) as u32, hit.score as f32);
            found.hits.into_iter().map(pair).collect()
        });
        Self {
            index,
            starts,
            weights,
            near,
        }
    }

    fn vector(&self, doc: u32) -> &[(u32, f32)] {
        &self.weights[self.starts[doc as usize]..self.starts[doc as usize + 1]]
    }

    fn cosine(&self, dense: &[f32], doc: u32) -> f32 {
        let vector = self.vector(doc);
        vector.iter().map(|&(t, w)| w * dense[t as usize]).sum()
    }

    /// Enlaza cada documento con sus `degree` vecinos más parecidos.
    pub fn nearest(&self, degree: NonZeroUsize) -> Graph<'_> {
        let chosen = self.near.iter().map(|near| {
            let near = near.iter().take(degree.get());
            near.map(|&(other, _)| other).collect()
        });
        Graph::new(self, chosen.collect())
    }

    /// Prueba de medio espacio (HSP) sobre los vecinos de cada documento. Enlaza con el más
    /// cercano, descarta los que están más cerca de él que del documento, y repite.
    pub fn half_space(&self) -> Graph<'_> {
        let chosen = parallel(self.near.len(), |dense, doc| {
            dense.resize(self.index.term_count(), 0.0);
            let mut left = self.near[doc].clone();
            let mut links = Vec::new();
            while let Some(&(link, _)) = left.first() {
                links.push(link);
                for &(t, w) in self.vector(link) {
                    dense[t as usize] = w;
                }
                left.remove(0);
                left.retain(|&(other, own)| self.cosine(dense, other) <= own);
                for &(t, _) in self.vector(link) {
                    dense[t as usize] = 0.0;
                }
            }
            links
        });
        Graph::new(self, chosen)
    }

    pub fn allocated_bytes(&self) -> usize {
        self.starts.capacity() * size_of::<usize>()
            + self.weights.capacity() * size_of::<(u32, f32)>()
    }
}

impl<'a> Graph<'a> {
    fn new(space: &'a Neighborhoods<'a>, chosen: Vec<Vec<u32>>) -> Self {
        let mut pairs = Vec::new();
        for (doc, links) in chosen.iter().enumerate() {
            for &other in links {
                pairs.push((doc as u32, other));
                pairs.push((other, doc as u32));
            }
        }
        pairs.sort_unstable();
        pairs.dedup();
        let mut starts = vec![0; chosen.len() + 1];
        for &(doc, _) in &pairs {
            starts[doc as usize + 1] += 1;
        }
        for d in 0..chosen.len() {
            starts[d + 1] += starts[d];
        }
        let links = pairs.into_iter().map(|(_, other)| other).collect();
        Self {
            space,
            starts,
            links,
        }
    }

    /// Enlaces en ambos sentidos.
    pub fn link_count(&self) -> usize {
        self.links.len()
    }

    /// Líneas enlazadas con la línea `id`, en orden.
    pub fn links(&self, id: usize) -> Option<Vec<usize>> {
        let doc = id.checked_sub(1).filter(|&d| d + 1 < self.starts.len())?;
        let links = &self.links[self.starts[doc]..self.starts[doc + 1]];
        Some(links.iter().map(|&other| other as usize + 1).collect())
    }

    pub fn allocated_bytes(&self) -> usize {
        self.starts.capacity() * size_of::<usize>() + self.links.capacity() * size_of::<u32>()
    }

    /// Los k documentos más parecidos entre los que alcanza a visitar.
    pub fn search(&self, query: &str, k: NonZeroUsize, budget: NonZeroUsize) -> GraphResults {
        let space = self.space;
        let count = space.index.len();
        let mut dense = vec![0.0; space.index.term_count()];
        for (t, w) in space.index.unit(query) {
            dense[t as usize] = w;
        }
        let mut seen = vec![false; count];
        let mut scored = Vec::new();
        let mut frontier = BinaryHeap::new();
        // Entradas repartidas por toda la colección. Si el grafo se agota, se toma otra.
        let step = count.div_ceil(ENTRIES).max(1);
        let mut entries = (0..step).flat_map(|from| (from..count).step_by(step));
        let mut pending: Vec<u32> = (entries.by_ref().take(ENTRIES))
            .map(|doc| doc as u32)
            .collect();
        loop {
            for doc in pending.drain(..) {
                if scored.len() == budget.get() {
                    break;
                }
                if !std::mem::replace(&mut seen[doc as usize], true) {
                    let score = Scored(space.cosine(&dense, doc), doc);
                    scored.push(score);
                    frontier.push(score);
                }
            }
            if scored.len() == budget.get() {
                break;
            }
            if let Some(Scored(_, doc)) = frontier.pop() {
                let doc = doc as usize;
                pending.extend(&self.links[self.starts[doc]..self.starts[doc + 1]]);
            } else if let Some(doc) = entries.find(|&doc| !seen[doc]) {
                pending.push(doc as u32);
            } else {
                break;
            }
        }
        let evaluations = scored.len();
        scored.retain(|s| s.0 > 0.0);
        scored.sort_unstable_by(|a, b| b.cmp(a));
        scored.truncate(k.get());
        let hit = |s: &Scored| DocumentHit {
            score: f64::from(s.0),
            id: s.1 as usize + 1,
        };
        GraphResults {
            hits: scored.iter().map(hit).collect(),
            evaluations,
        }
    }
}
