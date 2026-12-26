//! Vectores de pocas dimensiones y kd-tree. Las distancias son euclídeas.
use std::mem::size_of;
use std::num::NonZeroUsize;

/// Puntos por hoja. Recorrer unos pocos seguidos cuesta menos que bajar otro nivel.
const LEAF: usize = 16;
/// Holgura de la poda, mayor que el redondeo de las sumas en f32.
const SLACK: f32 = 1e-5;

/// Vectores unitarios. Los nulos no tienen dirección y se omiten.
#[derive(Clone, Debug, PartialEq)]
pub struct Vectors {
    dims: usize,
    values: Vec<f32>,
    /// Línea de cada vector, desde uno, en orden creciente.
    ids: Vec<usize>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct VectorHit {
    pub distance: f64,
    pub id: usize,
}

#[derive(Debug, Default)]
pub struct VectorResults {
    pub hits: Vec<VectorHit>,
    /// Distancias calculadas.
    pub evaluations: usize,
}

fn squared(a: &[f32], b: &[f32]) -> f32 {
    // Ocho sumas parciales, que el compilador puede calcular a la vez.
    let mut lanes = [0.0f32; 8];
    let (blocks_a, blocks_b) = (a.chunks_exact(8), b.chunks_exact(8));
    let mut total = 0.0;
    for (x, y) in blocks_a.remainder().iter().zip(blocks_b.remainder()) {
        total += (x - y) * (x - y);
    }
    for (x, y) in blocks_a.zip(blocks_b) {
        for i in 0..8 {
            lanes[i] += (x[i] - y[i]) * (x[i] - y[i]);
        }
    }
    total + lanes.iter().sum::<f32>()
}

/// Los k mejores hasta ahora, por (distancia al cuadrado, línea).
struct Nearest {
    k: usize,
    best: Vec<(f32, usize)>,
    evaluations: usize,
}

impl Nearest {
    fn new(k: NonZeroUsize) -> Self {
        Self {
            k: k.get(),
            best: Vec::new(),
            evaluations: 0,
        }
    }

    fn limit(&self) -> f32 {
        if self.best.len() < self.k {
            f32::INFINITY
        } else {
            self.best[self.k - 1].0
        }
    }

    fn offer(&mut self, distance: f32, id: usize) {
        self.evaluations += 1;
        if distance > self.limit() {
            return;
        }
        let place = self.best.partition_point(|&other| other < (distance, id));
        if place < self.k {
            self.best.insert(place, (distance, id));
            self.best.truncate(self.k);
        }
    }

    fn finish(self) -> VectorResults {
        let hit = |&(d, id): &(f32, usize)| VectorHit {
            distance: f64::from(d).sqrt(),
            id,
        };
        VectorResults {
            hits: self.best.iter().map(hit).collect(),
            evaluations: self.evaluations,
        }
    }
}

impl Vectors {
    /// Una fila de `dims` valores por línea. Cada fila se divide entre su norma.
    pub fn new(dims: NonZeroUsize, mut rows: Vec<f32>) -> Self {
        let dims = dims.get();
        assert_eq!(rows.len() % dims, 0, "filas incompletas");
        let mut ids = Vec::new();
        for line in 0..rows.len() / dims {
            let row = line * dims..(line + 1) * dims;
            let norm = rows[row.clone()].iter().map(|x| x * x).sum::<f32>().sqrt();
            if norm > 0.0 {
                let target = ids.len() * dims;
                rows.copy_within(row, target);
                rows[target..target + dims]
                    .iter_mut()
                    .for_each(|x| *x /= norm);
                ids.push(line + 1);
            }
        }
        rows.truncate(ids.len() * dims);
        rows.shrink_to_fit();
        Self {
            dims,
            values: rows,
            ids,
        }
    }

    pub fn len(&self) -> usize {
        self.ids.len()
    }

    pub fn is_empty(&self) -> bool {
        self.ids.is_empty()
    }

    /// El vector de una línea, o `None` si es nulo o no existe.
    pub fn get(&self, id: usize) -> Option<&[f32]> {
        self.ids.binary_search(&id).ok().map(|i| self.row(i))
    }

    fn row(&self, i: usize) -> &[f32] {
        &self.values[i * self.dims..(i + 1) * self.dims]
    }

    /// Compara la línea `id` con todas las demás. Una línea sin vector no tiene vecinos.
    pub fn scan(&self, id: usize, k: NonZeroUsize) -> VectorResults {
        let Some(query) = self.get(id) else {
            return VectorResults::default();
        };
        let mut nearest = Nearest::new(k);
        for (row, &other) in self.values.chunks_exact(self.dims).zip(&self.ids) {
            if other != id {
                nearest.offer(squared(query, row), other);
            }
        }
        nearest.finish()
    }

    pub fn allocated_bytes(&self) -> usize {
        self.values.capacity() * size_of::<f32>() + self.ids.capacity() * size_of::<usize>()
    }
}

#[derive(Debug)]
enum Node {
    /// Puntos `from..to`.
    Leaf { from: usize, to: usize },
    /// A la izquierda los valores no superan `split`; a la derecha no son menores.
    /// El hijo izquierdo es el nodo siguiente.
    Split {
        axis: usize,
        split: f32,
        right: usize,
    },
}

pub struct KdTree<'a> {
    vectors: &'a Vectors,
    nodes: Vec<Node>,
    /// Copia de los vectores en el orden de las hojas, y la línea de cada uno.
    points: Vec<f32>,
    ids: Vec<usize>,
}

impl<'a> KdTree<'a> {
    /// Parte por la mediana del eje con mayor amplitud, hasta tener hojas pequeñas.
    pub fn new(vectors: &'a Vectors) -> Self {
        let mut tree = Self {
            vectors,
            nodes: Vec::new(),
            points: Vec::with_capacity(vectors.values.len()),
            ids: Vec::with_capacity(vectors.len()),
        };
        let mut order: Vec<usize> = (0..vectors.len()).collect();
        if !order.is_empty() {
            tree.build(&mut order);
        }
        tree
    }

    fn build(&mut self, order: &mut [usize]) {
        let vectors = self.vectors;
        let mut low = vectors.row(order[0]).to_vec();
        let mut high = low.clone();
        for &i in &order[1..] {
            for ((&x, low), high) in vectors.row(i).iter().zip(&mut low).zip(&mut high) {
                *low = low.min(x);
                *high = high.max(x);
            }
        }
        let spread = |axis: &usize| high[*axis] - low[*axis];
        let axis = (0..vectors.dims)
            .max_by(|a, b| spread(a).total_cmp(&spread(b)))
            .expect("al menos una dimensión");
        // Si todos los puntos son iguales no hay por dónde partir.
        if order.len() <= LEAF || spread(&axis) == 0.0 {
            let from = self.ids.len();
            for &i in &*order {
                self.points.extend_from_slice(vectors.row(i));
                self.ids.push(vectors.ids[i]);
            }
            let to = self.ids.len();
            self.nodes.push(Node::Leaf { from, to });
            return;
        }
        let value = |i: &usize| vectors.row(*i)[axis];
        let middle = order.len() / 2;
        order.select_nth_unstable_by(middle, |a, b| value(a).total_cmp(&value(b)));
        let split = value(&order[middle]);
        let (left, right) = order.split_at_mut(middle);
        let node = self.nodes.len();
        self.nodes.push(Node::Leaf { from: 0, to: 0 });
        self.build(left);
        self.nodes[node] = Node::Split {
            axis,
            split,
            right: self.nodes.len(),
        };
        self.build(right);
    }

    /// Los k vectores más cercanos al de la línea `id`, sin incluirla. Coincide con el barrido.
    pub fn search(&self, id: usize, k: NonZeroUsize) -> VectorResults {
        let Some(query) = self.vectors.get(id) else {
            return VectorResults::default();
        };
        let mut nearest = Nearest::new(k);
        let mut offsets = vec![0.0; query.len()];
        self.visit(0, 0.0, &mut offsets, query, id, &mut nearest);
        nearest.finish()
    }

    /// `bound` es la distancia mínima al cuadrado de la consulta a la región del nodo.
    /// `offsets` guarda cuánto aporta cada eje.
    fn visit(
        &self,
        node: usize,
        bound: f32,
        offsets: &mut [f32],
        query: &[f32],
        id: usize,
        nearest: &mut Nearest,
    ) {
        match self.nodes[node] {
            Node::Leaf { from, to } => {
                let dims = query.len();
                let rows = self.points[from * dims..to * dims].chunks_exact(dims);
                for (row, &other) in rows.zip(&self.ids[from..to]) {
                    if other != id {
                        nearest.offer(squared(query, row), other);
                    }
                }
            }
            Node::Split { axis, split, right } => {
                let gap = query[axis] - split;
                let (near, far) = if gap < 0.0 {
                    (node + 1, right)
                } else {
                    (right, node + 1)
                };
                self.visit(near, bound, offsets, query, id, nearest);
                let old = offsets[axis];
                let bound = bound - old * old + gap * gap;
                if bound <= nearest.limit() * (1.0 + SLACK) + SLACK * SLACK {
                    offsets[axis] = gap;
                    self.visit(far, bound, offsets, query, id, nearest);
                    offsets[axis] = old;
                }
            }
        }
    }

    pub fn node_count(&self) -> usize {
        self.nodes.len()
    }

    /// Capacidad de los nodos y de la copia ordenada, sin los vectores originales.
    pub fn allocated_bytes(&self) -> usize {
        self.nodes.capacity() * size_of::<Node>()
            + self.points.capacity() * size_of::<f32>()
            + self.ids.capacity() * size_of::<usize>()
    }
}
