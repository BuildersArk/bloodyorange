use std::collections::HashMap;
use std::io::{self, Read, Write};

fn main() -> io::Result<()> {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text)?;
    let mut counts: HashMap<&str, u64> = HashMap::new();
    for line in text.lines() {
        for w in line.split(' ').filter(|w| !w.is_empty()) {
            *counts.entry(w).or_insert(0) += 1;
        }
    }
    let mut rows: Vec<_> = counts.into_iter().collect();
    rows.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    let mut out = io::BufWriter::new(io::stdout().lock());
    for (w, n) in rows {
        writeln!(out, "{w} {n}")?;
    }
    out.flush()
}
