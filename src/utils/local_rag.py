import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel


class LocalKnowledgeBase:
    """Base de conhecimento local com recuperação via TF-IDF."""

    def __init__(self, knowledge_path: str | Path):
        self.knowledge_path = Path(knowledge_path)
        self.documents = self._load_documents()
        self._vectorizer = None
        self._matrix = None
        self._build_index()

    def _load_documents(self) -> list[dict]:
        with open(self.knowledge_path, encoding="utf-8") as handle:
            payload = json.load(handle)

        documents = payload.get("documents", [])
        normalized = []
        for doc in documents:
            normalized.append({
                "id": doc["id"],
                "title": doc["title"],
                "category": doc["category"],
                "keywords": doc.get("keywords", []),
                "content": doc["content"],
                "steps": doc.get("steps", []),
                "warnings": doc.get("warnings", []),
                "follow_up": doc.get("follow_up", ""),
            })
        return normalized

    def _build_index(self) -> None:
        if not self.documents:
            return

        corpus = []
        for doc in self.documents:
            parts = [
                doc["title"],
                doc["category"],
                " ".join(doc["keywords"]),
                doc["content"],
                " ".join(doc["steps"]),
                " ".join(doc["warnings"]),
            ]
            corpus.append(" ".join(part for part in parts if part))

        self._vectorizer = TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            ngram_range=(1, 2),
            min_df=1,
        )
        self._matrix = self._vectorizer.fit_transform(corpus)

    def search(self, query: str, top_k: int = 3, min_score: float = 0.12) -> list[dict]:
        if not query or not self.documents or self._vectorizer is None or self._matrix is None:
            return []

        query_vector = self._vectorizer.transform([query])
        similarities = linear_kernel(query_vector, self._matrix).flatten()
        ranked_indexes = similarities.argsort()[::-1]

        results = []
        for index in ranked_indexes:
            score = float(similarities[index])
            if score < min_score:
                continue

            doc = dict(self.documents[index])
            doc["score"] = round(score, 4)
            results.append(doc)

            if len(results) >= top_k:
                break

        return results
