//! Grafos de vecinos cercanos sobre documentos TF-IDF. La búsqueda salta de un
//! documento a otro parecido y se detiene al agotar un presupuesto de cosenos.
use crate::documents::{DocumentHit, DocumentIndex, SimilarDocuments};
use std::cmp::Ordering;
use std::collections::BinaryHeap;
use std::mem::size_of;
use std::num::NonZeroUsize;

/// Documentos con los que empieza cada búsqueda.
const ENTRIES: usize = 32;

/// Vectores TF-IDF unitarios de los documentos.
pub struct VectorSpace<'a> {
    index: &'a DocumentIndex,
    /// El vector del documento d es `weights[starts[d]..starts[d + 1]]`.
    starts: Vec<usize>,
    /// Pares (término, peso), en orden de término.
    weights: Vec<(u32, f32)>,
}

/// Los vecinos más parecidos de cada documento, para elegir enlaces entre ellos.
pub struct Neighborhoods<'a> {
    space: &'a VectorSpace<'a>,
    /// Vecinos exactos de cada documento, del más al menos parecido.
    near: Vec<Vec<(u32, f32)>>,
}

/// Grafo sin dirección: si a enlaza con b, b enlaza con a.
pub struct Graph<'a> {
    space: &'a VectorSpace<'a>,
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

/// Memoria de trabajo que se reutiliza entre búsquedas.
struct Scratch {
    /// La consulta, con un peso por término.
    dense: Vec<f32>,
    /// Última búsqueda que visitó cada documento.
    seen: Vec<u32>,
    round: u32,
}

impl Scratch {
    fn new(space: &VectorSpace) -> Self {
        Self {
            dense: vec![0.0; space.index.term_count()],
            seen: vec![0; space.index.len()],
            round: 0,
        }
    }
}

impl<'a> VectorSpace<'a> {
    pub fn new(similar: &SimilarDocuments<'a>) -> Self {
        let index = similar.index();
        let mut starts = vec![0];
        let mut weights = Vec::with_capacity(index.posting_count());
        for doc in 0..index.len() {
            weights.extend(similar.unit(doc));
            starts.push(weights.len());
        }
        Self {
            index,
            starts,
            weights,
        }
    }

    fn vector(&self, doc: u32) -> &[(u32, f32)] {
        &self.weights[self.starts[doc as usize]..self.starts[doc as usize + 1]]
    }

    fn cosine(&self, dense: &[f32], doc: u32) -> f32 {
        let vector = self.vector(doc);
        vector.iter().map(|&(t, w)| w * dense[t as usize]).sum()
    }

    pub fn allocated_bytes(&self) -> usize {
        self.starts.capacity() * size_of::<usize>()
            + self.weights.capacity() * size_of::<(u32, f32)>()
    }

    /// Visita hasta `budget` de los documentos `members`, siempre desde el más parecido a la
    /// consulta que falte por expandir. Devuelve los k mejores y cuántos visitó.
    fn explore<'l>(
        &self,
        query: &[(u32, f32)],
        members: &[u32],
        links: impl Fn(u32) -> &'l [u32],
        k: usize,
        budget: usize,
        scratch: &mut Scratch,
    ) -> (Vec<Scored>, usize) {
        scratch.round += 1;
        for &(t, w) in query {
            scratch.dense[t as usize] = w;
        }
        let mut scored = Vec::new();
        let mut frontier = BinaryHeap::new();
        // Entradas repartidas por toda la colección. Si el grafo se agota, se toma otra.
        let step = members.len().div_ceil(ENTRIES).max(1);
        let mut entries = (0..step).flat_map(|from| members[from..].iter().step_by(step).copied());
        let mut pending: Vec<u32> = entries.by_ref().take(ENTRIES).collect();
        loop {
            for doc in pending.drain(..) {
                if scored.len() == budget {
                    break;
                }
                let seen = &mut scratch.seen[doc as usize];
                if std::mem::replace(seen, scratch.round) != scratch.round {
                    let score = Scored(self.cosine(&scratch.dense, doc), doc);
                    scored.push(score);
                    frontier.push(score);
                }
            }
            if scored.len() == budget {
                break;
            }
            if let Some(Scored(_, doc)) = frontier.pop() {
                pending.extend(links(doc));
            } else if let Some(doc) =
                entries.find(|&doc| scratch.seen[doc as usize] != scratch.round)
            {
                pending.push(doc);
            } else {
                break;
            }
        }
        for &(t, _) in query {
            scratch.dense[t as usize] = 0.0;
        }
        let evaluations = scored.len();
        scored.retain(|s| s.0 > 0.0);
        scored.sort_unstable_by(|a, b| b.cmp(a));
        scored.truncate(k);
        (scored, evaluations)
    }

    /// Grafo navegable de mundo pequeño (NSW). Inserta los documentos en el orden dado, desde
    /// cero, y enlaza cada uno con los `degree` mejores que encuentra visitando hasta `budget`
    /// de los ya insertados. Los primeros enlaces suelen quedar largos y sirven de atajos.
    pub fn small_world(
        &self,
        order: &[u32],
        degree: NonZeroUsize,
        budget: NonZeroUsize,
    ) -> Graph<'_> {
        let mut links: Vec<Vec<u32>> = vec![Vec::new(); self.index.len()];
        let mut scratch = Scratch::new(self);
        for (count, &doc) in order.iter().enumerate() {
            let (best, _) = self.explore(
                self.vector(doc),
                &order[..count],
                |other| &links[other as usize],
                degree.get(),
                budget.get(),
                &mut scratch,
            );
            for Scored(_, other) in best {
                links[doc as usize].push(other);
                links[other as usize].push(doc);
            }
        }
        Graph::new(self, links)
    }
}

impl<'a> Neighborhoods<'a> {
    /// Busca los `count` vecinos exactos de cada documento con el índice invertido.
    pub fn new(
        space: &'a VectorSpace<'a>,
        similar: &SimilarDocuments,
        count: NonZeroUsize,
    ) -> Self {
        let near = parallel(space.index.len(), |_, doc| {
            let found = similar.search(doc + 1, count).expect("el documento existe");
            let pair = |hit: DocumentHit| ((hit.id - 1) as u32, hit.score as f32);
            found.hits.into_iter().map(pair).collect()
        });
        Self { space, near }
    }

    /// Enlaza cada documento con sus `degree` vecinos más parecidos.
    pub fn nearest(&self, degree: NonZeroUsize) -> Graph<'a> {
        let chosen = self.near.iter().map(|near| {
            let near = near.iter().take(degree.get());
            near.map(|&(other, _)| other).collect()
        });
        Graph::new(self.space, chosen.collect())
    }

    /// Prueba de medio espacio (HSP) sobre los vecinos de cada documento. Enlaza con el más
    /// cercano, descarta los que están más cerca de él que del documento, y repite.
    pub fn half_space(&self) -> Graph<'a> {
        let space = self.space;
        let chosen = parallel(self.near.len(), |dense, doc| {
            dense.resize(space.index.term_count(), 0.0);
            let mut left = self.near[doc].clone();
            let mut links = Vec::new();
            while let Some(&(link, _)) = left.first() {
                links.push(link);
                for &(t, w) in space.vector(link) {
                    dense[t as usize] = w;
                }
                left.remove(0);
                left.retain(|&(other, own)| space.cosine(dense, other) <= own);
                for &(t, _) in space.vector(link) {
                    dense[t as usize] = 0.0;
                }
            }
            links
        });
        Graph::new(space, chosen)
    }
}

impl<'a> Graph<'a> {
    fn new(space: &'a VectorSpace<'a>, chosen: Vec<Vec<u32>>) -> Self {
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
        let members: Vec<u32> = (0..space.index.len() as u32).collect();
        let (scored, evaluations) = space.explore(
            &space.index.unit(query),
            &members,
            |doc| &self.links[self.starts[doc as usize]..self.starts[doc as usize + 1]],
            k.get(),
            budget.get(),
            &mut Scratch::new(space),
        );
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
