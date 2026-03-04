import networkx as nx
import community as community_louvain


def name_module(files):
    if not files:
        return "unknown"

    folder_counts = {}

    for f in files:
        parts = f.split("/")
        if len(parts) >= 3:
            folder = parts[0] + "/" + parts[1]   # e.g. src/pages
        elif len(parts) >= 2:
            folder = parts[0]
        else:
            folder = "root"

        folder_counts[folder] = folder_counts.get(folder, 0) + 1

    best = max(folder_counts, key=folder_counts.get)

    return best.replace("src/", "")


def detect_modules(G):
    if len(G.nodes) == 0:
        return {}

    UG = G.to_undirected()
    partition = community_louvain.best_partition(UG)

    modules = {}
    for file, module_id in partition.items():
        modules.setdefault(module_id, []).append(file)

    return modules


def module_summary(modules, G):
    result = []

    for mid, files in modules.items():

        internal_edges = 0
        external_edges = 0

        for f in files:
            for neighbor in G.neighbors(f):
                if neighbor in files:
                    internal_edges += 1
                else:
                    external_edges += 1

        cohesion = internal_edges / (external_edges + 1)

        module_name = name_module(files)

        result.append({
            "module_id": mid,
            "module_name": module_name,
            "size": len(files),
            "cohesion": round(cohesion, 2),
            "files": files[:5]
        })

    return sorted(result, key=lambda x: x["cohesion"], reverse=True)
def module_map(modules):
    file_to_module = {}
    for m in modules:
        for f in m["files"]:
            file_to_module[f] = m["module_id"]
    return file_to_module