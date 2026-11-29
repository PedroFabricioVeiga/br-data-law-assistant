//! Domain types and ports. No I/O here.

use std::future::Future;

/// The same prompt files the Python implementation loads, compiled in.
pub const SYSTEM: &str = include_str!("../../src/br_law_assistant/prompts/system.txt");
pub const REFUSAL: &str = include_str!("../../src/br_law_assistant/prompts/refusal.txt");
pub const DONT_KNOW: &str = "NAO_SEI";

#[derive(Clone, Debug, PartialEq)]
pub struct Article {
    pub law_id: String,
    pub number: String,
    pub text: String,
    pub source_url: String,
}

impl Article {
    /// Stable identifier used in citations and evals, e.g. "lgpd:art-7".
    pub fn reference(&self) -> String {
        format!("{}:art-{}", self.law_id, self.number)
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct SearchHit {
    pub article: Article,
    pub score: f64,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Answer {
    pub text: String,
    pub citations: Vec<Article>,
    pub refused: bool,
}

impl Answer {
    pub fn refusal() -> Self {
        Answer { text: REFUSAL.to_string(), citations: vec![], refused: true }
    }
}

pub trait Embedder {
    fn embed_query(&self, text: &str) -> impl Future<Output = anyhow::Result<Vec<f32>>> + Send;
}

pub trait ArticleStore {
    fn search(&self, vector: Vec<f32>, k: i64) -> impl Future<Output = anyhow::Result<Vec<SearchHit>>> + Send;
}

pub trait Generator {
    fn generate(&self, system: &str, prompt: &str) -> impl Future<Output = anyhow::Result<String>> + Send;
}
