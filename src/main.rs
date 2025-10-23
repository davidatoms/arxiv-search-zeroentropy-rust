use clap::{Parser, Subcommand};
use colored::Colorize;
use quick_xml::de::from_str;
use reqwest;
use serde::Deserialize;
use std::collections::HashMap;
use std::fs;
use std::path::Path;
use zeroentropy::{Client, MetadataValue};
use serde_json::Value;

#[derive(Parser)]
#[command(name = "arxiv-search")]
#[command(about = "Semantic search engine for arXiv papers", long_about = None)]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// Download and index arXiv papers by category
    Index {
        /// arXiv category (e.g., cs.AI, cs.LG, cs.CL, math.NT, physics.atom-ph)
        #[arg(short, long)]
        category: String,

        /// Number of papers to download
        #[arg(short, long, default_value = "10")]
        limit: usize,

        /// Collection name
        #[arg(short = 'n', long, default_value = "arxiv")]
        collection: String,
    },

    /// Search indexed papers
    Search {
        /// Search query (natural language)
        query: String,

        /// Number of results
        #[arg(short, long, default_value = "10")]
        limit: u32,

        /// Collection name
        #[arg(short = 'n', long, default_value = "arxiv")]
        collection: String,
    },

    /// Add specific papers by arXiv ID
    Add {
        /// arXiv IDs (e.g., 2301.00001 1706.03762)
        #[arg(required = true)]
        ids: Vec<String>,

        /// Collection name
        #[arg(short = 'n', long, default_value = "arxiv")]
        collection: String,
    },

    /// List all collections
    List,

    /// Search within a specific paper by arXiv ID
    Paper {
        /// arXiv ID (e.g., 2301.00001)
        arxiv_id: String,

        /// Search query within the paper
        query: String,

        /// Number of snippets to return
        #[arg(short, long, default_value = "5")]
        limit: u32,

        /// Collection name
        #[arg(short = 'n', long, default_value = "arxiv")]
        collection: String,
    },
}

// XML structures for arXiv API
#[derive(Debug, Deserialize)]
struct Feed {
    #[serde(rename = "entry", default)]
    entries: Vec<Entry>,
}

#[derive(Debug, Deserialize, Clone)]
struct Entry {
    id: String,
    title: String,
    summary: String,
    published: String,
    #[serde(rename = "author", default)]
    authors: Vec<Author>,
    #[serde(rename = "category", default)]
    categories: Vec<Category>,
}

#[derive(Debug, Deserialize, Clone)]
struct Author {
    name: String,
}

#[derive(Debug, Deserialize, Clone)]
struct Category {
    #[serde(rename = "@term")]
    term: String,
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let cli = Cli::parse();
    let client = Client::from_env()?;

    match cli.command {
        Commands::Index {
            category,
            limit,
            collection,
        } => {
            index_category(&client, &category, limit, &collection).await?;
        }
        Commands::Search {
            query,
            limit,
            collection,
        } => {
            search_papers(&client, &query, limit, &collection).await?;
        }
        Commands::Add { ids, collection } => {
            add_papers(&client, &ids, &collection).await?;
        }
        Commands::List => {
            list_collections(&client).await?;
        }
        Commands::Paper {
            arxiv_id,
            query,
            limit,
            collection,
        } => {
            search_paper(&client, &arxiv_id, &query, limit, &collection).await?;
        }
    }

    Ok(())
}

async fn index_category(
    client: &Client,
    category: &str,
    limit: usize,
    collection: &str,
) -> Result<(), Box<dyn std::error::Error>> {
    println!(
        "\nIndexing {} papers from category: {}\n",
        limit.to_string().bright_yellow(),
        category.bright_green()
    );

    // Create collection
    match client.collections().add(collection).await {
        Ok(_) => println!(
            "{}  Collection '{}' created",
            "✓".bright_green(),
            collection.bright_cyan()
        ),
        Err(zeroentropy::Error::Conflict(_)) => println!(
            "{}  Using existing collection '{}'",
            "✓".bright_green(),
            collection.bright_cyan()
        ),
        Err(e) => return Err(e.into()),
    }

    // Query arXiv API
    println!("\nFetching papers from arXiv API...");
    let url = format!(
        "http://export.arxiv.org/api/query?search_query=cat:{}&start=0&max_results={}&sortBy=submittedDate&sortOrder=descending",
        category, limit
    );

    let http_client = reqwest::Client::new();
    let response = http_client.get(&url).send().await?.text().await?;
    let feed: Feed = from_str(&response)?;

    if feed.entries.is_empty() {
        println!("[!] No papers found for category {}", category);
        return Ok(());
    }

    println!(
        "{}  Found {} papers\n",
        "✓".bright_green(),
        feed.entries.len().to_string().bright_yellow()
    );

    // Create cache directory
    fs::create_dir_all("./arxiv_cache")?;

    // Download and index each paper
    for (i, entry) in feed.entries.iter().enumerate() {
        let arxiv_id = extract_arxiv_id(&entry.id);
        let pdf_url = format!("https://arxiv.org/pdf/{}.pdf", arxiv_id);
        let pdf_path = format!("./arxiv_cache/{}.pdf", arxiv_id);

        println!(
            "{} [{}/{}] {}",
            "━".bright_black(),
            (i + 1).to_string().bright_cyan(),
            feed.entries.len().to_string().bright_cyan(),
            entry.title.trim().bright_white().bold()
        );
        println!("         {}: {}", "ID".bright_black(), arxiv_id.bright_blue());

        // Download PDF if not cached
        if !Path::new(&pdf_path).exists() {
            print!("         [>] {}...", "Downloading PDF".bright_black());
            match http_client.get(&pdf_url).send().await {
                Ok(resp) => {
                    let pdf_bytes = resp.bytes().await?;
                    fs::write(&pdf_path, pdf_bytes)?;
                    println!(" {}", "✓".bright_green());
                }
                Err(e) => {
                    println!(" {} ({})", "✗".bright_red(), e);
                    continue;
                }
            }
        } else {
            println!("         {}  {}", "✓".bright_green(), "Using cached PDF".bright_black());
        }

        // Prepare metadata
        let authors: Vec<String> = entry.authors.iter().map(|a| a.name.clone()).collect();
        let categories: Vec<String> = entry.categories.iter().map(|c| c.term.clone()).collect();

        let mut metadata = HashMap::new();
        metadata.insert(
            "title".to_string(),
            MetadataValue::String(truncate_utf8(&entry.title.trim().to_string(), 1024)),
        );
        metadata.insert(
            "authors".to_string(),
            MetadataValue::String(truncate_utf8(&authors.join(", "), 1024)),
        );
        metadata.insert(
            "published".to_string(),
            MetadataValue::String(entry.published[..10].to_string()),
        );
        metadata.insert(
            "categories".to_string(),
            MetadataValue::String(truncate_utf8(&categories.join(", "), 1024)),
        );
        metadata.insert(
            "arxiv_id".to_string(),
            MetadataValue::String(arxiv_id.to_string()),
        );
        metadata.insert(
            "summary".to_string(),
            MetadataValue::String(truncate_utf8(&entry.summary.trim().to_string(), 1024)),
        );

        // Index with ZeroEntropy
        print!("         [*] {}...", "Indexing with ZeroEntropy".bright_black());
        match client
            .documents()
            .add_pdf_file(
                collection,
                &format!("arxiv_{}.pdf", arxiv_id),
                &pdf_path,
                Some(metadata),
            )
            .await
        {
            Ok(_) => println!(" {}\n", "✓".bright_green()),
            Err(e) => {
                println!(" {} ({})\n", "✗".bright_red(), e);
                continue;
            }
        }
    }

    println!(
        "\n[+] {} papers successfully indexed in collection '{}'\n",
        feed.entries.len().to_string().bright_yellow().bold(),
        collection.bright_cyan()
    );
    println!("[i] Try searching:");
    println!(
        "    {} search \"your query here\"\n",
        "cargo run --".bright_black()
    );

    Ok(())
}

async fn search_papers(
    client: &Client,
    query: &str,
    limit: u32,
    collection: &str,
) -> Result<(), Box<dyn std::error::Error>> {
    println!(
        "\nSearching for: \"{}\"\n",
        query.bright_white().bold()
    );

    let results = client
        .queries()
        .top_snippets(
            collection,
            query,
            limit,
            None,
            Some(true), // include metadata
            Some(true), // precise responses
            None,
        )
        .await?;

    if results.results.is_empty() {
        println!(
            "[!] No results found. Try indexing some papers first:\n"
        );
        println!("    {} index --category cs.AI --limit 20", "cargo run --".bright_black());
        return Ok(());
    }

    println!(
        "Found {} results:\n",
        results.results.len().to_string().bright_yellow().bold()
    );

    // Reverse order so best result (1) is at bottom, closest to prompt
    for (i, result) in results.results.iter().enumerate().rev() {
        let title = get_metadata_string(&result.metadata, "title").unwrap_or("Unknown");
        let authors = get_metadata_string(&result.metadata, "authors").unwrap_or("Unknown");
        let arxiv_id = get_metadata_string(&result.metadata, "arxiv_id").unwrap_or("Unknown");
        let published = get_metadata_string(&result.metadata, "published").unwrap_or("Unknown");

        println!(
            "{}. {} {}",
            (i + 1).to_string().bright_cyan().bold(),
            title.bright_white().bold(),
            format!("(Score: {:.4})", result.score).bright_black()
        );
        println!("   {}: {}", "Authors".bright_black(), authors);
        println!(
            "   {}: {} | {}: https://arxiv.org/abs/{}",
            "Date".bright_black(),
            published,
            "Link".bright_black(),
            arxiv_id.bright_blue().underline()
        );
        println!("\n   {}\n", result.content.trim());
        println!("{}", "─".repeat(80).bright_black());
    }

    Ok(())
}

async fn add_papers(
    client: &Client,
    ids: &[String],
    collection: &str,
) -> Result<(), Box<dyn std::error::Error>> {
    println!(
        "\nAdding {} papers to collection '{}'\n",
        ids.len().to_string().bright_yellow(),
        collection.bright_cyan()
    );

    match client.collections().add(collection).await {
        Ok(_) => println!("{}  Collection created\n", "✓".bright_green()),
        Err(zeroentropy::Error::Conflict(_)) => {
            println!("{}  Using existing collection\n", "✓".bright_green())
        }
        Err(e) => return Err(e.into()),
    }

    fs::create_dir_all("./arxiv_cache")?;

    let http_client = reqwest::Client::new();
    for (i, id) in ids.iter().enumerate() {
        let pdf_url = format!("https://arxiv.org/pdf/{}.pdf", id);
        let pdf_path = format!("./arxiv_cache/{}.pdf", id);

        println!(
            "[{}/{}] Processing {}",
            (i + 1).to_string().bright_cyan(),
            ids.len().to_string().bright_cyan(),
            id.bright_blue()
        );

        if !Path::new(&pdf_path).exists() {
            print!("        [>] Downloading... ");
            match http_client.get(&pdf_url).send().await {
                Ok(resp) => {
                    let pdf_bytes = resp.bytes().await?;
                    fs::write(&pdf_path, pdf_bytes)?;
                    println!("{}", "✓".bright_green());
                }
                Err(e) => {
                    println!("{} ({})", "✗".bright_red(), e);
                    continue;
                }
            }
        }

        print!("        [*] Indexing... ");
        match client
            .documents()
            .add_pdf_file(collection, &format!("arxiv_{}.pdf", id), &pdf_path, None)
            .await
        {
            Ok(_) => println!("{}\n", "✓".bright_green()),
            Err(e) => {
                println!("{} ({})\n", "✗".bright_red(), e);
                continue;
            }
        }
    }

    println!("\n[+] Complete!\n");
    Ok(())
}

async fn list_collections(client: &Client) -> Result<(), Box<dyn std::error::Error>> {
    println!("\nCollections:\n");

    let response = client.collections().get_list().await?;

    if response.collections.is_empty() {
        println!("   No collections found.\n");
        return Ok(());
    }

    for collection in response.collections {
        println!("   • {}", collection.bright_cyan());
    }
    println!();

    Ok(())
}

async fn search_paper(
    client: &Client,
    arxiv_id: &str,
    query: &str,
    limit: u32,
    collection: &str,
) -> Result<(), Box<dyn std::error::Error>> {
    println!(
        "\nSearching paper {} for: \"{}\"\n",
        arxiv_id.bright_blue(),
        query.bright_white().bold()
    );

    // Create a filter for this specific paper
    let mut filter: HashMap<String, Value> = HashMap::new();
    filter.insert(
        "arxiv_id".to_string(),
        Value::String(arxiv_id.to_string()),
    );

    let results = client
        .queries()
        .top_snippets(
            collection,
            query,
            limit,
            Some(filter),
            Some(true), // include metadata
            Some(true), // precise responses
            None,
        )
        .await?;

    if results.results.is_empty() {
        println!(
            "[!] No results found in paper {}\n",
            arxiv_id.bright_blue()
        );
        println!("Make sure the paper is indexed first:");
        println!("    {} add {}\n", "cargo run --".bright_black(), arxiv_id);
        return Ok(());
    }

    let title = get_metadata_string(&results.results[0].metadata, "title").unwrap_or("Unknown");
    let authors = get_metadata_string(&results.results[0].metadata, "authors").unwrap_or("Unknown");
    let published = get_metadata_string(&results.results[0].metadata, "published").unwrap_or("Unknown");

    println!(
        "{} {}",
        "Paper:".bright_black(),
        title.bright_white().bold()
    );
    println!("   {}: {}", "Authors".bright_black(), authors);
    println!(
        "   {}: {} | {}: https://arxiv.org/abs/{}",
        "Date".bright_black(),
        published,
        "Link".bright_black(),
        arxiv_id.bright_blue().underline()
    );
    println!(
        "\nFound {} relevant snippets:\n",
        results.results.len().to_string().bright_yellow().bold()
    );

    // Reverse order so most relevant is at bottom
    for (i, result) in results.results.iter().enumerate().rev() {
        println!(
            "{}. {} {}",
            (i + 1).to_string().bright_cyan().bold(),
            "Snippet".bright_white(),
            format!("(Score: {:.4})", result.score).bright_black()
        );
        println!("\n   {}\n", result.content.trim());
        println!("{}", "─".repeat(80).bright_black());
    }

    Ok(())
}

fn extract_arxiv_id(url: &str) -> String {
    url.split('/').last().unwrap_or(url).to_string()
}

fn get_metadata_string<'a>(
    metadata: &'a Option<HashMap<String, MetadataValue>>,
    key: &str,
) -> Option<&'a str> {
    metadata.as_ref()?.get(key).and_then(|v| match v {
        MetadataValue::String(s) => Some(s.as_str()),
        _ => None,
    })
}

fn truncate_utf8(s: &str, max_bytes: usize) -> String {
    if s.len() <= max_bytes {
        return s.to_string();
    }
    
    let mut end = max_bytes;
    while end > 0 && !s.is_char_boundary(end) {
        end -= 1;
    }
    
    s[..end].to_string()
}
