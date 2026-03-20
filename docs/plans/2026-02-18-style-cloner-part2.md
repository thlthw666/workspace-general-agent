# 文风克隆系统 (Style Cloner) 实施方案 - Part 2

> 接 Part 1，继续 Phase 3 及后续阶段

---

### Task 7: 修辞特征提取器 (Rhetorical Analyzer)

**Files:**
- Create: `src/style_cloner/analysis/rhetorical.py`
- Test: `tests/analysis/test_rhetorical.py`

**Step 1: 编写修辞分析器**

```python
# src/style_cloner/analysis/rhetorical.py
"""Rhetorical and stylistic feature extraction."""
from dataclasses import dataclass
from typing import List, Dict
import re
from collections import Counter

@dataclass
class RhetoricalFeatures:
    """Rhetorical and stylistic features."""
    # Figures of speech
    metaphor_indicators: int
    simile_count: int
    personification_indicators: int
    
    # Repetition patterns
    anaphora_count: int  # Same beginning
    epiphora_count: int  # Same ending
    
    # Sound patterns
    alliteration_score: float  # Repeated initial sounds
    assonance_score: float     # Repeated vowel sounds
    
    # Tone indicators
    formal_language_ratio: float
    informal_language_ratio: float
    
    # Sentence variety
    sentence_type_distribution: Dict[str, float]
    
    # Emotional language
    emotional_word_ratio: float
    intensifier_ratio: float
    
    raw_data: Dict

class RhetoricalAnalyzer:
    """Analyze rhetorical and stylistic patterns."""
    
    SIMILE_PATTERNS = [r'\blike\s+a\b', r'\bas\s+\w+\s+as\b', r'仿佛.*?一般', r'好像.*?一样']
    FORMAL_WORDS = ["furthermore", "moreover", "consequently", "therefore",
                   "此外", "因此", "然而", "综上所述"]
    INFORMAL_WORDS = ["gonna", "wanna", "kinda", "sorta", "挺", "蛮"]
    EMOTIONAL_WORDS = ["amazing", "terrible", "wonderful", "惊人的", "可怕的", "精彩的"]
    INTENSIFIERS = ["very", "really", "extremely", "很", "非常", "极其"]
    
    def analyze(self, sentences: List[str], tokens: List[str]) -> RhetoricalFeatures:
        """Extract rhetorical features."""
        text = " ".join(sentences)
        
        simile_count = self._count_similes(text)
        anaphora = self._detect_anaphora(sentences)
        epiphora = self._detect_epiphora(sentences)
        alliteration = self._calculate_alliteration(tokens)
        formal_ratio, informal_ratio = self._analyze_tone(tokens)
        emotional_ratio = self._analyze_emotional_language(tokens)
        intensifier_ratio = self._analyze_intensifiers(tokens)
        
        return RhetoricalFeatures(
            metaphor_indicators=len(re.findall(r'变成|成了|仿佛|like\s+\w+', text)),
            simile_count=simile_count,
            personification_indicators=0,
            anaphora_count=anaphora,
            epiphora_count=epiphora,
            alliteration_score=alliteration,
            assonance_score=0.0,
            formal_language_ratio=formal_ratio,
            informal_language_ratio=informal_ratio,
            sentence_type_distribution={},
            emotional_word_ratio=emotional_ratio,
            intensifier_ratio=intensifier_ratio,
            raw_data={}
        )
    
    def _count_similes(self, text: str) -> int:
        count = 0
        for pattern in self.SIMILE_PATTERNS:
            count += len(re.findall(pattern, text, re.IGNORECASE))
        return count
    
    def _detect_anaphora(self, sentences: List[str]) -> int:
        """Detect repetition at sentence beginnings."""
        starters = [s.split()[0].lower() if s.split() else "" for s in sentences]
        counter = Counter(starters)
        return sum(1 for count in counter.values() if count >= 2)
    
    def _detect_epiphora(self, sentences: List[str]) -> int:
        """Detect repetition at sentence endings."""
        endings = [s.split()[-1].lower() if s.split() else "" for s in sentences]
        counter = Counter(endings)
        return sum(1 for count in counter.values() if count >= 2)
    
    def _calculate_alliteration(self, tokens: List[str]) -> float:
        """Simple alliteration detection."""
        if len(tokens) < 2:
            return 0.0
        
        alliteration_count = 0
        for i in range(len(tokens) - 1):
            if tokens[i] and tokens[i+1]:
                if tokens[i][0].lower() == tokens[i+1][0].lower():
                    alliteration_count += 1
        
        return alliteration_count / len(tokens)
    
    def _analyze_tone(self, tokens: List[str]) -> tuple:
        formal = sum(1 for t in tokens if t.lower() in self.FORMAL_WORDS)
        informal = sum(1 for t in tokens if t.lower() in self.INFORMAL_WORDS)
        total = len(tokens) if tokens else 1
        return formal / total, informal / total
    
    def _analyze_emotional_language(self, tokens: List[str]) -> float:
        emotional = sum(1 for t in tokens if t.lower() in self.EMOTIONAL_WORDS)
        return emotional / len(tokens) if tokens else 0
    
    def _analyze_intensifiers(self, tokens: List[str]) -> float:
        intensifiers = sum(1 for t in tokens if t.lower() in self.INTENSIFIERS)
        return intensifiers / len(tokens) if tokens else 0
```

**Step 2: 编写测试**

```python
# tests/analysis/test_rhetorical.py
import pytest
from style_cloner.analysis.rhetorical import RhetoricalAnalyzer

class TestRhetoricalAnalyzer:
    def setup_method(self):
        self.analyzer = RhetoricalAnalyzer()
    
    def test_simile_detection(self):
        sentences = ["He runs as fast as a cheetah.", "She is like a rose."]
        tokens = "He runs as fast as a cheetah She is like a rose".split()
        features = self.analyzer.analyze(sentences, tokens)
        
        assert features.simile_count >= 1
    
    def test_anaphora_detection(self):
        sentences = ["We want peace.", "We want justice.", "We want freedom."]
        tokens = " ".join(sentences).split()
        features = self.analyzer.analyze(sentences, tokens)
        
        assert features.anaphora_count >= 1  # "We" repeated
```

**Step 3: 运行测试**

```bash
pytest tests/analysis/test_rhetorical.py -v
```

**Step 4: Commit**

```bash
git add src/style_cloner/analysis/rhetorical.py tests/analysis/test_rhetorical.py
git commit -m "feat: implement rhetorical pattern analyzer"
```

---

### Task 8: 风格档案整合器 (Style Profile Builder)

**Files:**
- Create: `src/style_cloner/analysis/profile.py`
- Test: `tests/analysis/test_profile.py`

**Step 1: 编写风格档案构建器**

```python
# src/style_cloner/analysis/profile.py
"""Style profile construction and management."""
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
from datetime import datetime
import json
from pathlib import Path

from .syntactic import SyntacticFeatures, SyntacticAnalyzer
from .lexical import LexicalFeatures, LexicalAnalyzer
from .rhetorical import RhetoricalFeatures, RhetoricalAnalyzer

@dataclass
class StyleProfile:
    """Complete style profile for an author."""
    author_name: str
    created_at: str
    article_count: int
    total_word_count: int
    
    # Aggregated features
    syntactic: SyntacticFeatures
    lexical: LexicalFeatures
    rhetorical: RhetoricalFeatures
    
    # Style signature (high-level description)
    style_summary: str
    key_characteristics: List[str]
    
    # Raw data for reconstruction
    raw_features: Dict

def aggregate_features(features_list: List[Dict]) -> Dict:
    """Aggregate features from multiple articles."""
    if not features_list:
        return {}
    
    result = {}
    for key in features_list[0].keys():
        if isinstance(features_list[0][key], (int, float)):
            values = [f[key] for f in features_list if key in f]
            result[key] = sum(values) / len(values) if values else 0
        elif isinstance(features_list[0][key], list):
            # Merge lists (for word frequencies, etc.)
            all_items = []
            for f in features_list:
                if key in f:
                    all_items.extend(f[key])
            result[key] = all_items[:100]  # Keep top 100
        else:
            result[key] = features_list[0][key]
    
    return result
```

**Step 2: Commit**

```bash
git add src/style_cloner/analysis/profile.py tests/analysis/test_profile.py
git commit -m "feat: add style profile builder"
```

---

## 🧠 Phase 4: 向量化与存储

### Task 9: 向量存储管理器 (Vector Store Manager)

**Files:**
- Create: `src/style_cloner/vectorstore/__init__.py`
- Create: `src/style_cloner/vectorstore/manager.py`
- Test: `tests/vectorstore/test_manager.py`

**Step 1: 编写向量存储管理器**

```python
# src/style_cloner/vectorstore/manager.py
"""Vector database management for style embeddings."""
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Optional
import json
from pathlib import Path

from ..config import CONFIG

class VectorStoreManager:
    """Manages vector storage for style embeddings and article chunks."""
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or CONFIG.chroma_db_path
        self.client = chromadb.PersistentClient(
            path=self.db_path,
            settings=Settings(anonymized_telemetry=False)
        )
        self._ensure_collections()
    
    def _ensure_collections(self):
        """Create necessary collections if they don't exist."""
        # Collection for article chunks
        try:
            self.article_chunks = self.client.get_collection("article_chunks")
        except:
            self.article_chunks = self.client.create_collection(
                name="article_chunks",
                metadata={"description": "Chunked article segments for RAG"}
            )
        
        # Collection for style profiles
        try:
            self.style_profiles = self.client.get_collection("style_profiles")
        except:
            self.style_profiles = self.client.create_collection(
                name="style_profiles",
                metadata={"description": "Author style profiles as embeddings"}
            )
    
    def add_article_chunks(
        self, 
        chunks: List[str], 
        embeddings: List[List[float]],
        author: str,
        article_id: str,
        metadata: Optional[List[Dict]] = None
    ):
        """Add article chunks to vector store."""
        ids = [f"{author}_{article_id}_{i}" for i in range(len(chunks))]
        
        default_meta = {"author": author, "article_id": article_id}
        metadatas = metadata or [default_meta] * len(chunks)
        
        self.article_chunks.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )
    
    def search_similar_chunks(
        self, 
        query_embedding: List[float], 
        author: Optional[str] = None,
        n_results: int = 5
    ) -> Dict:
        """Search for similar chunks, optionally filtered by author."""
        where_filter = {"author": author} if author else None
        
        results = self.article_chunks.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_filter
        )
        
        return results
    
    def save_style_profile(
        self, 
        author: str, 
        profile_embedding: List[float],
        profile_data: Dict
    ):
        """Save author style profile."""
        self.style_profiles.add(
            ids=[author],
            embeddings=[profile_embedding],
            documents=[json.dumps(profile_data, ensure_ascii=False)],
            metadatas=[{"author": author, "created_at": profile_data.get("created_at")}]
        )
    
    def get_style_profile(self, author: str) -> Optional[Dict]:
        """Retrieve style profile by author name."""
        try:
            result = self.style_profiles.get(ids=[author])
            if result and result["documents"]:
                return json.loads(result["documents"][0])
        except:
            pass
        return None
```

**Step 2: 编写测试**

```python
# tests/vectorstore/test_manager.py
import pytest
import tempfile
import shutil
from pathlib import Path
from style_cloner.vectorstore.manager import VectorStoreManager

class TestVectorStoreManager:
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.manager = VectorStoreManager(db_path=self.temp_dir)
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_add_and_retrieve_chunks(self):
        chunks = ["This is chunk one.", "This is chunk two."]
        embeddings = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
        
        self.manager.add_article_chunks(
            chunks=chunks,
            embeddings=embeddings,
            author="TestAuthor",
            article_id="article001"
        )
        
        # Verify by searching
        results = self.manager.search_similar_chunks(
            query_embedding=[0.1, 0.2, 0.3],
            author="TestAuthor"
        )
        
        assert results["documents"]
        assert len(results["documents"][0]) > 0
```

**Step 3: 运行测试**

```bash
pytest tests/vectorstore/test_manager.py -v
```

**Step 4: Commit**

```bash
git add src/style_cloner/vectorstore/ tests/vectorstore/
git commit -m "feat: implement ChromaDB vector store manager"
```

---

### Task 10: 嵌入生成器 (Embedding Generator)

**Files:**
- Create: `src/style_cloner/vectorstore/embedder.py`
- Test: `tests/vectorstore/test_embedder.py`

**Step 1: 编写嵌入生成器**

```python
# src/style_cloner/vectorstore/embedder.py
"""Embedding generation for text and style features."""
from typing import List, Optional
import openai
from sentence_transformers import SentenceTransformer
import numpy as np

from ..config import CONFIG

class EmbeddingGenerator:
    """Generate embeddings using various models."""
    
    def __init__(self, provider: str = "openai", model: Optional[str] = None):
        self.provider = provider
        self.model = model or CONFIG.embedding_model
        
        if provider == "openai":
            self.client = openai.OpenAI(api_key=CONFIG.openai_api_key)
        elif provider == "local":
            self.local_model = SentenceTransformer(self.model)
        else:
            raise ValueError(f"Unknown provider: {provider}")
    
    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for single text."""
        return self.embed_batch([text])[0]
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for batch of texts."""
        if self.provider == "openai":
            response = self.client.embeddings.create(
                model=self.model,
                input=texts
            )
            return [item.embedding for item in response.data]
        
        elif self.provider == "local":
            embeddings = self.local_model.encode(texts)
            return embeddings.tolist()
    
    def embed_style_features(self, features: dict) -> List[float]:
        """Convert style features to embedding vector."""
        # Serialize features to text, then embed
        feature_text = self._features_to_text(features)
        return self.embed_text(feature_text)
    
    def _features_to_text(self, features: dict) -> str:
        """Convert feature dictionary to descriptive text."""
        parts = []
        for key, value in features.items():
            if isinstance(value, (int, float)):
                parts.append(f"{key}: {value:.4f}")
            elif isinstance(value, list) and len(value) > 0:
                parts.append(f"{key}: {len(value)} items")
        return " | ".join(parts)
```

**Step 2: Commit**

```bash
git add src/style_cloner/vectorstore/embedder.py tests/vectorstore/test_embedder.py
git commit -m "feat: add embedding generator with OpenAI and local support"
```

---

## ✍️ Phase 5: 生成引擎

### Task 11: 风格感知生成器 (Style-Aware Generator)

**Files:**
- Create: `src/style_cloner/generation/__init__.py`
- Create: `src/style_cloner/generation/generator.py`
- Test: `tests/generation/test_generator.py`

**Step 1: 编写生成器核心**

```python
# src/style_cloner/generation/generator.py
"""Style-aware text generation."""
from typing import List, Dict, Optional
import openai
from jinja2 import Template

from ..config import CONFIG
from ..vectorstore.manager import VectorStoreManager
from ..vectorstore.embedder import EmbeddingGenerator

# Style-aware prompt template
STYLE_PROMPT_TEMPLATE = """You are an expert writer who can perfectly mimic the writing style of {{ author_name }}.

Here is an analysis of {{ author_name }}'s writing style:

{{ style_analysis }}

Here are some examples of their writing:

{% for example in examples %}
Example {{ loop.index }}:
{{ example }}

{% endfor %}

Now, write a new piece on the following topic in the exact style of {{ author_name }}.
The new piece should sound authentically like {{ author_name }}, matching their:
- Sentence structure and rhythm
- Vocabulary choices
- Tone and formality level
- Punctuation patterns
- Rhetorical devices

Topic: {{ topic }}

Additional requirements: {{ requirements }}

Write only the content, no explanations:"""

class StyleAwareGenerator:
    """Generate text in the style of a specific author."""
    
    def __init__(
        self, 
        vector_store: Optional[VectorStoreManager] = None,
        embedder: Optional[EmbeddingGenerator] = None
    ):
        self.vector_store = vector_store or VectorStoreManager()
        self.embedder = embedder or EmbeddingGenerator()
        self.client = openai.OpenAI(api_key=CONFIG.openai_api_key)
        self.prompt_template = Template(STYLE_PROMPT_TEMPLATE)
    
    def generate(
        self,
        author: str,
        topic: str,
        requirements: str = "",
        model: str = "gpt-4-turbo-preview",
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """Generate text in the style of the specified author."""
        # Get style profile
        profile = self.vector_store.get_style_profile(author)
        
        # Get similar examples
        query_embedding = self.embedder.embed_text(topic)
        similar_chunks = self.vector_store.search_similar_chunks(
            query_embedding=query_embedding,
            author=author,
            n_results=3
        )
        
        examples = similar_chunks["documents"][0] if similar_chunks["documents"] else []
        
        # Build style analysis text
        style_analysis = self._build_style_analysis(profile)
        
        # Render prompt
        prompt = self.prompt_template.render(
            author_name=author,
            style_analysis=style_analysis,
            examples=examples,
            topic=topic,
            requirements=requirements
        )
        
        # Generate
        response = self.client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        return response.choices[0].message.content
    
    def _build_style_analysis(self, profile: Optional[Dict]) -> str:
        """Build human-readable style analysis from profile."""
        if not profile:
            return "Style profile not available. Use default professional writing style."
        
        parts = []
        
        # Syntactic features
        if "syntactic" in profile:
            syn = profile["syntactic"]
            parts.append(f"Average sentence length: {syn.get('avg_sentence_length', 'N/A'):.1f} words")
            parts.append(f"Short sentences: {syn.get('short_sentences_ratio', 0)*100:.1f}%")
            parts.append(f"Long sentences: {syn.get('long_sentences_ratio', 0)*100:.1f}%")
        
        # Lexical features
        if "lexical" in profile:
            lex = profile["lexical"]
            parts.append(f"Vocabulary diversity (TTR): {lex.get('type_token_ratio', 0):.3f}")
            parts.append(f"Average word length: {lex.get('avg_word_length', 0):.1f} characters")
        
        return "\n".join(parts)
```

**Step 2: Commit**

```bash
git add src/style_cloner/generation/ tests/generation/
git commit -m "feat: implement style-aware text generator"
```

---

## 🎯 Phase 6: 命令行界面与集成

### Task 12: CLI 工具 (Command Line Interface)

**Files:**
- Create: `src/style_cloner/cli.py`
- Modify: `pyproject.toml` - add entry point

**Step 1: 编写 CLI**

```python
# src/style_cloner/cli.py
"""Command-line interface for style cloner."""
import typer
from pathlib import Path
from typing import Optional, List
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .corpus.collector import FileCollector
from .corpus.preprocessor import TextPreprocessor
from .analysis.syntactic import SyntacticAnalyzer
from .analysis.lexical import LexicalAnalyzer
from .analysis.rhetorical import RhetoricalAnalyzer
from .vectorstore.manager import VectorStoreManager
from .vectorstore.embedder import EmbeddingGenerator
from .generation.generator import StyleAwareGenerator

app = typer.Typer(help="Style Cloner - Author style analysis and generation")
console = Console()

@app.command()
def analyze(
    source: str = typer.Argument(..., help="Path to article(s)"),
    author: str = typer.Option(..., "--author", "-a", help="Author name"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output JSON file")
):
    """Analyze writing style from articles."""
    console.print(Panel.fit(f"Analyzing style for: {author}"))
    
    # Collect articles
    collector = FileCollector()
    articles = collector.collect(source, author=author)
    
    if not articles:
        console.print("[red]No articles found![/red]")
        raise typer.Exit(1)
    
    console.print(f"Found {len(articles)} articles")
    
    # Analyze
    preprocessor = TextPreprocessor(load_spacy=False)
    syn_analyzer = SyntacticAnalyzer()
    lex_analyzer = LexicalAnalyzer()
    rhet_analyzer = RhetoricalAnalyzer()
    
    all_features = []
    
    for article in articles:
        processed = preprocessor.preprocess(article.content)
        
        features = {
            "syntactic": syn_analyzer.analyze(processed.sentences),
            "lexical": lex_analyzer.analyze(processed.tokens),
            "rhetorical": rhet_analyzer.analyze(processed.sentences, processed.tokens)
        }
        all_features.append(features)
    
    # Display results
    table = Table(title=f"Style Analysis: {author}")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="magenta")
    
    if all_features:
        first = all_features[0]
        table.add_row("Avg Sentence Length", f"{first['syntactic'].avg_sentence_length:.1f}")
        table.add_row("Vocabulary TTR", f"{first['lexical'].type_token_ratio:.3f}")
        table.add_row("Word Count", str(first['lexical'].total_words))
    
    console.print(table)
    
    if output:
        import json
        Path(output).write_text(json.dumps(all_features, indent=2, default=str))
        console.print(f"[green]Saved to {output}[/green]")

@app.command()
def generate(
    author: str = typer.Argument(..., help="Author to mimic"),
    topic: str = typer.Argument(..., help="Topic to write about"),
    requirements: str = typer.Option("", "--requirements", "-r", help="Additional requirements"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output file")
):
    """Generate text in author's style."""
    console.print(Panel.fit(f"Generating in style of: {author}"))
    
    generator = StyleAwareGenerator()
    result = generator.generate(author, topic, requirements)
    
    console.print(Panel(result, title="Generated Text"))
    
    if output:
        Path(output).write_text(result)
        console.print(f"[green]Saved to {output}[/green]")

if __name__ == "__main__":
    app()
```

**Step 2: 更新 pyproject.toml 添加入口点**

```toml
[project.scripts]
style-cloner = "style_cloner.cli:app"
```

**Step 3: 测试 CLI**

```bash
pip install -e ".[dev]"
style-cloner --help
# Expected: Shows help message
```

**Step 4: Commit**

```bash
git add src/style_cloner/cli.py pyproject.toml
git commit -m "feat: add CLI interface with analyze and generate commands"
```

---

## 🧪 Phase 7: 测试与文档

### Task 13: 集成测试 (Integration Tests)

**Files:**
- Create: `tests/test_integration.py`

**Step 1: 编写端到端集成测试**

```python
# tests/test_integration.py
import pytest
import tempfile
import shutil
from pathlib import Path

from style_cloner.corpus.collector import FileCollector
from style_cloner.corpus.preprocessor import TextPreprocessor
from style_cloner.analysis.syntactic import SyntacticAnalyzer
from style_cloner.analysis.lexical import LexicalAnalyzer

class TestEndToEnd:
    @pytest.fixture
    def sample_corpus(self):
        """Create temporary corpus directory."""
        temp_dir = tempfile.mkdtemp()
        corpus_dir = Path(temp_dir) / "corpus"
        corpus_dir.mkdir()
        
        # Create sample articles
        (corpus_dir / "article1.txt").write_text("""
# The Art of Writing

Writing is a craft that requires dedication. Every word matters.
Great writers know the power of simplicity. They choose words carefully.
The best writing flows naturally, like a river finding its path.
""")
        
        (corpus_dir / "article2.txt").write_text("""
# Finding Your Voice

Every writer has a unique voice. It emerges through practice.
Read widely, write daily, and your style will develop.
Remember: authenticity resonates with readers.
""")
        
        yield str(corpus_dir)
        shutil.rmtree(temp_dir)
    
    def test_full_analysis_pipeline(self, sample_corpus):
        """Test complete analysis pipeline."""
        # Collect
        collector = FileCollector()
        articles = collector.collect(sample_corpus, author="TestAuthor")
        
        assert len(articles) == 2
        
        # Preprocess
        preprocessor = TextPreprocessor(load_spacy=False)
        processed = [preprocessor.preprocess(a.content) for a in articles]
        
        # Analyze
        syn_analyzer = SyntacticAnalyzer()
        lex_analyzer = LexicalAnalyzer()
        
        for p in processed:
            syn_features = syn_analyzer.analyze(p.sentences)
            lex_features = lex_analyzer.analyze(p.tokens)
            
            assert syn_features.avg_sentence_length > 0
            assert lex_features.total_words > 0
            assert lex_features.type_token_ratio > 0
```

**Step 2: 运行集成测试**

```bash
pytest tests/test_integration.py -v
```

**Step 3: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add end-to-end integration tests"
```

---

### Task 14: 文档完善 (Documentation)

**Files:**
- Create: `README.md` (comprehensive)
- Create: `docs/usage.md`
- Create: `docs/architecture.md`

**Step 1: 编写完整 README**

```markdown
# Style Cloner 🎭

> Analyze and replicate any author's writing style using AI

## Features

- **📚 Multi-format Support**: Import articles from TXT, MD, JSON, HTML
- **🔬 Deep Style Analysis**: Extract syntactic, lexical, and rhetorical patterns
- **🧠 Vector-based RAG**: Store and retrieve style examples efficiently
- **✍️ Style-aware Generation**: Produce new content matching any author's voice
- **🎯 CLI Interface**: Simple command-line tools for analysis and generation

## Quick Start

### Installation

```bash
pip install -e ".[dev]"
```

### Configure

```bash
cp .env.example .env
# Edit .env with your API keys
```

### Analyze Style

```bash
style-cloner analyze ./my_articles --author "J.K. Rowling" -o rowling_style.json
```

### Generate in Style

```bash
style-cloner generate "J.K. Rowling" "A story about a magic school" -o output.txt
```

## Architecture

The system consists of 5 layers:

1. **Corpus Layer**: Article collection and preprocessing
2. **Analysis Layer**: Feature extraction (syntax, lexicon, rhetoric)
3. **Vector Layer**: Embedding generation and storage
4. **Generation Layer**: Style-aware text generation
5. **Interface Layer**: CLI and API

## License

MIT
```

**Step 2: 最终 Commit**

```bash
git add README.md docs/
git commit -m "docs: add comprehensive documentation"
```

---

## 📋 实施计划总结

| Phase | Tasks | 预估时间 |
|-------|-------|----------|
| 1. 基础架构 | 2 tasks | 1-2 小时 |
| 2. 语料采集 | 2 tasks | 2-3 小时 |
| 3. 特征提取 | 4 tasks | 4-5 小时 |
| 4. 向量化 | 2 tasks | 2-3 小时 |
| 5. 生成引擎 | 1 task | 2-3 小时 |
| 6. CLI 集成 | 1 task | 1-2 小时 |
| 7. 测试文档 | 2 tasks | 2-3 小时 |

**总计**: 约 14-21 小时开发时间

---

## 🎯 下一步行动

计划已完成！两种执行方式：

**1. 子代理驱动（当前会话）** - 我为每个 Task 派遣新鲜子代理，每步执行后代码审查，快速迭代

**2. 并行会话（单独会话）** - 开启新会话使用 `executing-plans` 技能，批量执行带检查点

**推荐**: 选择方式 1（子代理驱动），我可以：
- 监控每个 Task 的执行
- 实时调整方案
- 确保代码质量

石头哥，你想开始执行哪个 Phase？还是先讨论一下方案细节？
