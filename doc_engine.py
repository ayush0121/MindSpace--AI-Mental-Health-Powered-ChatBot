import os
import logging
from typing import Optional

try:
    from llama_index import GPTVectorStoreIndex, SimpleDirectoryReader, ServiceContext, LLMPredictor
    from llama_index.llms import GoogleGenerativeAI as llama_GenerativeAI
except Exception:
    # We'll handle missing optional dependencies at runtime
    GPTVectorStoreIndex = None
    SimpleDirectoryReader = None
    ServiceContext = None
    LLMPredictor = None
    import os
    import logging
    import glob
    from typing import List

    logger = logging.getLogger(__name__)

    # Try preferred llama-index import paths (newer versions put many symbols under core)
    _has_llama_index = False
    try:
        from llama_index.core import (
            GPTVectorStoreIndex,
            SimpleDirectoryReader,
            ServiceContext,
        )
        # Some installs provide llms under core.llms; try to import but it's optional
        try:
            from llama_index.core.llms import GoogleGenerativeAI as _GoogleGenerativeAI
        except Exception:
            _GoogleGenerativeAI = None
        _has_llama_index = True
    except Exception:
        # Not available; we'll fall back to a simple file-search based approach
        GPTVectorStoreIndex = None
        SimpleDirectoryReader = None
        ServiceContext = None
        _GoogleGenerativeAI = None

    # Internal index and query engine
    _index = None
    _query_engine = None

    def _initialize_index():
        """Initialize the llama-index based index if available. Raises if not available or misconfigured."""
        global _index, _query_engine
        if _index is not None and _query_engine is not None:
            return

        if not _has_llama_index:
            raise RuntimeError("llama_index or its dependencies are not installed")

        # instantiate LLM if available (optional)
        api_key = os.getenv("GOOGLE_API_KEY")
        llama_llm = None
        if _GoogleGenerativeAI is not None:
            if not api_key:
                raise RuntimeError("GOOGLE_API_KEY is not set in environment for llama-index LLM")
            llama_llm = _GoogleGenerativeAI(model='gemini-2.5-flash', api_key=api_key, temperature=0.7)

        # load documents from data folder using SimpleDirectoryReader if available
        documents = SimpleDirectoryReader('data').load_data()

        # build index; if ServiceContext or llama_llm unavailable, use defaults
        try:
            if ServiceContext is not None and llama_llm is not None:
                from llama_index.core import LLMPredictor
                _index = GPTVectorStoreIndex.from_documents(
                    documents,
                    service_context=ServiceContext.from_defaults(llm_predictor=LLMPredictor(llm=llama_llm)),
                )
            else:
                _index = GPTVectorStoreIndex.from_documents(documents)

            _query_engine = _index.as_query_engine(llm=llama_llm) if llama_llm is not None else _index.as_query_engine()
        except Exception as e:
            logger.exception("Failed building llama-index index")
            raise


    def _simple_file_search(query: str) -> str:
        """Fallback: naive search through text files under data/ and return the best match(s)."""
        q = query.lower().strip()
        if not q:
            return ""

        files = glob.glob(os.path.join('data', '*'))
        scores: List[tuple] = []
        for path in files:
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    text = f.read()
            except Exception:
                continue
            score = text.lower().count(q)
            # also add partial scoring by words
            for token in q.split():
                score += text.lower().count(token)
            scores.append((score, path, text))

        scores.sort(reverse=True, key=lambda x: x[0])
        if not scores or scores[0][0] == 0:
            # no match — return a gentle default
            return "I couldn't find anything in the documents about that. I can still try to help — tell me more."

        # return the top file's first 800 chars as context
        best = scores[0]
        _, path, text = best
        snippet = text.strip()
        if len(snippet) > 800:
            snippet = snippet[:800].rsplit('\n', 1)[0] + '...'
        return f"[From {os.path.basename(path)}]\n\n{snippet}"


    def query_documents(user_query: str) -> str:
        """Query documents for relevant context. Uses llama-index if available, otherwise falls back to a simple local file search."""
        # Prefer llama-index if it can be initialized
        try:
            _initialize_index()
        except Exception as e:
            logger.exception("Failed to initialize document index")
            # fallback to simple search instead of raising
            try:
                return _simple_file_search(user_query)
            except Exception as e2:
                logger.exception("Fallback document search failed")
                return "[Document search unavailable]"

        try:
            response = _query_engine.query(user_query)
            # convert to str safely
            return str(response)
        except Exception:
            logger.exception("Document query failed")
            return "[Document query failed]"
