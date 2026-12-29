use axum::{
    Router,
    routing::{get, post},
};
use std::net::SocketAddr;
use tower_http::compression::CompressionLayer;
use tracing::info;

use parser::config::CONFIG;
use parser::handlers::{check_demo, parse_demo};

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt::init();

    let app = Router::new()
        .route("/parse", post(parse_demo))
        .route("/check-demo/{match_id}", get(check_demo))
        .layer(CompressionLayer::new());

    let addr = SocketAddr::from(([0, 0, 0, 0], CONFIG.port));
    info!("listening on {}", addr);

    let listener = tokio::net::TcpListener::bind(addr).await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
