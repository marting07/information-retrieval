//! Búsqueda exacta o aproximada por líneas UTF-8 y demostración del transporte.
#![forbid(unsafe_code)]

use proximidad::{
    BkTree, Dictionary, DocumentIndex, FqArray, FqTree, Graph, InvertedPermutations, KdTree,
    MinHashIndex, Model, Neighborhoods, PermutationIndex, Projection, Search, ShingleIndex,
    SimilarDocuments, VectorSpace,
};
use std::env;
use std::io::{self, BufRead, Write};
use std::num::NonZeroUsize;
use std::process::ExitCode;
use std::time::Instant;

const HEADER: &str = "query_id,rank,item_id,distance,elapsed_ns,evaluations";

fn csv_field(value: &str) -> String {
    if value.contains([',', '"', '\n', '\r']) {
        format!("\"{}\"", value.replace('"', "\"\""))
    } else {
        value.to_owned()
    }
}

fn demo(mut output: impl Write, queries: &[String]) -> io::Result<()> {
    writeln!(output, "{HEADER}")?;
    for query in queries {
        let query = csv_field(query);
        // Valores sintéticos. Los ceros indican que no hubo medición.
        for (rank, id, distance) in [(1, "doc-a", 0), (2, "doc-b", 1)] {
            writeln!(output, "{query},{rank},{id},{distance},0,0")?;
        }
    }
    Ok(())
}

enum Method {
    Scan,
    Filtered,
    Bkt,
    Fqt(NonZeroUsize),
    Fhfqt(usize),
    Fqa(usize),
    Perm(NonZeroUsize, NonZeroUsize),
    Inverted(NonZeroUsize, NonZeroUsize, NonZeroUsize),
}

enum Index<'a> {
    Scan,
    Filtered,
    Bkt(BkTree),
    Fqt(FqTree<'a>),
    Fqa(FqArray),
    Perm(PermutationIndex<'a>, NonZeroUsize),
    Inverted(InvertedPermutations, NonZeroUsize),
}

fn search(mut output: impl Write, mode: Search, path: &str, method: Method) -> io::Result<()> {
    let start = Instant::now();
    let dictionary = Dictionary::from_text(&std::fs::read_to_string(path)?);
    let load_ns = start.elapsed().as_nanos();
    let start = Instant::now();
    let index = match method {
        Method::Perm(count, budget) => Index::Perm(
            PermutationIndex::new(&dictionary, count)
                .map_err(|msg| io::Error::new(io::ErrorKind::InvalidInput, msg))?,
            budget,
        ),
        Method::Inverted(count, nearest, budget) => Index::Inverted(
            InvertedPermutations::new(&dictionary, count, nearest)
                .map_err(|msg| io::Error::new(io::ErrorKind::InvalidInput, msg))?,
            budget,
        ),
        Method::Scan => Index::Scan,
        Method::Filtered => Index::Filtered,
        Method::Bkt => Index::Bkt(BkTree::new(&dictionary)),
        Method::Fhfqt(height) => Index::Fqt(
            FqTree::fixed_height(&dictionary, height)
                .map_err(|msg| io::Error::new(io::ErrorKind::InvalidInput, msg))?,
        ),
        Method::Fqa(height) => Index::Fqa(
            FqArray::new(&dictionary, height)
                .map_err(|msg| io::Error::new(io::ErrorKind::InvalidInput, msg))?,
        ),
        Method::Fqt(capacity) => Index::Fqt(FqTree::new(&dictionary, capacity)),
    };
    let build_ns = start.elapsed().as_nanos();
    let (extra, index_stats) = match &index {
        Index::Perm(t, _) => (
            ",build_ns,build_evaluations,index_bytes,permutants,rank_comparisons,candidates,candidate_reuses",
            format!(
                ",{build_ns},{},{},{},{}",
                t.build_evaluations(),
                t.allocated_bytes(),
                t.anchors().len(),
                dictionary.len()
            ),
        ),
        Index::Inverted(t, _) => (
            ",build_ns,build_evaluations,index_bytes,references,visited,candidates",
            format!(
                ",{build_ns},{},{},{}",
                t.build_evaluations(),
                t.allocated_bytes(),
                t.reference_count()
            ),
        ),
        Index::Scan | Index::Filtered => ("", String::new()),
        Index::Bkt(t) => (
            ",build_ns,build_evaluations,nodes,index_bytes,pruned_branches",
            format!(
                ",{build_ns},{},{},{}",
                t.build_evaluations(),
                t.node_count(),
                t.allocated_bytes()
            ),
        ),
        Index::Fqa(t) => (
            ",build_ns,build_evaluations,index_bytes,levels,candidates",
            format!(
                ",{build_ns},{},{},{}",
                t.build_evaluations(),
                t.allocated_bytes(),
                t.level_count()
            ),
        ),
        Index::Fqt(t) => (
            concat!(
                ",build_ns,build_evaluations,nodes,index_bytes,levels,",
                "pruned_branches,pivot_evaluations,pivot_reuses,leaf_evaluations,leaf_reuses"
            ),
            format!(
                ",{build_ns},{},{},{},{}",
                t.build_evaluations(),
                t.node_count(),
                t.allocated_bytes(),
                t.level_count()
            ),
        ),
    };
    writeln!(
        output,
        "query_id,rank,item_id,word,distance,elapsed_ns,evaluations,load_ns{extra}"
    )?;
    for (i, line) in io::stdin().lock().lines().enumerate() {
        let query = line?;
        let id = i + 1;
        let start = Instant::now();
        // Terminar la medición antes de formatear las columnas de diagnóstico.
        let (results, elapsed, extra) = match &index {
            Index::Scan => (
                dictionary.search(&query, mode),
                start.elapsed().as_nanos(),
                String::new(),
            ),
            Index::Filtered => (
                dictionary.filtered_search(&query, mode),
                start.elapsed().as_nanos(),
                String::new(),
            ),
            Index::Perm(index, budget) => {
                let found = index.search(&query, mode, *budget);
                (
                    found.results,
                    start.elapsed().as_nanos(),
                    format!("{index_stats},{},{}", found.candidates, found.reuses),
                )
            }
            Index::Inverted(index, budget) => {
                let found = index.search(&query, mode, *budget);
                (
                    found.results,
                    start.elapsed().as_nanos(),
                    format!("{index_stats},{},{}", found.visited, found.candidates),
                )
            }
            Index::Bkt(tree) => {
                let found = tree.search(&query, mode);
                (
                    found.results,
                    start.elapsed().as_nanos(),
                    format!("{index_stats},{}", found.pruned_branches),
                )
            }
            Index::Fqa(index) => {
                let found = index.search(&query, mode);
                (
                    found.results,
                    start.elapsed().as_nanos(),
                    format!("{index_stats},{}", found.candidates),
                )
            }
            Index::Fqt(tree) => {
                let found = tree.search(&query, mode);
                (
                    found.results,
                    start.elapsed().as_nanos(),
                    format!(
                        "{index_stats},{},{},{},{},{}",
                        found.pruned_branches,
                        found.pivot_evaluations,
                        found.pivot_reuses,
                        found.leaf_evaluations,
                        found.leaf_reuses
                    ),
                )
            }
        };
        let count = results.evaluations;
        if results.hits.is_empty() {
            writeln!(output, "{id},0,,,,{elapsed},{count},{load_ns}{extra}")?;
        }
        for (rank, hit) in results.hits.iter().enumerate() {
            let word = dictionary.word(hit.id).expect("línea del diccionario");
            writeln!(
                output,
                "{id},{},{},{},{},{elapsed},{count},{load_ns}{extra}",
                rank + 1,
                hit.id,
                csv_field(&word),
                hit.distance
            )?;
        }
        output.flush()?;
    }
    Ok(())
}

/// Sin modelo, cada consulta es la línea de un documento y se buscan los más parecidos.
fn documents(
    mut output: impl Write,
    model: Option<Model>,
    k: NonZeroUsize,
    path: &str,
) -> io::Result<()> {
    let text = std::fs::read_to_string(path)?;
    let start = Instant::now();
    let index = DocumentIndex::from_text(&text);
    let similar = model.is_none().then(|| SimilarDocuments::new(&index));
    let build = format!(
        "{},{},{},{},{}",
        start.elapsed().as_nanos(),
        index.allocated_bytes()
            + similar
                .as_ref()
                .map_or(0, SimilarDocuments::allocated_bytes),
        index.len(),
        index.term_count(),
        index.posting_count()
    );
    writeln!(
        output,
        "query_id,rank,doc_id,score,elapsed_ns,visited,matched,build_ns,index_bytes,documents,terms,postings"
    )?;
    for (i, line) in io::stdin().lock().lines().enumerate() {
        let query = line?;
        let start = Instant::now();
        let found = match (&similar, model) {
            (Some(similar), _) => query.parse().ok().and_then(|id| similar.search(id, k)),
            (None, Some(model)) => Some(index.search(&query, model, k)),
            (None, None) => None,
        };
        let found = found.ok_or_else(|| {
            let message = format!("Se requiere un documento entre 1 y {}.", index.len());
            io::Error::new(io::ErrorKind::InvalidInput, message)
        })?;
        let elapsed = start.elapsed().as_nanos();
        let tail = format!("{elapsed},{},{},{build}", found.visited, found.matched);
        if found.hits.is_empty() {
            writeln!(output, "{},0,,,{tail}", i + 1)?;
        }
        for (rank, hit) in found.hits.iter().enumerate() {
            let (id, score) = (hit.id, hit.score);
            writeln!(output, "{},{},{id},{score},{tail}", i + 1, rank + 1)?;
        }
    }
    output.flush()
}

fn copies(
    mut output: impl Write,
    width: NonZeroUsize,
    threshold: f64,
    path: &str,
) -> io::Result<()> {
    let text = std::fs::read_to_string(path)?;
    let start = Instant::now();
    let index = ShingleIndex::from_text(&text, width);
    let build = start.elapsed().as_nanos();
    let start = Instant::now();
    let found = index.pairs(threshold);
    let tail = format!(
        "{},{},{},{build},{},{},{},{}",
        start.elapsed().as_nanos(),
        found.visited,
        found.candidates,
        index.allocated_bytes(),
        index.len(),
        index.shingle_count(),
        index.posting_count()
    );
    writeln!(
        output,
        "first_id,second_id,jaccard,copy,elapsed_ns,visited,candidates,build_ns,index_bytes,documents,shingles,postings"
    )?;
    if found.pairs.is_empty() {
        writeln!(output, "0,0,,,{tail}")?;
    }
    for p in &found.pairs {
        let copy = u8::from(p.copy);
        writeln!(
            output,
            "{},{},{},{copy},{tail}",
            p.first, p.second, p.jaccard
        )?;
    }
    output.flush()
}

fn minhash(
    mut output: impl Write,
    width: NonZeroUsize,
    threshold: f64,
    bands: NonZeroUsize,
    rows: NonZeroUsize,
    path: &str,
) -> io::Result<()> {
    let text = std::fs::read_to_string(path)?;
    let start = Instant::now();
    let index = MinHashIndex::from_text(&text, width, bands, rows);
    let build = start.elapsed().as_nanos();
    let start = Instant::now();
    let found = index.pairs(threshold);
    let tail = format!(
        "{},{},{build},{},{}",
        start.elapsed().as_nanos(),
        found.candidates,
        index.allocated_bytes(),
        index.len()
    );
    writeln!(
        output,
        "first_id,second_id,jaccard,copy,elapsed_ns,candidates,build_ns,index_bytes,documents"
    )?;
    if found.pairs.is_empty() {
        writeln!(output, "0,0,,,{tail}")?;
    }
    for p in &found.pairs {
        let (copy, jaccard) = (u8::from(p.copy), p.jaccard);
        writeln!(output, "{},{},{jaccard},{copy},{tail}", p.first, p.second)?;
    }
    output.flush()
}

/// Construye grafos sobre los mismos vectores y repite las consultas con cada presupuesto.
fn graphs(
    mut output: impl Write,
    plan: &GraphPlan,
    degrees: &[NonZeroUsize],
    k: NonZeroUsize,
    budgets: &[NonZeroUsize],
    path: &str,
) -> io::Result<()> {
    let index = DocumentIndex::from_text(&std::fs::read_to_string(path)?);
    let similar = SimilarDocuments::new(&index);
    let queries = io::stdin().lock().lines().collect::<Result<Vec<_>, _>>()?;
    let start = Instant::now();
    let space = VectorSpace::new(&similar);
    writeln!(
        output,
        "graph,budget,query_id,rank,doc_id,score,elapsed_ns,evaluations,graph_ns,links,index_bytes,neighbors_ns,documents"
    )?;
    let mut measure = |name: String, neighbors: u128, (graph, elapsed): (Graph, u128)| {
        let fixed = format!(
            "{elapsed},{},{},{neighbors},{}",
            graph.link_count(),
            space.allocated_bytes() + graph.allocated_bytes(),
            index.len()
        );
        for budget in budgets {
            for (i, query) in queries.iter().enumerate() {
                let start = Instant::now();
                let found = graph.search(query, k, *budget);
                let elapsed = start.elapsed().as_nanos();
                let head = format!("{name},{budget},{}", i + 1);
                let tail = format!("{elapsed},{},{fixed}", found.evaluations);
                if found.hits.is_empty() {
                    writeln!(output, "{head},0,,,{tail}")?;
                }
                for (rank, hit) in found.hits.iter().enumerate() {
                    writeln!(
                        output,
                        "{head},{},{},{},{tail}",
                        rank + 1,
                        hit.id,
                        hit.score
                    )?;
                }
            }
        }
        output.flush()
    };
    match plan {
        GraphPlan::Neighbors(candidates) => {
            let near = Neighborhoods::new(&space, &similar, *candidates);
            let elapsed = start.elapsed().as_nanos();
            measure("hsp".to_string(), elapsed, timed(|| near.half_space()))?;
            for degree in degrees {
                measure(
                    format!("knn-{degree}"),
                    elapsed,
                    timed(|| near.nearest(*degree)),
                )?;
            }
        }
        GraphPlan::SmallWorld { visits, shuffled } => {
            let mut order: Vec<u32> = (0..index.len() as u32).collect();
            if *shuffled {
                shuffle(&mut order);
            }
            for degree in degrees {
                for visits in visits {
                    let graph = timed(|| space.small_world(&order, *degree, *visits));
                    measure(format!("nsw-{degree}-{visits}"), 0, graph)?;
                }
            }
        }
    }
    Ok(())
}

/// Resultado de una tarea y su duración en nanosegundos.
fn timed<T>(task: impl FnOnce() -> T) -> (T, u128) {
    let start = Instant::now();
    let result = task();
    (result, start.elapsed().as_nanos())
}

enum GraphPlan {
    /// HSP y k-NN entre los candidatos más parecidos de cada documento.
    Neighbors(NonZeroUsize),
    /// NSW con cada número de visitas por inserción.
    SmallWorld {
        visits: Vec<NonZeroUsize>,
        shuffled: bool,
    },
}

/// Mezcla de Fisher y Yates con una semilla fija, para poder repetir la construcción.
fn shuffle(order: &mut [u32]) {
    let mut state = 1729u64;
    for i in (1..order.len()).rev() {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        order.swap(i, (state % (i as u64 + 1)) as usize);
    }
}

/// Enteros positivos separados por comas.
fn list(text: &str) -> Option<Vec<NonZeroUsize>> {
    text.split(',').map(|part| part.parse().ok()).collect()
}

fn vectors(
    mut output: impl Write,
    tree: bool,
    projection: Projection,
    dims: NonZeroUsize,
    k: NonZeroUsize,
    path: &str,
) -> io::Result<()> {
    let index = DocumentIndex::from_text(&std::fs::read_to_string(path)?);
    let vectors = SimilarDocuments::new(&index).project(projection, dims);
    let start = Instant::now();
    let tree = tree.then(|| KdTree::new(&vectors));
    let build = format!(
        "{},{},{},{},{}",
        start.elapsed().as_nanos(),
        vectors.allocated_bytes() + tree.as_ref().map_or(0, KdTree::allocated_bytes),
        index.len(),
        vectors.len(),
        tree.as_ref().map_or(0, KdTree::node_count)
    );
    writeln!(
        output,
        "query_id,rank,doc_id,distance,elapsed_ns,evaluations,build_ns,index_bytes,documents,vectors,nodes"
    )?;
    for (i, line) in io::stdin().lock().lines().enumerate() {
        let id = line?
            .parse()
            .ok()
            .filter(|id| (1..=index.len()).contains(id));
        let id = id.ok_or_else(|| {
            let message = format!("Se requiere un documento entre 1 y {}.", index.len());
            io::Error::new(io::ErrorKind::InvalidInput, message)
        })?;
        let start = Instant::now();
        let found = match &tree {
            Some(tree) => tree.search(id, k),
            None => vectors.scan(id, k),
        };
        let tail = format!(
            "{},{},{build}",
            start.elapsed().as_nanos(),
            found.evaluations
        );
        if found.hits.is_empty() {
            writeln!(output, "{},0,,,{tail}", i + 1)?;
        }
        for (rank, hit) in found.hits.iter().enumerate() {
            let (id, distance) = (hit.id, hit.distance);
            writeln!(output, "{},{},{id},{distance},{tail}", i + 1, rank + 1)?;
        }
    }
    output.flush()
}

fn main() -> ExitCode {
    let args: Vec<_> = env::args().skip(1).collect();
    let mut output = io::BufWriter::new(io::stdout().lock());
    let (method, rest) = match args.as_slice() {
        [flag, tail @ ..] if flag == "--filtrado" => (Method::Filtered, tail),
        [flag, tail @ ..] if flag == "--bkt" => (Method::Bkt, tail),
        [flag, size, tail @ ..] if flag == "--fqt" => {
            let Ok(capacity) = size.parse() else {
                eprintln!("La capacidad de hoja del FQT debe ser un entero positivo.");
                return ExitCode::from(2);
            };
            (Method::Fqt(capacity), tail)
        }
        [flag, size, tail @ ..] if flag == "--fhfqt" => {
            let Ok(height) = size.parse() else {
                eprintln!("La altura del FHFQT debe ser un entero no negativo.");
                return ExitCode::from(2);
            };
            (Method::Fhfqt(height), tail)
        }
        [flag, size, tail @ ..] if flag == "--fqa" => {
            let Ok(height) = size.parse() else {
                eprintln!("La altura del FQA debe ser un entero no negativo.");
                return ExitCode::from(2);
            };
            (Method::Fqa(height), tail)
        }
        [flag, count, budget, tail @ ..] if flag == "--permutantes" => {
            let (Ok(p), Ok(b)) = (count.parse(), budget.parse()) else {
                eprintln!("Se requieren cantidades positivas de permutantes y candidatos.");
                return ExitCode::from(2);
            };
            (Method::Perm(p, b), tail)
        }
        [flag, count, nearest, budget, tail @ ..] if flag == "--invertido" => {
            let (Ok(m), Ok(k), Ok(b)) = (count.parse(), nearest.parse(), budget.parse()) else {
                eprintln!(
                    "Se requieren tres enteros positivos, referencias, cercanas y candidatos."
                );
                return ExitCode::from(2);
            };
            (Method::Inverted(m, k, b), tail)
        }
        _ => (Method::Scan, args.as_slice()),
    };
    let result = match rest {
        [cmd, ids @ ..]
            if matches!(method, Method::Scan)
                && cmd == "demo"
                && !ids.is_empty()
                && ids.iter().all(|s| !s.trim().is_empty()) =>
        {
            demo(&mut output, ids)
        }
        [cmd, model, k, path] if cmd == "documentos" && matches!(method, Method::Scan) => {
            let model = match model.as_str() {
                "tfidf" => Some(Model::TfIdf),
                "bm25" => Some(Model::Bm25),
                _ => None,
            };
            let (Some(model), Ok(k)) = (model, k.parse()) else {
                eprintln!("Se requiere tfidf o bm25 y un k entero ≥ 1.");
                return ExitCode::from(2);
            };
            documents(&mut output, Some(model), k, path)
        }
        [cmd, width, threshold, path] if cmd == "copias" && matches!(method, Method::Scan) => {
            let (Ok(width), Ok(threshold)) = (width.parse(), threshold.parse::<f64>()) else {
                eprintln!("Se requiere un W entero ≥ 1 y un umbral entre 0 y 1.");
                return ExitCode::from(2);
            };
            if !(threshold > 0.0 && threshold <= 1.0) {
                eprintln!("El umbral debe ser mayor que 0 y a lo sumo 1.");
                return ExitCode::from(2);
            }
            copies(&mut output, width, threshold, path)
        }
        [cmd, width, threshold, bands, rows, path]
            if cmd == "minhash" && matches!(method, Method::Scan) =>
        {
            let (Ok(width), Ok(threshold), Ok(bands), Ok(rows)) = (
                width.parse(),
                threshold.parse::<f64>(),
                bands.parse::<NonZeroUsize>(),
                rows.parse::<NonZeroUsize>(),
            ) else {
                eprintln!("Se requieren W, BANDAS y FILAS enteros ≥ 1 y un umbral entre 0 y 1.");
                return ExitCode::from(2);
            };
            let size = bands.get().checked_mul(rows.get());
            if !(threshold > 0.0 && threshold <= 1.0 && size.is_some_and(|size| size <= 4096)) {
                eprintln!(
                    "El umbral debe ser mayor que 0 y a lo sumo 1, y la firma a lo sumo 4096."
                );
                return ExitCode::from(2);
            }
            minhash(&mut output, width, threshold, bands, rows, path)
        }
        [cmd, candidates, degrees, k, budgets, path]
            if cmd == "grafos" && matches!(method, Method::Scan) =>
        {
            let (Ok(candidates), Some(degrees), Ok(k), Some(budgets)) =
                (candidates.parse(), list(degrees), k.parse(), list(budgets))
            else {
                eprintln!(
                    "Se requieren enteros ≥ 1. GRADOS y PRESUPUESTOS admiten varios separados por comas."
                );
                return ExitCode::from(2);
            };
            let plan = GraphPlan::Neighbors(candidates);
            graphs(&mut output, &plan, &degrees, k, &budgets, path)
        }
        [cmd, degrees, visits, order, k, budgets, path]
            if cmd == "nsw" && matches!(method, Method::Scan) =>
        {
            let shuffled = match order.as_str() {
                "orden" => Some(false),
                "azar" => Some(true),
                _ => None,
            };
            let (Some(degrees), Some(visits), Some(shuffled), Ok(k), Some(budgets)) = (
                list(degrees),
                list(visits),
                shuffled,
                k.parse(),
                list(budgets),
            ) else {
                eprintln!(
                    "Se requieren orden o azar y enteros ≥ 1. ENLACES, VISITAS y PRESUPUESTOS admiten varios separados por comas."
                );
                return ExitCode::from(2);
            };
            let plan = GraphPlan::SmallWorld { visits, shuffled };
            graphs(&mut output, &plan, &degrees, k, &budgets, path)
        }
        [cmd, how, projection, dims, k, path]
            if cmd == "vectores" && matches!(method, Method::Scan) =>
        {
            let tree = match how.as_str() {
                "barrido" => Some(false),
                "kdtree" => Some(true),
                _ => None,
            };
            let projection = match projection.as_str() {
                "terminos" => Some(Projection::Terms),
                "dispersion" => Some(Projection::Hashing),
                _ => None,
            };
            let (Some(tree), Some(projection), Ok(dims), Ok(k)) =
                (tree, projection, dims.parse(), k.parse())
            else {
                eprintln!(
                    "Se requiere barrido o kdtree, terminos o dispersion, y D y K enteros ≥ 1."
                );
                return ExitCode::from(2);
            };
            vectors(&mut output, tree, projection, dims, k, path)
        }
        [cmd, k, path] if cmd == "parecidos" && matches!(method, Method::Scan) => {
            let Ok(k) = k.parse() else {
                eprintln!("Se requiere un k entero ≥ 1.");
                return ExitCode::from(2);
            };
            documents(&mut output, None, k, path)
        }
        [cmd, value, path] if cmd == "radio" || cmd == "knn" => {
            let mode = if cmd == "radio" {
                value.parse().ok().map(Search::Radius)
            } else {
                value.parse().ok().map(Search::Nearest)
            };
            let Some(mode) = mode else {
                eprintln!("Se requiere un radio entero ≥ 0 o un k entero ≥ 1.");
                return ExitCode::from(2);
            };
            search(&mut output, mode, path, method)
        }
        _ => {
            eprintln!(
                "Uso: proximidad [--filtrado | --bkt | --fqt CAPACIDAD | --fhfqt ALTURA | --fqa ALTURA | --permutantes P B | --invertido M K B] (radio R | knn K) DICCIONARIO < consultas.txt\n     proximidad documentos (tfidf | bm25) K DOCUMENTOS < consultas.txt\n     proximidad parecidos K DOCUMENTOS < lineas.txt\n     proximidad copias W UMBRAL DOCUMENTOS\n     proximidad minhash W UMBRAL BANDAS FILAS DOCUMENTOS\n     proximidad grafos CANDIDATOS GRADOS K PRESUPUESTOS DOCUMENTOS < consultas.txt\n     proximidad nsw ENLACES VISITAS (orden | azar) K PRESUPUESTOS DOCUMENTOS < consultas.txt\n     proximidad vectores (barrido | kdtree) (terminos | dispersion) D K DOCUMENTOS < lineas.txt\n     proximidad demo ID [ID ...]"
            );
            return ExitCode::from(2);
        }
    };
    match result.and_then(|_| output.flush()) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) if error.kind() == io::ErrorKind::InvalidInput => {
            eprintln!("{error}");
            ExitCode::from(2)
        }
        Err(error) => {
            eprintln!("Error de entrada o salida: {error}");
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn emits_one_header_and_two_rows_per_query_in_order() {
        let mut out = Vec::new();
        demo(&mut out, &["uno".into(), "niño".into()]).unwrap();
        assert_eq!(
            String::from_utf8(out).unwrap(),
            format!(
                "{HEADER}\nuno,1,doc-a,0,0,0\nuno,2,doc-b,1,0,0\nniño,1,doc-a,0,0,0\nniño,2,doc-b,1,0,0\n"
            )
        );
    }

    #[test]
    fn escapes_quotes_and_line_breaks() {
        assert_eq!(csv_field("a,\"b\"\nc"), "\"a,\"\"b\"\"\nc\"");
    }

    #[test]
    fn reports_write_errors() {
        let mut tiny = [0u8; 1];
        assert!(demo(&mut tiny[..], &["uno".into()]).is_err());
    }
}
