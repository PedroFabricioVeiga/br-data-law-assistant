//! ArticleStore adapter over the same PostgreSQL + pgvector table the Python indexer fills.

use pgvector::Vector;
use tokio_postgres::Client;

use crate::domain::{Article, ArticleStore, SearchHit};

pub struct PgStore {
    client: Client,
    table: String,
}

impl PgStore {
    /// `table` comes from configuration, never from users; it is still validated.
    pub fn new(client: Client, table: &str) -> anyhow::Result<Self> {
        anyhow::ensure!(is_valid_table(table), "invalid table name: {table}");
        Ok(PgStore { client, table: table.to_string() })
    }

    pub fn client(&self) -> &Client {
        &self.client
    }
}

impl ArticleStore for PgStore {
    async fn search(&self, vector: Vec<f32>, k: i64) -> anyhow::Result<Vec<SearchHit>> {
        let sql = format!(
            "SELECT law_id, number, text, source_url, 1 - (embedding <=> $1) AS score \
             FROM {} ORDER BY embedding <=> $1 LIMIT $2",
            self.table
        );
        let rows = self.client.query(&sql, &[&Vector::from(vector), &k]).await?;
        Ok(rows
            .iter()
            .map(|row| SearchHit {
                article: Article {
                    law_id: row.get(0),
                    number: row.get(1),
                    text: row.get(2),
                    source_url: row.get(3),
                },
                score: row.get(4),
            })
            .collect())
    }
}

/// Only lowercase letters and underscores: the name is interpolated into SQL.
pub fn is_valid_table(name: &str) -> bool {
    !name.is_empty() && name.chars().all(|c| c.is_ascii_lowercase() || c == '_')
}

/// Connect and drive the connection on a background task.
pub async fn connect(url: &str) -> anyhow::Result<Client> {
    let (client, connection) = tokio_postgres::connect(url, tokio_postgres::NoTls).await?;
    tokio::spawn(async move {
        if let Err(error) = connection.await {
            eprintln!("postgres connection error: {error}");
        }
    });
    Ok(client)
}

#[cfg(test)]
mod tests {
    use super::*;

    const URL: &str = "postgresql://lawbot:lawbot@localhost:5433/lawbot";

    #[tokio::test]
    async fn search_returns_nearest_articles_first() {
        let Ok(client) = connect(URL).await else {
            eprintln!("skipped: database not running (docker compose up -d)");
            return;
        };
        client
            .batch_execute(
                "CREATE EXTENSION IF NOT EXISTS vector;
                 DROP TABLE IF EXISTS articles_test_rs;
                 CREATE TABLE articles_test_rs (ref text PRIMARY KEY, law_id text, number text, text text,
                                                source_url text, embedding vector(3));
                 INSERT INTO articles_test_rs VALUES
                   ('lgpd:art-1','lgpd','1','a','u1','[1,0,0]'),
                   ('lgpd:art-2','lgpd','2','b','u2','[0,1,0]'),
                   ('lai:art-1','lai','1','c','u3','[0.9,0.1,0]');",
            )
            .await
            .unwrap();
        let store = PgStore::new(client, "articles_test_rs").unwrap();
        let hits = store.search(vec![1.0, 0.0, 0.0], 2).await.unwrap();
        store.client().batch_execute("DROP TABLE articles_test_rs").await.unwrap();
        let refs: Vec<String> = hits.iter().map(|h| h.article.reference()).collect();
        assert_eq!(refs, ["lgpd:art-1", "lai:art-1"]);
        assert!((hits[0].score - 1.0).abs() < 1e-6 && hits[0].score > hits[1].score);
    }

    #[test]
    fn rejects_suspicious_table_names() {
        assert!(is_valid_table("articles"));
        assert!(!is_valid_table("articles; DROP TABLE x"));
        assert!(!is_valid_table(""));
    }
}
