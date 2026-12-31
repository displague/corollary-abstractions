# 0243. One list of trained models

December 31, 2026. Follows [0241](0241-one-shape-for-every-skill.md).

Each trained reader was named in two programs with two different checksums: in
`encoder.rs` and in `scripts/ordinary_native.py`. Changing a reader meant changing
both by hand, and a mistake in one made the session quietly stop using it.

`experiments/rust_executor/src/models.tsv` now names each file once: its job, where
it is kept, its size, both checksums, and a message that only it can answer with
the answer it must give. Rust compiles the list in. Python reads the same list to
put the files beside the library, to write the receipt, and to try each message.

- A file that is missing or changed is still not used. The list cannot be altered
  beside a built program, because it is inside it.
- A new version of a reader is one changed line. A reader for a new job also needs
  its skill, which goes in `skills.rs`.
- The kind judge and the small grammar networks are compiled into the program
  itself, so they have no file to look for and are not on the list.
