//! MCP server: tools `search_law` and `ask_law`, with the same JSON contract as the Python server.

use std::sync::Arc;

use rmcp::handler::server::wrapper::{Json, Parameters};
use rmcp::{ErrorData, tool, tool_router};
use schemars::JsonSchema;
use serde::{Deserialize, Serialize};

use crate::assistant::LawAssistant;
use crate::domain::{Answer, SearchHit};
use crate::gemini::GeminiClient;
use crate::pg::PgStore;

pub type Assistant = LawAssistant<GeminiClient, PgStore, GeminiClient>;

#[derive(Deserialize, JsonSchema)]
pub struct QuestionParams {
    /// Question in Portuguese about LGPD, LAI or Marco Civil da Internet.
    pub question: String,
}

#[derive(Serialize, JsonSchema, Debug, PartialEq)]
pub struct ArticleHit {
    #[serde(rename = "ref")]
    pub reference: String,
    pub law_id: String,
    pub article: String,
    pub score: f64,
    pub text: String,
    pub source_url: String,
}

#[derive(Serialize, JsonSchema, Debug, PartialEq)]
pub struct SearchResult {
    pub results: Vec<ArticleHit>,
}

#[derive(Serialize, JsonSchema, Debug, PartialEq)]
pub struct Citation {
    #[serde(rename = "ref")]
    pub reference: String,
    pub source_url: String,
}

#[derive(Serialize, JsonSchema, Debug, PartialEq)]
pub struct AnswerResult {
    pub answer: String,
    pub refused: bool,
    pub citations: Vec<Citation>,
}

pub fn present_hits(hits: &[SearchHit]) -> SearchResult {
    SearchResult {
        results: hits
            .iter()
            .map(|h| ArticleHit {
                reference: h.article.reference(),
                law_id: h.article.law_id.clone(),
                article: h.article.number.clone(),
                score: (h.score * 1000.0).round() / 1000.0,
                text: h.article.text.clone(),
                source_url: h.article.source_url.clone(),
            })
            .collect(),
    }
}

pub fn present_answer(answer: &Answer) -> AnswerResult {
    AnswerResult {
        answer: answer.text.clone(),
        refused: answer.refused,
        citations: answer
            .citations
            .iter()
            .map(|a| Citation { reference: a.reference(), source_url: a.source_url.clone() })
            .collect(),
    }
}

fn internal(error: anyhow::Error) -> ErrorData {
    ErrorData::internal_error(error.to_string(), None)
}

#[derive(Clone)]
pub struct LawServer {
    assistant: Arc<Assistant>,
}

impl LawServer {
    pub fn new(assistant: Assistant) -> Self {
        LawServer { assistant: Arc::new(assistant) }
    }
}

#[tool_router(server_handler)]
impl LawServer {
    #[tool(description = "Find the articles most related to a question, with similarity scores and official links.")]
    async fn search_law(&self, Parameters(p): Parameters<QuestionParams>) -> Result<Json<SearchResult>, ErrorData> {
        let hits = self.assistant.retrieve(&p.question).await.map_err(internal)?;
        Ok(Json(present_hits(&hits)))
    }

    #[tool(description = "Answer a question using only the retrieved articles, with citations, or refuse.")]
    async fn ask_law(&self, Parameters(p): Parameters<QuestionParams>) -> Result<Json<AnswerResult>, ErrorData> {
        let answer = self.assistant.ask(&p.question).await.map_err(internal)?;
        Ok(Json(present_answer(&answer)))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::domain::Article;
    use serde_json::json;

    fn a7() -> Article {
        Article { law_id: "lgpd".into(), number: "7".into(), text: "Art. 7º ...".into(), source_url: "u#art7".into() }
    }

    #[test]
    fn hits_serialize_like_the_python_presenter() {
        let value = serde_json::to_value(present_hits(&[SearchHit { article: a7(), score: 0.81234 }])).unwrap();
        assert_eq!(
            value,
            json!({"results": [{"ref": "lgpd:art-7", "law_id": "lgpd", "article": "7", "score": 0.812,
                                 "text": "Art. 7º ...", "source_url": "u#art7"}]})
        );
    }

    #[test]
    fn answers_serialize_like_the_python_presenter() {
        let answer = Answer { text: "Pode [lgpd:art-7].".into(), citations: vec![a7()], refused: false };
        assert_eq!(
            serde_json::to_value(present_answer(&answer)).unwrap(),
            json!({"answer": "Pode [lgpd:art-7].", "refused": false,
                   "citations": [{"ref": "lgpd:art-7", "source_url": "u#art7"}]})
        );
    }
}
