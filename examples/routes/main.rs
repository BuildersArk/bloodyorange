//! Shortest driving time between pairs of places on a road map (Dijkstra).
use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::io::{self, Read, Write};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text)?;
    let data = text.split_ascii_whitespace().map(str::parse).collect::<Result<Vec<u64>, _>>()?;
    let (places, roads, trips) = (data[0] as usize, data[1] as usize, data[2] as usize);
    let (road_data, trip_data) = data[3..].split_at(roads * 3);
    let mut near: Vec<Vec<(usize, u64)>> = vec![Vec::new(); places];
    for r in road_data.chunks_exact(3) {
        near[r[0] as usize].push((r[1] as usize, r[2]));
        near[r[1] as usize].push((r[0] as usize, r[2]));
    }

    let mut out = io::BufWriter::new(io::stdout().lock());
    for t in trip_data.chunks_exact(2).take(trips) {
        let (start, end) = (t[0] as usize, t[1] as usize);
        let mut best: Vec<Option<u64>> = vec![None; places];
        let mut queue = BinaryHeap::from([Reverse((0u64, start))]);
        let mut settled = 0;
        while let Some(Reverse((time, place))) = queue.pop() {
            if best[place].is_some() {
                continue;
            }
            best[place] = Some(time);
            settled += 1;
            if place == end {
                break;
            }
            for &(other, seconds) in &near[place] {
                if best[other].is_none() {
                    queue.push(Reverse((time + seconds, other)));
                }
            }
        }
        let answer = best[end].map_or(-1, |t| t as i64);
        writeln!(out, "{start} {end} {answer} {settled}")?;
    }
    out.flush()?;
    Ok(())
}
