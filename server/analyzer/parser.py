from tree_sitter import Parser
from tree_sitter_language_pack import get_language
def get_language_for_file(file_path: str, lang_hint: str = ""):
    path_lower = file_path.lower()
    ext = path_lower.split('.')[-1] if '.' in path_lower else ""
    hint_lower = lang_hint.lower()

    if ext in ('js', 'jsx') or 'javascript' in hint_lower or 'react' in hint_lower:
        return get_language('javascript')
    elif ext in ('ts', 'tsx') or 'typescript' in hint_lower:
        # 'tsx' grammar for JSX + types
        if ext == 'tsx' or 'tsx' in hint_lower:
            return get_language('tsx')
        return get_language('typescript')
    elif ext == 'py' or 'python' in hint_lower:
        return get_language('python')
    # Add more easily later, e.g.:
    # elif ext == 'go': return get_language('go')
    else:
        return get_language('javascript')  # safe fallback

def get_text(node, source_code):
    return source_code[node.start_byte:node.end_byte].decode("utf-8", errors="ignore")

def extract_imports(tree, code_bytes):
    imports = []

    cursor = tree.walk()

    def visit(node):
        if node.type == "import_statement":
            for child in node.children:
                if child.type == "string":
                    imports.append(get_text(child, code_bytes).strip('"').strip("'"))

        for child in node.children:
            visit(child)

    visit(cursor.node)
    return imports

def extract_functions(tree, code_bytes):
    funcs = []

    cursor = tree.walk()

    def visit(node):
        # Classic function declaration
        if node.type == "function_declaration":
            for child in node.children:
                if child.type == "identifier":
                    funcs.append(get_text(child, code_bytes))

        # Class method
        if node.type == "method_definition":
            for child in node.children:
                if child.type == "identifier":
                    funcs.append(get_text(child, code_bytes))

        # Arrow / function expression (React common)
        if node.type == "variable_declarator":
            name = None
            is_func = False
            for child in node.children:
                if child.type == "identifier":
                    name = get_text(child, code_bytes)
                if child.type in ("arrow_function", "function_expression"):
                    is_func = True
            if name and is_func:
                funcs.append(name)

        # Exported default function
        if node.type == "export_default_declaration":
            for child in node.children:
                if child.type == "function_declaration":
                    for sub in child.children:
                        if sub.type == "identifier":
                            funcs.append(get_text(sub, code_bytes) + " (default)")

        # Python fallback
        if node.type == "function_definition":
            for child in node.children:
                if child.type == "identifier":
                    funcs.append(get_text(child, code_bytes))

        for child in node.children:
            visit(child)

    visit(cursor.node)
    return funcs

def extract_exports(tree, code_bytes):
    exports = []

    cursor = tree.walk()

    def visit(node):
        if node.type == "export_statement":
            for child in node.children:
                if child.type in ("lexical_declaration", "variable_declaration"):
                    for decl in child.children:
                        if decl.type == "variable_declarator":
                            for sub in decl.children:
                                if sub.type == "identifier":
                                    exports.append(get_text(sub, code_bytes))
                elif child.type == "identifier":
                    exports.append(get_text(child, code_bytes))

        if node.type == "export_default_declaration":
            exports.append("default")
            for child in node.children:
                if child.type == "identifier":
                    exports.append(get_text(child, code_bytes) + " (as default)")
                elif child.type == "function_declaration":
                    for sub in child.children:
                        if sub.type == "identifier":
                            exports.append(get_text(sub, code_bytes) + " (default)")

        for child in node.children:
            visit(child)

    visit(cursor.node)
    return exports

def parse_file(file):
    if file["type"] != "source":
        return None

    language = get_language_for_file(file["path"], file.get("language", ""))

    parser = Parser(language)  # fresh parser

    code_bytes = file["content"].encode("utf-8")
    tree = parser.parse(code_bytes)

    imports = extract_imports(tree, code_bytes)
    functions = extract_functions(tree, code_bytes)
    exports = extract_exports(tree, code_bytes)

    return {
        "path": file["path"],
        "language": file["language"] or "detected",
        "imports": imports,
        "functions": functions,
        "exports": exports,
        "content": file["content"]
    }