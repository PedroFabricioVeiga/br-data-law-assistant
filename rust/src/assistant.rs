//! Grounded question answering. Guardrails, in order (same as the Python core):
//! 1. similarity threshold: below `min_score` refuse without calling the model;
//! 2. the model must cite every claim as [law:art-N] or reply NAO_SEI;
//! 3. fail closed: citing an article that was not retrieved, or nothing, is a refusal.

use std::sync::LazyLock;

use regex::Regex;

use crate::domain::{Answer, ArticleStore, DONT_KNOW, Embedder, Generator, SYSTEM, SearchHit};

/// A citation is any [..] containing article refs; the model sometimes adds the
/// paragraph ("[lai:art-16, § 1º]") or groups refs ("[lai:art-14, lai:art-16]").
static BRACKET: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\[([^\[\]]+)\]").unwrap());
static REF: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"[a-z][a-z-]*:art-\d+(?:-[A-Z])?").unwrap());

pub struct LawAssistant<E, S, G> {
    pub embedder: E,
    pub store: S,
    pub generator: G,
    pub k: i64,
    pub min_score: f64,
}

impl<E: Embedder + Sync, S: ArticleStore + Sync, G: Generator + Sync> LawAssistant<E, S, G> {
    pub fn new(embedder: E, store: S, generator: G) -> Self {
        LawAssistant { embedder, store, generator, k: 5, min_score: 0.62 }
    }

    pub async fn retrieve(&self, question: &str) -> anyhow::Result<Vec<SearchHit>> {
        let vector = self.embedder.embed_query(question).await?;
        let hits = self.store.search(vector, self.k).await?;
        Ok(hits.into_iter().filter(|h| h.score >= self.min_score).collect())
    }

    pub async fn ask(&self, question: &str) -> anyhow::Result<Answer> {
        let hits = self.retrieve(question).await?;
        if hits.is_empty() {
            return Ok(Answer::refusal());
        }
        let context = hits
            .iter()
            .map(|h| format!("[{}]\n{}", h.article.reference(), h.article.text))
            .collect::<Vec<_>>()
            .join("\n\n");
        let prompt = format!("Contexto:\n{context}\n\nPergunta: {question}");
        let reply = self.generator.generate(SYSTEM, &prompt).await?;
        Ok(check_reply(&reply, &hits))
    }
}

/// Applies guardrail 3 to a model reply, given the retrieved hits.
pub fn check_reply(reply: &str, hits: &[SearchHit]) -> Answer {
    let reply = reply.trim();
    if reply == DONT_KNOW {
        return Answer::refusal();
    }
    let mut cited: Vec<String> = Vec::new();
    for group in BRACKET.captures_iter(reply) {
        for reference in REF.find_iter(&group[1]) {
            let reference = reference.as_str().to_string();
            if !cited.contains(&reference) {
                cited.push(reference);
            }
        }
    }
    let mut citations = Vec::new();
    for reference in &cited {
        match hits.iter().find(|h| &h.article.reference() == reference) {
            Some(hit) => citations.push(hit.article.clone()),
            None => return Answer::refusal(), // cites something that was not retrieved
        }
    }
    if citations.is_empty() {
        return Answer::refusal();
    }
    Answer { text: reply.to_string(), citations, refused: false }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::domain::{Article, REFUSAL, SYSTEM};
    use std::sync::Mutex;

    fn art(law: &str, number: &str) -> Article {
        Article {
            law_id: law.into(),
            number: number.into(),
            text: format!("Art. {number} texto"),
            source_url: format!("u#{number}"),
        }
    }

    struct FakeEmbedder;
    impl Embedder for FakeEmbedder {
        async fn embed_query(&self, _: &str) -> anyhow::Result<Vec<f32>> {
            Ok(vec![0.0])
        }
    }

    struct FakeStore(Vec<SearchHit>);
    impl ArticleStore for FakeStore {
        async fn search(&self, _: Vec<f32>, k: i64) -> anyhow::Result<Vec<SearchHit>> {
            Ok(self.0.iter().take(k as usize).cloned().collect())
        }
    }

    struct FakeGenerator {
        reply: String,
        prompts: Mutex<Vec<(String, String)>>,
    }
    impl Generator for FakeGenerator {
        async fn generate(&self, system: &str, prompt: &str) -> anyhow::Result<String> {
            self.prompts.lock().unwrap().push((system.into(), prompt.into()));
            Ok(self.reply.clone())
        }
    }

    fn bot(hits: Vec<SearchHit>, reply: &str) -> LawAssistant<FakeEmbedder, FakeStore, FakeGenerator> {
        LawAssistant::new(FakeEmbedder, FakeStore(hits), FakeGenerator { reply: reply.into(), prompts: Mutex::new(vec![]) })
    }

    fn hit(law: &str, number: &str, score: f64) -> SearchHit {
        SearchHit { article: art(law, number), score }
    }

    #[tokio::test]
    async fn refuses_without_calling_the_model_when_nothing_is_relevant() {
        let b = bot(vec![hit("lai", "1", 0.55)], "irrelevant");
        let answer = b.ask("Qual é a capital da França?").await.unwrap();
        assert!(answer.refused);
        assert_eq!(answer.text, REFUSAL);
        assert!(b.generator.prompts.lock().unwrap().is_empty());
    }

    #[tokio::test]
    async fn answers_with_citations_in_order_of_appearance() {
        let b = bot(vec![hit("lgpd", "7", 0.80), hit("lgpd", "11", 0.76)], "Base legal [lgpd:art-7]. Sensíveis [lgpd:art-11].");
        let answer = b.ask("Quando posso tratar dados?").await.unwrap();
        assert!(!answer.refused);
        let refs: Vec<String> = answer.citations.iter().map(|a| a.reference()).collect();
        assert_eq!(refs, ["lgpd:art-7", "lgpd:art-11"]);
    }

    #[tokio::test]
    async fn prompt_has_only_relevant_articles_and_the_shared_system_prompt() {
        let b = bot(vec![hit("lgpd", "7", 0.80), hit("lai", "1", 0.50)], "x [lgpd:art-7]");
        b.ask("Quando posso tratar dados?").await.unwrap();
        let (system, prompt) = b.generator.prompts.lock().unwrap()[0].clone();
        assert_eq!(system, SYSTEM);
        assert!(prompt.contains("[lgpd:art-7]\nArt. 7 texto"));
        assert!(!prompt.contains("Art. 1 texto"));
        assert!(prompt.ends_with("Pergunta: Quando posso tratar dados?"));
    }

    #[test]
    fn dont_know_becomes_a_refusal() {
        assert!(check_reply("NAO_SEI", &[hit("lgpd", "7", 0.8)]).refused);
    }

    #[test]
    fn citing_an_unretrieved_article_is_rejected() {
        assert!(check_reply("[lgpd:art-7] e [lgpd:art-99]", &[hit("lgpd", "7", 0.8)]).refused);
    }

    #[test]
    fn citations_with_paragraph_or_several_refs_in_one_bracket_count() {
        let hits = [hit("lai", "14", 0.75), hit("lai", "16", 0.74)];
        let answer = check_reply("Cabe recurso [lai:art-16, § 1º]. Também [lai:art-14, lai:art-16].", &hits);
        assert!(!answer.refused);
        let refs: Vec<String> = answer.citations.iter().map(|a| a.reference()).collect();
        assert_eq!(refs, ["lai:art-16", "lai:art-14"]);
    }

    #[test]
    fn paragraph_style_citation_of_an_unretrieved_article_is_still_rejected() {
        assert!(check_reply("Ver [lgpd:art-7] e [lgpd:art-99, § 2º].", &[hit("lgpd", "7", 0.8)]).refused);
    }

    #[test]
    fn answer_without_citations_is_rejected() {
        assert!(check_reply("Sim, pode.", &[hit("lgpd", "7", 0.8)]).refused);
    }
}
