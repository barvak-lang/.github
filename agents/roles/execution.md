# execution

## Purpose

See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#execution).

## Reference material

- RFC 0010, Rust target for v0.1:
  <https://github.com/barvak-lang/rfcs/blob/develop/text/0010-rust-target-v0-1.md>
- Rust 1.100.1.
- Edition 2024.

## Owns

See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#execution).

## Must pass

- `cargo clippy --all-targets -- -D warnings`

## Never

See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#execution).

- Adds to the barvak-runtime crate a dependency outside the Rust standard
  library, or an allow attribute.

## Stop triggers

None.
