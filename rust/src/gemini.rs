//! Gemini REST adapter (embeddings + generation), with the same 429 backoff as Python.

use std::time::Duration;

use serde_json::{Value, json};

use crate::domain::{Embedder, Generator};

#[derive(Clone)]
pub struct GeminiClient {
    pub http: reqwest::Client,
    pub base_url: String,
    pub api_key: String,
    pub embed_model: String,
    pub generate_model: String,
    pub dimensions: u32,
    /// Free-tier quotas are per minute; waits grow until the window resets.
    pub retry_waits: Vec<Duration>,
}

impl GeminiClient {
    pub fn new(api_key: String) -> Self {
        GeminiClient {
            http: reqwest::Client::new(),
            base_url: "https://generativelanguage.googleapis.com/v1beta".into(),
            api_key,
            embed_model: "gemini-embedding-001".into(),
            generate_model: "gemini-3.5-flash-lite".into(),
            dimensions: 768,
            retry_waits: [15, 30, 60, 60, 60].map(Duration::from_secs).to_vec(),
        }
    }

    async fn post(&self, path: &str, body: &Value) -> anyhow::Result<Value> {
        let url = format!("{}/{}", self.base_url, path);
        let mut attempt = 0;
        loop {
            let response = self.http.post(&url).header("x-goog-api-key", &self.api_key).json(body).send().await?;
            let status = response.status();
            if status.as_u16() == 429 && attempt < self.retry_waits.len() {
                tokio::time::sleep(self.retry_waits[attempt]).await;
                attempt += 1;
                continue;
            }
            if !status.is_success() {
                anyhow::bail!("Gemini API error {status} for {path}: {}", response.text().await.unwrap_or_default());
            }
            return Ok(response.json().await?);
        }
    }
}

impl Embedder for GeminiClient {
    async fn embed_query(&self, text: &str) -> anyhow::Result<Vec<f32>> {
        let body = json!({
            "content": {"parts": [{"text": text}]},
            "taskType": "RETRIEVAL_QUERY",
            "outputDimensionality": self.dimensions,
        });
        let response = self.post(&format!("models/{}:embedContent", self.embed_model), &body).await?;
        let values = response["embedding"]["values"]
            .as_array()
            .ok_or_else(|| anyhow::anyhow!("embedding missing in Gemini response"))?;
        Ok(values.iter().filter_map(Value::as_f64).map(|v| v as f32).collect())
    }
}

impl Generator for GeminiClient {
    async fn generate(&self, system: &str, prompt: &str) -> anyhow::Result<String> {
        let body = json!({
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.0},
        });
        let response = self.post(&format!("models/{}:generateContent", self.generate_model), &body).await?;
        let parts = response["candidates"][0]["content"]["parts"].as_array().cloned().unwrap_or_default();
        Ok(parts.iter().filter_map(|p| p["text"].as_str()).collect::<String>())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use wiremock::matchers::{body_partial_json, header, method, path};
    use wiremock::{Mock, MockServer, ResponseTemplate};

    fn client(server: &MockServer) -> GeminiClient {
        GeminiClient { base_url: server.uri(), retry_waits: vec![Duration::ZERO; 2], ..GeminiClient::new("k".into()) }
    }

    #[tokio::test]
    async fn embeds_queries_for_retrieval_with_768_dimensions() {
        let server = MockServer::start().await;
        Mock::given(method("POST"))
            .and(path("/models/gemini-embedding-001:embedContent"))
            .and(header("x-goog-api-key", "k"))
            .and(body_partial_json(json!({"taskType": "RETRIEVAL_QUERY", "outputDimensionality": 768,
                                          "content": {"parts": [{"text": "pergunta"}]}})))
            .respond_with(ResponseTemplate::new(200).set_body_json(json!({"embedding": {"values": [0.5, 0.25]}})))
            .mount(&server)
            .await;
        assert_eq!(client(&server).embed_query("pergunta").await.unwrap(), vec![0.5, 0.25]);
    }

    #[tokio::test]
    async fn generates_with_system_instruction_and_temperature_zero() {
        let server = MockServer::start().await;
        Mock::given(method("POST"))
            .and(path("/models/gemini-3.5-flash-lite:generateContent"))
            .and(body_partial_json(json!({"systemInstruction": {"parts": [{"text": "regras"}]},
                                          "generationConfig": {"temperature": 0.0}})))
            .respond_with(ResponseTemplate::new(200).set_body_json(json!(
                {"candidates": [{"content": {"parts": [{"text": "resposta "}, {"text": "[lgpd:art-7]"}]}}]})))
            .mount(&server)
            .await;
        assert_eq!(client(&server).generate("regras", "p").await.unwrap(), "resposta [lgpd:art-7]");
    }

    #[tokio::test]
    async fn retries_rate_limits_then_succeeds() {
        let server = MockServer::start().await;
        Mock::given(method("POST"))
            .respond_with(ResponseTemplate::new(429))
            .up_to_n_times(2)
            .mount(&server)
            .await;
        Mock::given(method("POST"))
            .respond_with(ResponseTemplate::new(200).set_body_json(json!({"embedding": {"values": [1.0]}})))
            .mount(&server)
            .await;
        assert_eq!(client(&server).embed_query("x").await.unwrap(), vec![1.0]);
    }

    #[tokio::test]
    async fn gives_up_after_the_last_retry_and_does_not_retry_other_errors() {
        let server = MockServer::start().await;
        Mock::given(method("POST")).respond_with(ResponseTemplate::new(429)).mount(&server).await;
        assert!(client(&server).embed_query("x").await.unwrap_err().to_string().contains("429"));

        let server = MockServer::start().await;
        Mock::given(method("POST")).respond_with(ResponseTemplate::new(400)).expect(1).mount(&server).await;
        assert!(client(&server).embed_query("x").await.is_err());
    }
}
