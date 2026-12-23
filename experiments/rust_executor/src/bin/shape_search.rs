//! Experimental shape enumeration over the Python matcher's supplied tie blocks.
#![forbid(unsafe_code)]

use std::fmt::Write as _;
use std::io::{self, BufRead, BufWriter, Read, Write};
use std::ops::Range;

const MAX_REQUEST_BYTES: usize = 65_536;
const MAX_NODES: usize = 512;
const MAX_DEPTH: usize = 64;
const MAX_ARRANGEMENTS: usize = 4096;

struct Node {
    count: usize,
    kind: Kind,
}

enum Kind {
    Slot(usize),
    Number(String),
    Branch(Branch),
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Syntax {
    Relation,
    Call,
    Operator,
}

struct Branch {
    syntax: Syntax,
    head: String,
    children: Vec<Child>,
    local_count: usize,
    // Concatenated position permutations, in Python product order. Empty
    // when only the identity order is allowed. MAX_NODES fits in u16.
    orders: Vec<u16>,
}

struct Child {
    node: Node,
    stride: usize,
}

fn decimal(text: &str) -> Option<usize> {
    if text.is_empty() || !text.bytes().all(|byte| byte.is_ascii_digit()) {
        return None;
    }
    text.parse().ok()
}

fn hex_digit(byte: u8) -> Option<u8> {
    match byte {
        b'0'..=b'9' => Some(byte - b'0'),
        b'a'..=b'f' => Some(byte - b'a' + 10),
        _ => None,
    }
}

fn decode_text(hex: &str) -> Option<String> {
    if hex.is_empty() || hex.len() % 2 != 0 {
        return None;
    }
    let mut decoded = Vec::with_capacity(hex.len() / 2);
    for pair in hex.as_bytes().chunks_exact(2) {
        decoded.push(hex_digit(pair[0])? * 16 + hex_digit(pair[1])?);
    }
    String::from_utf8(decoded).ok()
}

fn encode_text(text: &str) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut encoded = String::with_capacity(text.len() * 2);
    for byte in text.bytes() {
        encoded.push(char::from(HEX[usize::from(byte >> 4)]));
        encoded.push(char::from(HEX[usize::from(byte & 15)]));
    }
    encoded
}

fn bounded_product(left: usize, right: usize) -> Option<usize> {
    let count = left.checked_mul(right)?;
    (count <= MAX_ARRANGEMENTS).then_some(count)
}

// Like itertools.permutations on original positions, advancing in
// lexicographic order and resetting to the identity on exhaustion.
fn next_permutation(order: &mut [u16]) -> bool {
    let Some(pivot) = order.windows(2).rposition(|pair| pair[0] < pair[1]) else {
        order.reverse();
        return false;
    };
    let successor = order
        .iter()
        .rposition(|&index| index > order[pivot])
        .unwrap();
    order.swap(pivot, successor);
    order[pivot + 1..].reverse();
    true
}

fn local_orders(arity: usize, runs: &[Range<usize>], count: usize) -> Vec<u16> {
    if count == 1 {
        return Vec::new();
    }
    let mut orders = Vec::with_capacity(arity * count);
    let mut positions: Vec<u16> = (0..arity as u16).collect();
    for _ in 0..count {
        orders.extend_from_slice(&positions);
        // The last run changes fastest, as in Python's itertools.product.
        for run in runs.iter().rev() {
            if next_permutation(&mut positions[run.clone()]) {
                break;
            }
        }
    }
    orders
}

#[derive(Default)]
struct ParseState {
    nodes: usize,
    slots: usize,
}

fn parse_node<'a>(
    fields: &mut impl Iterator<Item = &'a str>,
    state: &mut ParseState,
    depth: usize,
) -> Option<Node> {
    if depth > MAX_DEPTH || state.nodes >= MAX_NODES {
        return None;
    }
    state.nodes += 1;
    let token = fields.next()?;
    let (tag, payload) = token.split_at_checked(1)?;
    match tag {
        "s" => {
            let id = decimal(payload)?;
            if id > state.slots {
                return None;
            }
            if id == state.slots {
                state.slots += 1;
            }
            Some(Node {
                count: 1,
                kind: Kind::Slot(id),
            })
        }
        // The reference already formatted the number. Its text is opaque
        // here, so float/int formatting and overflow stay with Python.
        "n" => Some(Node {
            count: 1,
            kind: Kind::Number(decode_text(payload)?),
        }),
        "r" | "c" | "o" => {
            let syntax = match tag {
                "r" => Syntax::Relation,
                "c" => Syntax::Call,
                _ => Syntax::Operator,
            };
            let (hex_head, lengths) = payload.split_once(':')?;
            let head = decode_text(hex_head)?;
            if syntax == Syntax::Relation && lengths != "1,1" && lengths != "2" {
                return None;
            }
            if syntax != Syntax::Call && lengths.is_empty() {
                return None;
            }

            let mut arity = 0usize;
            let mut local_count = 1;
            let mut runs = Vec::new();
            if !lengths.is_empty() {
                for length in lengths.split(',') {
                    let length = decimal(length)?;
                    let end = arity.checked_add(length)?;
                    if length == 0 || end > MAX_NODES - state.nodes {
                        return None;
                    }
                    for factor in 2..=length {
                        local_count = bounded_product(local_count, factor)?;
                    }
                    if length > 1 {
                        runs.push(arity..end);
                    }
                    arity = end;
                }
            }

            let mut count = local_count;
            let mut children = Vec::with_capacity(arity);
            for _ in 0..arity {
                let node = parse_node(fields, state, depth + 1)?;
                count = bounded_product(count, node.count)?;
                children.push(Child { node, stride: 0 });
            }
            // Child products are the outer loop. Each child's stride is the
            // inner permutation count times all subsequent child counts.
            let mut stride = local_count;
            for child in children.iter_mut().rev() {
                child.stride = stride;
                stride *= child.node.count;
            }

            Some(Node {
                count,
                kind: Kind::Branch(Branch {
                    syntax,
                    head,
                    children,
                    local_count,
                    orders: local_orders(arity, &runs, local_count),
                }),
            })
        }
        _ => None,
    }
}

fn parse_request(line: &str) -> Option<(Node, usize)> {
    let request = line.strip_suffix('\n')?;
    if request.len() > MAX_REQUEST_BYTES || !request.is_ascii() {
        return None;
    }
    let mut fields = request.split(' ');
    if fields.next()? != "v1" {
        return None;
    }
    let count = decimal(fields.next()?)?;
    if !(1..=MAX_ARRANGEMENTS).contains(&count) {
        return None;
    }
    let mut state = ParseState::default();
    let root = parse_node(&mut fields, &mut state, 1)?;
    if root.count != count || fields.next().is_some() {
        return None;
    }
    Some((root, state.slots))
}

struct Rendering {
    text: String,
    indices: Vec<usize>,
    next_slot: usize,
}

impl Rendering {
    fn new(slots: usize) -> Self {
        Self {
            text: String::new(),
            indices: vec![usize::MAX; slots],
            next_slot: 0,
        }
    }

    fn reset(&mut self) {
        self.text.clear();
        self.indices.fill(usize::MAX);
        self.next_slot = 0;
    }

    fn render(&mut self, node: &Node, ordinal: usize) {
        match &node.kind {
            Kind::Number(number) => self.text.push_str(number),
            Kind::Slot(id) => {
                let index = &mut self.indices[*id];
                if *index == usize::MAX {
                    *index = self.next_slot;
                    self.next_slot += 1;
                }
                write!(self.text, "?{index}").expect("writing to a String cannot fail");
            }
            Kind::Branch(branch) => {
                match branch.syntax {
                    Syntax::Relation => (),
                    Syntax::Call => {
                        self.text.push_str(&branch.head);
                        self.text.push('⟨');
                    }
                    Syntax::Operator => {
                        self.text.push_str(&branch.head);
                        self.text.push('(');
                    }
                }
                if branch.local_count == 1 {
                    for (position, child) in branch.children.iter().enumerate() {
                        self.render_child(branch, position, child, ordinal);
                    }
                } else {
                    let arity = branch.children.len();
                    let start = (ordinal % branch.local_count) * arity;
                    for (position, &index) in branch.orders[start..start + arity].iter().enumerate()
                    {
                        self.render_child(
                            branch,
                            position,
                            &branch.children[usize::from(index)],
                            ordinal,
                        );
                    }
                }
                match branch.syntax {
                    Syntax::Relation => (),
                    Syntax::Call => self.text.push('⟩'),
                    Syntax::Operator => self.text.push(')'),
                }
            }
        }
    }

    fn render_child(&mut self, branch: &Branch, position: usize, child: &Child, ordinal: usize) {
        if position > 0 {
            if branch.syntax == Syntax::Relation {
                self.text.push(' ');
                self.text.push_str(&branch.head);
                self.text.push(' ');
            } else {
                self.text.push_str(", ");
            }
        }
        let child_ordinal = if child.node.count == 1 {
            0
        } else {
            (ordinal / child.stride) % child.node.count
        };
        self.render(&child.node, child_ordinal);
    }
}

fn search(root: &Node, slots: usize) -> (usize, String) {
    let mut rendering = Rendering::new(slots);
    rendering.render(root, 0);
    let mut winner = 0;
    let mut least = std::mem::take(&mut rendering.text);
    for ordinal in 1..root.count {
        rendering.reset();
        rendering.render(root, ordinal);
        // For valid UTF-8, byte order agrees with Unicode code point order.
        // Strict inequality retains Python's first minimum even with ties.
        if rendering.text < least {
            winner = ordinal;
            std::mem::swap(&mut rendering.text, &mut least);
        }
    }
    (winner, least)
}

fn stream(mut input: impl BufRead, mut output: impl Write) -> io::Result<()> {
    let mut line = String::new();
    loop {
        line.clear();
        // Allow the LF, plus one extra byte to detect an oversized line.
        if input
            .by_ref()
            .take((MAX_REQUEST_BYTES + 2) as u64)
            .read_line(&mut line)?
            == 0
        {
            return output.flush();
        }
        let (root, slots) = parse_request(&line)
            .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "invalid shape request"))?;
        let (ordinal, text) = search(&root, slots);
        writeln!(
            output,
            "v1 {} {} {}",
            root.count,
            ordinal,
            encode_text(&text)
        )?;
        output.flush()?;
    }
}

fn main() -> io::Result<()> {
    stream(io::stdin().lock(), BufWriter::new(io::stdout().lock()))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn solve(line: &str) -> (usize, String) {
        let (root, slots) = parse_request(line).expect("valid request");
        search(&root, slots)
    }

    #[test]
    fn permutation_positions_follow_python_product_order() {
        let line = "v1 16 o66:2,2 o67:2 n31 n32 o67:2 n33 n34 n35 n36\n";
        let (root, slots) = parse_request(line).unwrap();
        let mut rendering = Rendering::new(slots);
        for (ordinal, expected) in [
            "f(g(1, 2), g(3, 4), 5, 6)",
            "f(g(1, 2), g(3, 4), 6, 5)",
            "f(g(3, 4), g(1, 2), 5, 6)",
            "f(g(3, 4), g(1, 2), 6, 5)",
            "f(g(1, 2), g(4, 3), 5, 6)",
            "f(g(1, 2), g(4, 3), 6, 5)",
            "f(g(4, 3), g(1, 2), 5, 6)",
            "f(g(4, 3), g(1, 2), 6, 5)",
            "f(g(2, 1), g(3, 4), 5, 6)",
            "f(g(2, 1), g(3, 4), 6, 5)",
            "f(g(3, 4), g(2, 1), 5, 6)",
            "f(g(3, 4), g(2, 1), 6, 5)",
            "f(g(2, 1), g(4, 3), 5, 6)",
            "f(g(2, 1), g(4, 3), 6, 5)",
            "f(g(4, 3), g(2, 1), 5, 6)",
            "f(g(4, 3), g(2, 1), 6, 5)",
        ]
        .into_iter()
        .enumerate()
        {
            rendering.reset();
            rendering.render(&root, ordinal);
            assert_eq!(rendering.text, expected, "ordinal {ordinal}");
        }
        assert_eq!(
            local_orders(5, &[1..4], 6),
            [
                0, 1, 2, 3, 4, 0, 1, 3, 2, 4, 0, 2, 1, 3, 4, 0, 2, 3, 1, 4, 0, 3, 1, 2, 4, 0, 3, 2,
                1, 4
            ]
        );
    }

    #[test]
    fn nested_relation_and_repeated_slots_keep_first_winning_ordinal() {
        let result = solve("v1 8 r3d:2 o2b:2 s0 s1 o2b:2 s1 s1\n");
        assert_eq!(result, (5, "+(?0, ?0) = +(?0, ?1)".to_owned()));
        assert_eq!(solve("v1 2 o2b:2 s0 s1\n"), (0, "+(?0, ?1)".to_owned()));
        assert_eq!(solve("v1 2 o2b:2 n31 n31\n"), (0, "+(1, 1)".to_owned()));
    }

    #[test]
    fn placeholders_compare_as_rendered_text() {
        let line = "v1 2 o66:1,1,1,1,1,1,1,1,1,1,1,2 s0 s1 s2 s3 s4 s5 s6 s7 s8 s9 s10 s2 s10\n";
        assert_eq!(
            solve(line),
            (
                1,
                "f(?0, ?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?10, ?2)".to_owned()
            )
        );
    }

    #[test]
    fn utf8_punctuation_and_opaque_number_format_are_preserved() {
        let line = format!(
            "v1 2 r{}:1,1 c{}:2 n{} c{}: o{}:1 n{}\n",
            encode_text("≤"),
            encode_text("Σ"),
            encode_text("1e+06"),
            encode_text("😀"),
            encode_text("−"),
            encode_text("-inf")
        );
        assert_eq!(solve(&line), (0, "Σ⟨1e+06, 😀⟨⟩⟩ ≤ −(-inf)".to_owned()));
        assert_eq!(solve("v1 1 c66:\n"), (0, "f⟨⟩".to_owned()));
        assert_eq!(
            solve("v1 2 o66:2 c7a: cf09f9880:\n"),
            (0, "f(z⟨⟩, 😀⟨⟩)".to_owned())
        );
    }

    #[test]
    fn malformed_requests_are_rejected() {
        for bad in [
            "",
            "\n",
            "v2 1 s0\n",
            "v1 1\n",
            "v1 1 s0",
            "v1 1 s0\r\n",
            "v1 1  s0\n",
            "v1 1 s0 \n",
            "v1\t1 s0\n",
            "v1 1 s0 s0\n",
            "v1 0 s0\n",
            "v1 4097 s0\n",
            "v1 +1 s0\n",
            "v1 -1 s0\n",
            "v1 9999999999999999999999999999 s0\n",
            "v1 2 s0\n",
            "v1 1 s1\n",
            "v1 1 s\n",
            "v1 1 s-1\n",
            "v1 1 s+0\n",
            "v1 1 s４\n",
            "v1 1 c66:2 s0 s2\n",
            "v1 1 n\n",
            "v1 1 n3\n",
            "v1 1 n3A\n",
            "v1 1 n/1\n",
            "v1 1 nff\n",
            "v1 1 nc080\n",
            "v1 1 n😀\n",
            "v1 1 c:\n",
            "v1 1 c66\n",
            "v1 1 c66::\n",
            "v1 1 c66:0\n",
            "v1 1 c66:1, s0\n",
            "v1 1 c66:,1 s0\n",
            "v1 1 c66:-1 s0\n",
            "v1 1 c66:513\n",
            "v1 1 c66:99999999999999999999999999\n",
            "v1 1 c66:1\n",
            "v1 1 c66:2 s0 s1\n",
            "v1 1 o2b:\n",
            "v1 1 r3d:1 s0\n",
            "v1 1 r3d:3 s0 s1 s2\n",
            "v1 1 r3d: s0 s1\n",
            "v1 1 x12\n",
            "v1 1 o66:7 s0 s1 s2 s3 s4 s5 s6\n",
        ] {
            assert!(parse_request(bad).is_none(), "accepted {bad:?}");
        }
    }

    #[test]
    fn bounded_nodes_depth_arrangements_and_request_size() {
        for depth in [MAX_DEPTH, MAX_DEPTH + 1] {
            let line = format!("v1 1 {}s0\n", "c66:1 ".repeat(depth - 1));
            assert_eq!(parse_request(&line).is_some(), depth == MAX_DEPTH);
        }
        for nodes in [MAX_NODES, MAX_NODES + 1] {
            let lengths = vec!["1"; nodes - 1].join(",");
            let children = vec!["s0"; nodes - 1].join(" ");
            let line = format!("v1 1 c66:{lengths} {children}\n");
            assert_eq!(parse_request(&line).is_some(), nodes == MAX_NODES);
        }
        for pairs in [12, 13] {
            let lengths = vec!["2"; pairs].join(",");
            let children = vec!["s0"; pairs * 2].join(" ");
            // Lie about the count of the over-budget tree to exercise recomputation.
            let line = format!("v1 4096 o66:{lengths} {children}\n");
            if pairs == 12 {
                assert_eq!(solve(&line).0, 0);
            } else {
                assert!(parse_request(&line).is_none());
            }
        }

        let max_head = "61".repeat((MAX_REQUEST_BYTES - 12) / 2);
        let max_line = format!("v1 1 c{max_head}:1 n31\n");
        assert_eq!(max_line.len() - 1, MAX_REQUEST_BYTES);
        assert!(parse_request(&max_line).is_some());
        let oversized = format!("v1 1 c{max_head}61:1 n31\n");
        assert!(parse_request(&oversized).is_none());
        assert!(stream(oversized.as_bytes(), Vec::new()).is_err());
    }

    #[test]
    fn stream_flushes_each_result_and_exits_on_invalid_input() {
        #[derive(Default)]
        struct Output {
            bytes: Vec<u8>,
            flushes: usize,
        }
        impl Write for Output {
            fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
                self.bytes.write(buf)
            }
            fn flush(&mut self) -> io::Result<()> {
                self.flushes += 1;
                Ok(())
            }
        }
        let input = b"v1 1 s0\nv1 2 o2b:2 s0 s1\nv1 1 s1\nv1 1 n31\n";
        let mut output = Output::default();
        let error = stream(&input[..], &mut output).unwrap_err();
        assert_eq!(error.kind(), io::ErrorKind::InvalidData);
        assert_eq!(output.bytes, b"v1 1 0 3f30\nv1 2 0 2b283f302c203f3129\n");
        assert_eq!(output.flushes, 2);
        let mut output = Vec::new();
        stream(&b"v1 1 s0\n"[..], &mut output).unwrap();
        assert_eq!(output, b"v1 1 0 3f30\n");
    }
}
