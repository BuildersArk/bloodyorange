//! Requests, server errors and p50/p95/p99 response time for each API endpoint in a log.
use std::collections::HashMap;
use std::io::{self, Read, Write};

#[derive(Default)]
struct Stats {
    times: Vec<u64>,
    errors: u64,
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text)?;
    let mut stats: HashMap<(&str, &str), Stats> = HashMap::new();
    for line in text.lines() {
        let mut f = line.split(' ').skip(1);
        let mut next = || f.next().ok_or("short line");
        let (method, path, status, micros) = (next()?, next()?, next()?, next()?);
        let s = stats.entry((method, path)).or_default();
        s.times.push(micros.parse()?);
        if status >= "500" {
            s.errors += 1;
        }
    }
    let mut rows: Vec<_> = stats.into_iter().collect();
    rows.sort_by_key(|r| r.0);
    let mut out = io::BufWriter::new(io::stdout().lock());
    for ((method, path), mut s) in rows {
        s.times.sort_unstable();
        let t = &s.times;
        let p = |n: usize| t[(t.len() - 1) * n / 100];
        writeln!(out, "{method} {path} {} {} {} {} {} {}", t.len(), s.errors, p(50), p(95), p(99), t[t.len() - 1])?;
    }
    out.flush()?;
    Ok(())
}
