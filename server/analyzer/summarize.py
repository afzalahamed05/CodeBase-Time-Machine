def generate_summary(architecture, modules, risks, blast):
    return """
Architecture summary disabled (LLM not configured).

Core files:
{}

Modules detected:
{}

Top risk files:
{}

High impact files:
{}
""".format(
        architecture.get("core_files", [])[:5],
        [m["module_name"] for m in modules],
        [r["file"] for r in risks[:3]],
        [b["file"] for b in blast[:3]],
    )