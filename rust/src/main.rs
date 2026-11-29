//! Entry point: an MCP server over stdio. Logs go to stderr; stdout belongs to the protocol.

use br_law_mcp::assistant::LawAssistant;
use br_law_mcp::gemini::GeminiClient;
use br_law_mcp::pg::{PgStore, connect};
use br_law_mcp::server::LawServer;
use rmcp::ServiceExt;
use rmcp::transport::stdio;

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    dotenvy::dotenv().ok(); // finds the repository .env when run from the repo or rust/
    let api_key = std::env::var("GEMINI_API_KEY").map_err(|_| anyhow::anyhow!("GEMINI_API_KEY is not set"))?;
    let database_url = std::env::var("DATABASE_URL")
        .unwrap_or_else(|_| "postgresql://lawbot:lawbot@localhost:5433/lawbot".into());

    let store = PgStore::new(connect(&database_url).await?, "articles")?;
    let gemini = GeminiClient::new(api_key);
    let server = LawServer::new(LawAssistant::new(gemini.clone(), store, gemini));

    eprintln!("br-law-mcp (Rust) ready on stdio");
    server.serve(stdio()).await?.waiting().await?;
    Ok(())
}
