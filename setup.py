from pathlib import Path


STRUCTURE = {
    "backend": {
        "src": {
            "api": {
                "app.py": "",
                "routes_health.py": "",
                "routes_rag.py": "",
                "routes_runs.py": "",
            },
            "services": {
                "answer_service.py": "",
                "ingest_service.py": "",
                "retriever_service.py": "",
                "sse.py": "",
            },
            "deps": {
                "container.py": "",
            },
            "schemas": {
                "rag.py": "",
                "runs.py": "",
            },
            "core": {
                "components": {},
                "pipeline": {},
                "utils": {},
                "config": {},
                "entity": {},
                "logging": {},
            },
        },
        "requirements.txt": "",
        "Dockerfile": "",
    },
    "frontend": {
        "app": {
            "page.tsx": "",
            "api": {},  # optional proxy
        },
        "components": {
            "AnswerColumn.tsx": "",
            "CitationsPanel.tsx": "",
            "DebugPanel.tsx": "",
            "History.tsx": "",
        },
        "lib": {
            "sse.ts": "",
            "types.ts": "",
        },
        "Dockerfile": "",
        "package.json": "",
    },
    "docker-compose.yml": "",
}


def create_tree(base: Path, tree: dict):
    for name, content in tree.items():
        path = base / name

        if isinstance(content, dict):
            path.mkdir(parents=True, exist_ok=True)
            create_tree(path, content)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.touch()


def main():
    root = Path.cwd()
    create_tree(root, STRUCTURE)
    print("✅ Backend + Frontend folder structure created successfully.")


if __name__ == "__main__":
    main()
