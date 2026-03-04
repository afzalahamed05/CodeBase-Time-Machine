import networkx as nx
import os


def normalize_import(current_file, imp):
    """
    Resolve relative imports only.
    Ignore external packages.
    """
    if not imp.startswith("."):
        return None

    base_dir = os.path.dirname(current_file)
    resolved = os.path.normpath(os.path.join(base_dir, imp))

    return resolved.replace("\\", "/")


def match_file(target_path, file_map):
    """
    Try to match normalized import path
    against actual files.
    """
    for path in file_map:
        # exact match
        if path == target_path:
            return path

        # match with extension
        if path.startswith(target_path + "."):
            return path

        # match index file (folder import)
        if path.startswith(target_path + "/index"):
            return path

    return None


def build_graph(parsed_files):
    G = nx.DiGraph()

    # Normalize all paths
    file_map = {
        f["path"].replace("\\", "/"): f
        for f in parsed_files
    }

    # Add all files as nodes
    for path in file_map:
        G.add_node(path)

    # Add dependency edges
    for file in parsed_files:
        src = file["path"].replace("\\", "/")

        for imp in file.get("imports", []):
            target = normalize_import(src, imp)
            if not target:
                continue

            matched = match_file(target, file_map)
            if matched:
                G.add_edge(src, matched)

    return G


def analyze_graph(G):
    if len(G.nodes) == 0:
        return {}

    in_deg = dict(G.in_degree())
    out_deg = dict(G.out_degree())
    central = nx.betweenness_centrality(G)

    core_files = sorted(central, key=central.get, reverse=True)[:5]
    entry_points = [n for n in G.nodes if in_deg[n] == 0]
    leaf_nodes = [n for n in G.nodes if out_deg[n] == 0]

    return {
        "core_files": core_files,
        "entry_points": entry_points,
        "leaf_files": leaf_nodes
    }


def export_graph(G):
    """
    Export graph in frontend-friendly format.
    """
    nodes = [{"id": n} for n in G.nodes()]
    edges = [
        {"source": u, "target": v}
        for u, v in G.edges()
    ]

    return {
        "nodes": nodes,
        "edges": edges
    }