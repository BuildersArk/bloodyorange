use serde::Deserialize;
use std::io::{self, Read, Write};

#[derive(Deserialize)]
#[allow(dead_code)]
struct Rec {
    id: u64,
    ts: u64,
    level: String,
    msg: String,
    lat: u64,
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data)?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    let (mut hits, mut sum) = (0u64, 0u64);
    for line in data.split(|b| *b == b'\n').filter(|l| !l.is_empty()) {
        let r: Rec = serde_json::from_slice(line)?;
        if r.level == "error" && r.lat > 500 {
            hits += 1;
            sum += r.lat;
            writeln!(out, "{} {} {}", r.id, r.lat, r.msg)?;
        }
    }
    writeln!(out, "total {hits} {sum}")?;
    out.flush()?;
    Ok(())
}
