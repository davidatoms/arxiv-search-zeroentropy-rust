# arXiv Semantic Search

A powerful command-line tool for semantically searching arXiv papers using the ZeroEntropy Rust SDK.

## Features

- **Semantic Search** - Find papers by meaning, not just keywords
- **Batch Indexing** - Download and index papers by category
- **Fast** - Built in Rust with async operations
- **Smart Caching** - PDFs cached locally to avoid re-downloads
- **Rich Metadata** - Stores authors, dates, categories, summaries

## Installation

```bash
cd arxiv-search
cargo build --release
```

## Setup

Set your ZeroEntropy API key:

```bash
export ZEROENTROPY_API_KEY="your-api-key-here"
```

## Usage

### 1. Index Papers by Category

```bash
# Index 10 AI papers (default)
cargo run -- index --category cs.AI

# Index 50 machine learning papers
cargo run -- index --category cs.LG --limit 50

# Index into a specific collection
cargo run -- index --category cs.CL --limit 20 --collection nlp-papers
```

**Popular arXiv Categories:**
- `cs.AI` - Artificial Intelligence
- `cs.LG` - Machine Learning
- `cs.CL` - Computation and Language (NLP)
- `cs.CV` - Computer Vision
- `cs.RO` - Robotics
- `math.NT` - Number Theory
- `physics.atom-ph` - Atomic Physics
- `q-bio.NC` - Neurons and Cognition

### 2. Search Papers

```bash
# Basic search
cargo run -- search "transformer attention mechanisms"

# Search with custom result limit
cargo run -- search "diffusion models" --limit 20

# Search in specific collection
cargo run -- search "reinforcement learning" --collection my-papers
```

**Example Queries:**
```bash
cargo run -- search "how do transformers work"
cargo run -- search "latest advances in computer vision"
cargo run -- search "graph neural networks for molecules"
cargo run -- search "zero-shot learning techniques"
cargo run -- search "explainable AI methods"
```

### 3. Add Specific Papers

```bash
# Add papers by arXiv ID
cargo run -- add 2301.00001 1706.03762 2010.11929

# Add to specific collection
cargo run -- add 2106.09685 --collection transformers
```

**Famous Paper IDs:**
- `1706.03762` - "Attention Is All You Need" (Original Transformer)
- `2010.11929` - "An Image is Worth 16x16 Words" (Vision Transformer)
- `2005.14165` - "Language Models are Few-Shot Learners" (GPT-3)
- `2106.09685` - "LoRA: Low-Rank Adaptation"

### 4. List Collections

```bash
cargo run -- list
```

## Examples

### Complete Workflow

```bash
# 1. Set API key
export ZEROENTROPY_API_KEY="your-key"

# 2. Index recent AI papers
cargo run -- index --category cs.AI --limit 30

# 3. Search for something specific
cargo run -- search "attention mechanisms in transformers"

# 4. Add a classic paper
cargo run -- add 1706.03762

# 5. Search again with more context
cargo run -- search "how does multi-head attention work"
```

### Building Multiple Collections

```bash
# Build specialized collections
cargo run -- index --category cs.CV --limit 50 --collection vision
cargo run -- index --category cs.LG --limit 50 --collection ml
cargo run -- index --category cs.CL --limit 50 --collection nlp

# Search specific collections
cargo run -- search "object detection" --collection vision
cargo run -- search "language models" --collection nlp
```

## Output Examples

### Indexing
```
Indexing 10 papers from category: cs.AI

[+]  Collection 'arxiv' created

Fetching papers from arXiv API...
[+]  Found 10 papers

[1/10] Attention Is All You Need
       ID: 1706.03762
       [>] Downloading PDF... [+]
       [*] Indexing with ZeroEntropy... [+]

[+] 10 papers successfully indexed in collection 'arxiv'

[i] Try searching:
    cargo run -- search "your query here"
```

### Searching
```
Searching for: "transformer attention mechanisms"

Found 5 results:

1. Attention Is All You Need (Score: 0.8934)
   Authors: Ashish Vaswani, Noam Shazeer, Niki Parmar, ...
   Date: 2017-06-12 | Link: https://arxiv.org/abs/1706.03762

   The dominant sequence transduction models are based on complex 
   recurrent or convolutional neural networks that include an encoder 
   and a decoder. The best performing models also connect the encoder 
   and decoder through an attention mechanism...

────────────────────────────────────────────────────────────────────────────────
```

## Architecture

```
arxiv-search/
├── src/
│   └── main.rs          # Complete CLI application
├── arxiv_cache/         # Downloaded PDFs (created automatically)
├── Cargo.toml
└── README.md
```

## How It Works

1. **Download**: Fetches papers from arXiv API and downloads PDFs
2. **Cache**: Stores PDFs locally to avoid re-downloading
3. **Index**: Sends PDFs to ZeroEntropy for OCR and embedding
4. **Metadata**: Extracts and stores title, authors, date, categories
5. **Search**: Performs semantic search across all indexed papers
6. **Results**: Returns relevant passages with context and metadata

## Performance

- **Indexing**: ~5-10 seconds per paper (including download + OCR)
- **Searching**: <1 second for most queries
- **Storage**: PDFs cached locally, embeddings stored in ZeroEntropy

## Tips

### Best Practices

1. **Start Small**: Index 10-20 papers to test, then scale up
2. **Use Collections**: Organize papers by topic for faster searches
3. **Cache Management**: The `arxiv_cache/` directory can grow large
4. **Specific Queries**: More specific queries get better results
5. **Browse Results**: Check the arXiv links for full papers

### Advanced Queries

```bash
# Conceptual queries work great
cargo run -- search "how to train large language models efficiently"
cargo run -- search "what are the limitations of current vision models"
cargo run -- search "methods for detecting AI-generated text"

# Technical queries
cargo run -- search "implementation details of flash attention"
cargo run -- search "architectural improvements over BERT"
```

## Troubleshooting

### "No results found"
- Make sure you've indexed papers first: `cargo run -- index --category cs.AI`
- Check if you're searching the right collection: `cargo run -- list`

### "Failed to download PDF"
- Some older papers may have different URLs
- Check your internet connection
- The paper might not have a PDF available

### API Key Issues
```bash
# Make sure your key is set
echo $ZEROENTROPY_API_KEY

# Set it if missing
export ZEROENTROPY_API_KEY="your-key"
```

## Future Enhancements

- Filter by date range
- Filter by author
- Export results to JSON/CSV
- Web interface
- Citation graph analysis
- Paper recommendations
- Bulk operations from file

## Built With

- [ZeroEntropy Rust SDK](../zeroentropy-rust) - Semantic search API
- [Tokio](https://tokio.rs/) - Async runtime
- [Clap](https://docs.rs/clap/) - CLI parsing
- [Reqwest](https://docs.rs/reqwest/) - HTTP client
- [Quick-XML](https://docs.rs/quick-xml/) - XML parsing
- [Colored](https://docs.rs/colored/) - Terminal colors

## License

Apache 2.0

## Support

For issues or questions:
- **ZeroEntropy API**: founders@zeroentropy.dev
- **This tool**: Open an issue on GitHub
