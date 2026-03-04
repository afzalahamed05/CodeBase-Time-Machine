import os
import shutil
import zipfile
import stat
import time
from git import Repo

REPO_DIR = "repos"
UPLOAD_DIR = "uploads"

# folders to completely ignore
IGNORE_DIRS = {
    "node_modules", "dist", "build", ".git", ".venv",
    "__pycache__", ".next", ".cache", "coverage",
    "out", "target", "bin", "obj"
}

# file types we actually care about
EXT_MAP = {
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "react",
    ".tsx": "react",
    ".py": "python",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".cpp": "cpp",
    ".c": "c",
    ".cs": "csharp"
}
CONFIG_FILES = {
    "vite.config.js",
    "tailwind.config.js",
    "postcss.config.js",
    "eslint.config.js",
    "webpack.config.js",
    "babel.config.js",
    "jest.config.js",
    "tsconfig.json",
    "package.json"
}
def classify_file(path: str):
    name = os.path.basename(path)

    if name in CONFIG_FILES:
        return "config"

    # test files
    if ".test." in name or ".spec." in name:
        return "test"

    # actual app code
    return "source"
def ensure_dirs():
    os.makedirs(REPO_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
def handle_remove_readonly(func, path, exc):
    # Windows locks git files as readonly
    os.chmod(path, stat.S_IWRITE)
    func(path)


def safe_rmtree(path):
    if not os.path.exists(path):
        return

    for _ in range(5):  # retry loop
        try:
            shutil.rmtree(path, onexc=handle_remove_readonly)
            return
        except Exception:
            time.sleep(0.5)

    raise Exception(f"Failed to delete folder: {path}")

def clone_repo(url: str) -> str:
    ensure_dirs()

    name = url.split("/")[-1].replace(".git", "")
    path = os.path.join(REPO_DIR, name)

    # important fix
    safe_rmtree(path)

    Repo.clone_from(url, path)
    return path


def extract_zip(zip_path: str) -> str:
    ensure_dirs()

    name = os.path.basename(zip_path).replace(".zip", "")
    dest = os.path.join(UPLOAD_DIR, name)

    if os.path.exists(dest):
        shutil.rmtree(dest)

    os.makedirs(dest, exist_ok=True)

    with zipfile.ZipFile(zip_path, 'r') as z:
        z.extractall(dest)

    return dest


def detect_language(filename: str):
    _, ext = os.path.splitext(filename)
    return EXT_MAP.get(ext.lower())


def collect_files(root_path: str):
    results = []

    for root, dirs, files in os.walk(root_path):
        # remove ignored directories from traversal
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]

        for file in files:
            lang = detect_language(file)
            if not lang:
                continue

            full_path = os.path.join(root, file)

            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()

                file_type = classify_file(full_path)

                results.append({
                    "path": os.path.relpath(full_path, root_path),
                    "language": lang,
                    "type": file_type,
                    "content": content
                })

            except Exception:
                # skip binary or unreadable files
                pass

    return results


def ingest_from_github(url: str):
    path = clone_repo(url)
    return collect_files(path)


def ingest_from_zip(zip_path: str):
    path = extract_zip(zip_path)
    return collect_files(path)