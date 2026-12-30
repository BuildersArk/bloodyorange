//! Build a full-text index, then rank documents for each query with BM25.
use std::collections::HashMap;
use std::io::{self, Read, Write};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text)?;
    let mut lines = text.lines();
    let n_queries: usize = lines.next().ok_or("empty input")?.parse()?;
    let queries: Vec<&str> = lines.by_ref().take(n_queries).collect();

    let mut index: HashMap<&str, Vec<(u32, u32)>> = HashMap::new();
    let mut lengths: Vec<u32> = Vec::new();
    for (id, doc) in lines.enumerate() {
        let id = id as u32;
        let mut n = 0;
        for w in doc.split(' ') {
            n += 1;
            let postings = index.entry(w).or_default();
            match postings.last_mut() {
                Some(last) if last.0 == id => last.1 += 1,
                _ => postings.push((id, 1)),
            }
        }
        lengths.push(n);
    }

    let (k1, b) = (1.2f64, 0.75f64);
    let docs = lengths.len() as f64;
    let average = lengths.iter().map(|n| *n as u64).sum::<u64>() as f64 / docs;
    let mut out = io::BufWriter::new(io::stdout().lock());
    for q in queries {
        let mut scores: HashMap<u32, f64> = HashMap::new();
        for w in q.split(' ') {
            let Some(postings) = index.get(w) else { continue };
            let df = postings.len() as f64;
            let idf = (1.0 + (docs - df + 0.5) / (df + 0.5)).ln();
            for &(id, tf) in postings {
                let tf = tf as f64;
                let norm = tf + k1 * (1.0 - b + b * lengths[id as usize] as f64 / average);
                *scores.entry(id).or_insert(0.0) += idf * tf * (k1 + 1.0) / norm;
            }
        }
        let mut best: Vec<(u32, f64)> = scores.into_iter().collect();
        best.sort_by(|x, y| y.1.total_cmp(&x.1).then(x.0.cmp(&y.0)));
        write!(out, "{q}:")?;
        for (id, s) in best.iter().take(5) {
            write!(out, " {id}={}", (s * 1000.0 + 0.5).floor() as u64)?;
        }
        writeln!(out)?;
    }
    out.flush()?;
    Ok(())
}
