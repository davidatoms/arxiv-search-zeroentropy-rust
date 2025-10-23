# arXiv Search - Quick Start

## Get Started in 3 Minutes

### 1. Set Your API Key

```bash
export ZEROENTROPY_API_KEY="your-api-key-here"
```

### 2. Index Some Papers

```bash
cd /home/david/Excitedtotry/arxiv-search

# Index 5 AI papers (quick test)
cargo run -- index --category cs.AI --limit 5
```

This will:
- Download 5 recent AI papers from arXiv
- Cache PDFs in `./arxiv_cache/`
- Index them with ZeroEntropy (with OCR)
- Store rich metadata (title, authors, date, categories)

### 3. Search!

```bash
# Try some searches
cargo run -- search "attention mechanisms"
cargo run -- search "how do neural networks learn"
cargo run -- search "transformer architecture"
```

## That's It!

You now have a working semantic search engine for arXiv papers.

## What to Try Next

### Index More Papers

```bash
# More AI papers
cargo run -- index --category cs.AI --limit 20

# Machine Learning
cargo run -- index --category cs.LG --limit 30

# NLP papers
cargo run -- index --category cs.CL --limit 20
```

### Add Famous Papers

```bash
# Add the original Transformer paper
cargo run -- add 1706.03762

# Add GPT-3 paper
cargo run -- add 2005.14165

# Add Vision Transformer
cargo run -- add 2010.11929
```

### Advanced Searches

```bash
# Ask questions
cargo run -- search "what is self-attention in transformers"
cargo run -- search "how to fine-tune large language models"
cargo run -- search "comparison of CNN and transformer architectures"

# Get more results
cargo run -- search "reinforcement learning" --limit 20
```

### Multiple Collections

```bash
# Create specialized collections
cargo run -- index --category cs.CV --limit 20 --collection vision
cargo run -- index --category cs.LG --limit 20 --collection ml

# Search specific collections
cargo run -- search "object detection" --collection vision
cargo run -- search "gradient descent" --collection ml

# List all collections
cargo run -- list
```

## Build Release Version (Faster)

```bash
# Build optimized binary
cargo build --release

# Use it directly
./target/release/arxiv-search index --category cs.AI --limit 10
./target/release/arxiv-search search "your query"
```

## Tips

- **Start small**: Index 5-10 papers first to test
- **Be specific**: More specific queries = better results
- **Use collections**: Organize by topic for focused searches
- **Check cache**: PDFs are saved in `arxiv_cache/` - delete to free space

## Common Categories

| Code | Field |
|------|-------|
| `cs.AI` | Artificial Intelligence |
| `cs.LG` | Machine Learning |
| `cs.CL` | NLP / Computational Linguistics |
| `cs.CV` | Computer Vision |
| `cs.RO` | Robotics |
| `cs.CR` | Cryptography |
| `cs.DB` | Databases |
| `math.NT` | Number Theory |
| `physics.comp-ph` | Computational Physics |

Full list: https://arxiv.org/category_taxonomy

## Example Session

```bash
# Set API key
export ZEROENTROPY_API_KEY="your-key"

# Index papers
cargo run -- index --category cs.AI --limit 10

# Search
cargo run -- search "how do transformers work"

# Add specific paper
cargo run -- add 1706.03762

# Search again with more context
cargo run -- search "multi-head attention mechanism"

# Check what you have
cargo run -- list
```

## Troubleshooting

**"API key not set"**
```bash
export ZEROENTROPY_API_KEY="your-key"
```

**"No results found"**
- Index some papers first: `cargo run -- index --category cs.AI`

**Slow downloads**
- PDFs are cached after first download
- Check your internet connection

## Next Steps

See [README.md](README.md) for complete documentation.
