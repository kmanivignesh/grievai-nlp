"""
chunker.py
-----------
Splits raw text into overlapping chunks suitable for embedding.

Strategy:
  - Split on paragraph / section boundaries first (preserves semantic units)
  - If a paragraph is too long, split further by sentence
  - Apply a sliding window overlap so context is not lost at boundaries

Chunk size: ~200 words (good balance for 384-dim MiniLM model)
Overlap    : ~40 words  (~20% overlap)
"""

import re
from typing import List


# ── Config ────────────────────────────────────────────────────────────────────
CHUNK_SIZE    = 200    # target words per chunk
CHUNK_OVERLAP = 40     # overlap words between consecutive chunks
MIN_CHUNK     = 30     # discard chunks shorter than this


def _word_count(text: str) -> int:
    return len(text.split())


def _split_sentences(text: str) -> List[str]:
    """Split text into sentences using punctuation heuristics."""
    # Split on '. ', '? ', '! ', '\n' — but preserve the punctuation
    parts = re.split(r'(?<=[.?!])\s+', text.strip())
    return [p.strip() for p in parts if p.strip()]


def _split_paragraphs(text: str) -> List[str]:
    """Split on blank lines or section headers (lines ending with '---' etc.)."""
    blocks = re.split(r'\n{2,}|\n(?=-{3,})', text)
    return [b.strip() for b in blocks if b.strip()]


def chunk_text(text: str, source: str = "") -> List[dict]:
    """
    Chunk `text` into overlapping word-window chunks.

    Returns:
        List of dicts:
            {
              "text"     : chunk text,
              "source"   : source filename,
              "chunk_idx": integer index within this document
            }
    """
    paragraphs = _split_paragraphs(text)

    # Flatten paragraphs into sentences
    sentences: List[str] = []
    for para in paragraphs:
        if _word_count(para) <= CHUNK_SIZE:
            sentences.append(para)
        else:
            sentences.extend(_split_sentences(para))

    # Sliding-window over sentences to build chunks
    chunks      = []
    chunk_idx   = 0
    word_buffer = []   # accumulated words
    sent_buffer = []   # accumulated sentences (for clean boundaries)

    def flush(buf_sentences: List[str]) -> str:
        return " ".join(buf_sentences).strip()

    i = 0
    while i < len(sentences):
        sent        = sentences[i]
        sent_words  = sent.split()

        # Add sentence to buffer
        word_buffer.extend(sent_words)
        sent_buffer.append(sent)

        # If buffer is large enough, emit a chunk
        if len(word_buffer) >= CHUNK_SIZE:
            chunk_text_str = flush(sent_buffer)
            if _word_count(chunk_text_str) >= MIN_CHUNK:
                chunks.append({
                    "text"     : chunk_text_str,
                    "source"   : source,
                    "chunk_idx": chunk_idx,
                })
                chunk_idx += 1

            # Roll back by CHUNK_OVERLAP words to create overlap
            # Find how many sentences to keep for the overlap
            overlap_words = 0
            keep_sents    = []
            for s in reversed(sent_buffer):
                sw = s.split()
                if overlap_words + len(sw) <= CHUNK_OVERLAP:
                    overlap_words += len(sw)
                    keep_sents.insert(0, s)
                else:
                    break

            word_buffer = [w for s in keep_sents for w in s.split()]
            sent_buffer = keep_sents

        i += 1

    # Flush any remaining content
    if sent_buffer:
        chunk_text_str = flush(sent_buffer)
        if _word_count(chunk_text_str) >= MIN_CHUNK:
            chunks.append({
                "text"     : chunk_text_str,
                "source"   : source,
                "chunk_idx": chunk_idx,
            })

    return chunks


def chunk_file(filepath: str) -> List[dict]:
    """Read a file and chunk its contents."""
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()
    source = filepath.split("\\")[-1] if "\\" in filepath else filepath.split("/")[-1]
    return chunk_text(text, source=source)
