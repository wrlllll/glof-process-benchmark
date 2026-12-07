from __future__ import annotations

import argparse
import functools
import shutil
import subprocess
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PROJECT_DIR = REPO_ROOT / "frontend" / "research-dashboard"
DIST_DIR = PROJECT_DIR / "dist"


def find_data_app_builder() -> Path:
    cache_root = Path.home() / ".codex" / "plugins" / "cache" / "openai-curated-remote" / "data-analytics"
    candidates = list(cache_root.glob("*/output_formats/html/scripts/data-app.mjs"))
    if not candidates:
        raise FileNotFoundError(
            "未找到 Codex Data App 构建器。请确认 data-analytics 插件已安装。"
        )
    return max(candidates, key=lambda path: path.stat().st_mtime)


def build_dashboard() -> None:
    node = shutil.which("node")
    if node is None:
        raise FileNotFoundError("未找到 node 可执行文件。")
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build_research_dashboard_data.py"), "--complete"],
        cwd=REPO_ROOT,
        check=True,
    )
    for stale_snapshot in DIST_DIR.glob("snapshot.*.json"):
        stale_snapshot.unlink()
    subprocess.run(
        [node, str(find_data_app_builder()), "build", "--project-dir", str(PROJECT_DIR), "--separate-data"],
        cwd=REPO_ROOT,
        check=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="构建并启动 GLOF 研究展示前端。")
    parser.add_argument("--port", type=int, default=4173, help="本地服务端口，默认 4173。")
    parser.add_argument("--build-only", action="store_true", help="只构建，不启动本地服务器。")
    args = parser.parse_args()

    build_dashboard()
    if args.build_only:
        print(f"构建完成：{DIST_DIR / 'index.html'}")
        return 0

    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(DIST_DIR))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"研究展示前端：http://127.0.0.1:{args.port}/")
    print("按 Ctrl+C 停止服务器。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止。")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
