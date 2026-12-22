//! Búsqueda exhaustiva o con BKT por líneas UTF-8 y demostración del transporte.
#![forbid(unsafe_code)]

use proximidad::{BkTree, Dictionary, Search};
use std::env;
use std::io::{self, BufRead, Write};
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

fn search(mut output: impl Write, mode: Search, path: &str, indexed: bool) -> io::Result<()> {
    let start = Instant::now();
    let dictionary = Dictionary::from_text(&std::fs::read_to_string(path)?);
    let load_ns = start.elapsed().as_nanos();
    let start = Instant::now();
    let tree = indexed.then(|| BkTree::new(&dictionary));
    let build_ns = start.elapsed().as_nanos();
    let index_stats = tree.as_ref().map(|t| {
        format!(
            ",{build_ns},{},{},{}",
            t.build_evaluations(),
            t.node_count(),
            t.allocated_bytes()
        )
    });
    let extra = if indexed {
        ",build_ns,build_evaluations,nodes,index_bytes,pruned_branches"
    } else {
        ""
    };
    writeln!(
        output,
        "query_id,rank,item_id,word,distance,elapsed_ns,evaluations,load_ns{extra}"
    )?;
    for (i, line) in io::stdin().lock().lines().enumerate() {
        let query = line?;
        let id = i + 1;
        let start = Instant::now();
        let (results, pruned) = match &tree {
            Some(tree) => {
                let found = tree.search(&query, mode);
                (found.results, found.pruned_branches)
            }
            None => (dictionary.search(&query, mode), 0),
        };
        let elapsed = start.elapsed().as_nanos();
        let count = results.evaluations;
        let extra = match &index_stats {
            Some(stats) => format!("{stats},{pruned}"),
            None => String::new(),
        };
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

fn main() -> ExitCode {
    let args: Vec<_> = env::args().skip(1).collect();
    let mut output = io::BufWriter::new(io::stdout().lock());
    let indexed = args.first().is_some_and(|arg| arg == "--bkt");
    let result = match &args[usize::from(indexed)..] {
        [cmd, ids @ ..]
            if !indexed
                && cmd == "demo"
                && !ids.is_empty()
                && ids.iter().all(|s| !s.trim().is_empty()) =>
        {
            demo(&mut output, ids)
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
            search(&mut output, mode, path, indexed)
        }
        _ => {
            eprintln!(
                "Uso: proximidad [--bkt] (radio R | knn K) DICCIONARIO < consultas.txt\n     proximidad demo ID [ID ...]"
            );
            return ExitCode::from(2);
        }
    };
    match result.and_then(|_| output.flush()) {
        Ok(()) => ExitCode::SUCCESS,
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
