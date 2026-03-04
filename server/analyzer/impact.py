import networkx as nx

def compute_blast_radius(G):
    if len(G.nodes) == 0:
        return []

    total_nodes = len(G.nodes)
    impact_scores = []

    for node in G.nodes:
        # All files that depend (directly or indirectly) on this node
        dependents = nx.ancestors(G, node)

        impact_ratio = len(dependents) / total_nodes

        impact_scores.append({
            "file": node,
            "affected_files": len(dependents),
            "impact_ratio": round(impact_ratio, 3)
        })

    return sorted(
        impact_scores,
        key=lambda x: x["impact_ratio"],
        reverse=True
    )[:5]