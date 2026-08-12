def chunk_text(text, size=120, overlap=30):
    words = text.split()
    if not words:
        return []
    chunks = []
    step = size - overlap
    if step <= 0:
        step = size
    for start in range(0, len(words), step):
        piece = words[start:start + size]
        if piece:
            chunks.append(" ".join(piece))
        if start + size >= len(words):
            break
    return chunks
