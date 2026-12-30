use regex::bytes::Regex;
use std::io::{self, Read, Write};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let re = Regex::new(r#"(GET|POST) /api/v[0-9]+/users/[0-9]+ HTTP/1\.1" 5[0-9][0-9] "#)?;
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data)?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    for line in data.split(|b| *b == b'\n') {
        if re.is_match(line) {
            out.write_all(line)?;
            out.write_all(b"\n")?;
        }
    }
    out.flush()?;
    Ok(())
}
