
import re
import time

from ddgs import DDGS


class WebSearch:

    def __init__(self):
        self.timeout = 20
        self.max_attempts = 3

    def simplify_query(self, query):
        """Simplifica a pergunta para uma pesquisa alternativa."""

        query = query.lower().strip()

        words_to_remove = {
            "o", "a", "os", "as",
            "um", "uma", "uns", "umas",
            "de", "do", "da", "dos", "das",
            "em", "no", "na", "nos", "nas",
            "e", "ou", "que",
            "é", "são", "foi",
            "como", "qual", "quais",
            "para", "por", "com",
            "me", "explica"
        }

        words = re.findall(r"\w+", query)

        keywords = [
            word for word in words
            if word not in words_to_remove
        ]

        return " ".join(keywords)

    def format_results(self, results):
        """Organiza os resultados e elimina duplicados."""

        formatted_results = []
        used_urls = set()

        for result in results:
            title = result.get("title") or "Sem título"
            url = result.get("href") or ""
            description = (
                result.get("body")
                or "Sem descrição disponível."
            )

            if not url.startswith(("http://", "https://")):
                continue

            if url in used_urls:
                continue

            used_urls.add(url)

            formatted_results.append({
                "title": title.strip(),
                "url": url.strip(),
                "description": description.strip()
            })

        return formatted_results

    def execute_search(self, query, max_results):
        """Executa uma pesquisa no DuckDuckGo."""

        with DDGS(timeout=self.timeout) as ddgs:
            results = list(
                ddgs.text(
                    query,
                    region="pt-pt",
                    safesearch="moderate",
                    max_results=max_results,
                    backend="auto"
                )
            )

        return self.format_results(results)

    def search(self, query, max_results=5):

        query = str(query).strip()

        if not query:
            return {
                "success": False,
                "results": [],
                "error": "A pesquisa está vazia."
            }

        try:
            max_results = max(
                1,
                min(int(max_results), 10)
            )

            alternative_query = self.simplify_query(query)

            queries = [query]

            if (
                alternative_query
                and alternative_query.lower() != query.lower()
            ):
                queries.append(alternative_query)

            last_error = None

            for search_query in queries:

                print(
                    f"\n[WEB SEARCH] Pesquisa: {search_query}"
                )

                for attempt in range(1, self.max_attempts + 1):

                    try:
                        results = self.execute_search(
                            search_query,
                            max_results
                        )

                        if results:
                            print(
                                f"[WEB SEARCH] "
                                f"{len(results)} resultados encontrados."
                            )

                            return {
                                "success": True,
                                "results": results,
                                "error": None
                            }

                        print(
                            f"[WEB SEARCH] Sem resultados "
                            f"(tentativa {attempt}/"
                            f"{self.max_attempts})."
                        )

                    except Exception as error:

                        last_error = str(error)

                        print(
                            f"[WEB SEARCH] Erro na tentativa "
                            f"{attempt}/{self.max_attempts}: "
                            f"{last_error}"
                        )

                    if attempt < self.max_attempts:
                        time.sleep(2)

            if last_error:
                return {
                    "success": False,
                    "results": [],
                    "error": last_error
                }

            return {
                "success": True,
                "results": [],
                "error": None
            }

        except Exception as error:

            print(f"[WEB SEARCH] Erro geral: {error}")

            return {
                "success": False,
                "results": [],
                "error": str(error)
            }
