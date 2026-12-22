//! Contrato de transporte de la fase 0. No ejecuta búsquedas.
#![forbid(unsafe_code)]

use std::env;
use std::io::{self, Write};
use std::process::ExitCode;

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

fn main() -> ExitCode {
    let args: Vec<_> = env::args().skip(1).collect();
    if args.len() < 2 || args[0] != "demo" || args[1..].iter().any(|s| s.trim().is_empty()) {
        eprintln!("Uso: proximidad demo ID [ID ...]");
        return ExitCode::from(2);
    }
    match demo(io::stdout().lock(), &args[1..]) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("Error de escritura: {error}");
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
