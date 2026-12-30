
from ddgs import DDGS


class WebSearch:

    def search(self, query, max_results=5):
        try:
            with DDGS() as ddgs:
                results = list(
                    ddgs.text(
                        query,
                        max_results=max_results
                    )
                )

            formatted_results = []

            for result in results:
                formatted_results.append({
                    "title": result.get("title", "Sem título"),
                    "url": result.get("href", ""),
                    "description": result.get("body", "")
                })

            return formatted_results

        except Exception as error:
            print(f"[WEB SEARCH] Erro: {error}")
            return []
