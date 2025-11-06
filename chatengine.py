import os
from dotenv import load_dotenv
from typing import Dict, List

# Load environment variables
load_dotenv()

# Simple in-memory session store: each session holds a history list and a model
session_memory_map: Dict[str, Dict[str, object]] = {}

def get_conversational_chain(session_id: str, user_query: str, doc_context: str = None) -> str:
    """Run a query against a chat model using a simple in-memory history.

    This uses LangChain v1's `init_chat_model` factory (which exists in your
    environment) to instantiate a provider-backed chat model. If the required
    integration is missing or misconfigured, we return a clear string instead
    of raising.
    """
    try:
        # Use LangChain's unified chat model factory (available in langchain v1+)
        from langchain.chat_models import init_chat_model
    except Exception as e:
        return f"[LLM backend not available: {e}]"

    # Ensure API key is present
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    if not GOOGLE_API_KEY:
        return "[LLM backend not configured: GOOGLE_API_KEY is missing]"

    try:
        # Initialize a model for the session (lazy). The model provider is
        # 'google_genai' and the model name attempts to match your previous choice.
        if session_id not in session_memory_map:
            try:
                model = init_chat_model("google_genai:gemini-2.5-flash", temperature=0.7, api_key=GOOGLE_API_KEY)
            except TypeError:
                # Some provider integrations expect different kwarg names for API keys.
                model = init_chat_model("google_genai:gemini-2.5-flash", temperature=0.7)

            session_memory_map[session_id] = {"model": model, "history": []}

        session = session_memory_map[session_id]
        model = session["model"]
        history: List[dict] = session["history"]

        # Build a simple conversational prompt from history + current user query
        prompt_parts: List[str] = []
        for turn in history[-10:]:
            prompt_parts.append(f"User: {turn['user']}")
            prompt_parts.append(f"Assistant: {turn['bot']}")

        # If there's document context, include it but instruct the model to synthesize
        if doc_context:
            # If doc_context appears to be a fallback snippet from the simple search, don't paste too much
            if doc_context.strip().startswith('[From') or len(doc_context) > 1000:
                # include a short label advising use of documents but avoid dumping full text
                prompt_parts.append("Context: (see provided documents for background; use them to inform your answer but do not quote them verbatim)")
            else:
                prompt_parts.append("Context: Use the following information to inform your answer, but do not copy it verbatim:\n" + doc_context.strip())

        prompt_parts.append(f"Question: {user_query}")
        prompt_parts.append("Answer concisely in your own words; do not quote the context verbatim unless explicitly asked.")
        prompt = "\n\n".join(prompt_parts)

        # Use the model's high-level invoke API if available, otherwise try __call__
        try:
            resp = model.invoke(prompt)
        except Exception:
            try:
                # Some models implement __call__ or .generate; try the common ones
                resp = model(prompt)
            except Exception as e:
                return f"[LLM call failed: {e}]"

        # `invoke` / call may return a LangChain response object; extract the textual content robustly
        import re

        def _extract_text_from_response(r):
            # direct string
            if isinstance(r, str):
                return r

            # common attribute: content
            if hasattr(r, 'content'):
                c = r.content
                if isinstance(c, str):
                    return c
                if isinstance(c, dict):
                    for k in ('text', 'content', 'output_text'):
                        if k in c and isinstance(c[k], str):
                            return c[k]
                if isinstance(c, list) and c:
                    parts = []
                    for item in c:
                        if isinstance(item, str):
                            parts.append(item)
                        elif isinstance(item, dict):
                            for k in ('text', 'content'):
                                if k in item and isinstance(item[k], str):
                                    parts.append(item[k])
                                    break
                    if parts:
                        return '\n'.join(parts)

            # generations structure (langchain LLMResult-like)
            if hasattr(r, 'generations'):
                gens = r.generations
                try:
                    if isinstance(gens, list) and gens:
                        first = gens[0]
                        cand = None
                        if isinstance(first, list) and first:
                            cand = first[0]
                        elif first:
                            # might be a list of Generation objects
                            cand = first
                        if cand is not None:
                            # try common attributes on generation
                            for attr in ('text', 'content', 'message'):
                                if hasattr(cand, attr):
                                    val = getattr(cand, attr)
                                    # message may have .content
                                    if hasattr(val, 'content') and isinstance(val.content, str):
                                        return val.content
                                    if isinstance(val, str):
                                        return val
                            # generation may be dict-like
                            if isinstance(cand, dict):
                                for k in ('text', 'content'):
                                    if k in cand and isinstance(cand[k], str):
                                        return cand[k]
                except Exception:
                    pass

            # dict-like response
            if isinstance(r, dict):
                for k in ('response', 'text', 'content', 'output_text'):
                    if k in r and isinstance(r[k], str):
                        return r[k]

            # last-ditch: regex extract content='...'
            try:
                s = str(r)
                m = re.search(r"content=[\'\"]([^\'\"]+)[\'\"]", s)
                if m:
                    return m.group(1)
            except Exception:
                pass

            # fallback to string representation
            return str(r)

        text = _extract_text_from_response(resp)

        # Append to history
        history.append({"user": user_query, "bot": text})
        return text
    except Exception as e:
        return f"[Failed to initialize or call LLM: {e}]"