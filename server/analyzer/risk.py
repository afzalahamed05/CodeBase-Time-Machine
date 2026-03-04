import networkx as nx


def normalize(values):
    if not values:
        return {}

    max_val = max(values.values()) or 1
    return {k: v / max_val for k, v in values.items()}


def compute_risk(G, parsed_files):
    if len(G.nodes) == 0:
        return []

    # Graph metrics
    centrality = nx.betweenness_centrality(G)
    in_degree = dict(G.in_degree())

    # Complexity metric
    complexity = {}

    for f in parsed_files:
        path = f["path"].replace("\\", "/")

        lines = len(f.get("content", "").split("\n")) if "content" in f else 0
        import_count = len(f.get("imports", []))
        func_count = len(f.get("functions", []))

        # Weighted complexity score
        complexity[path] = (
            lines +
            import_count * 5 +
            func_count * 3
        )

    # Normalize all signals to 0–1
    centrality = normalize(centrality)
    in_degree = normalize(in_degree)
    complexity = normalize(complexity)

    risk_scores = []

    for node in G.nodes:
        score = (
            centrality.get(node, 0) * 0.5 +
            in_degree.get(node, 0) * 0.3 +
            complexity.get(node, 0) * 0.2
        )

        risk_scores.append({
            "file": node,
            "risk_score": round(score, 3)
        })

    return sorted(risk_scores, key=lambda x: x["risk_score"], reverse=True)[:5]