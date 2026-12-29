//! The parser as a library: the server in `main.rs` and the probes in `bin/` use it.

pub mod config;
pub mod demo;
pub mod domain;
pub mod entities;
pub mod handlers;
pub mod replay_parser;
pub mod tracking;
pub mod utils;

pub use replay_parser::parse_replay;
