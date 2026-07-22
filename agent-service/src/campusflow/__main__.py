from __future__ import annotations

import json
import sys

from .service import CampusFlowService


def main() -> None:
    content = " ".join(sys.argv[1:]).strip()
    if not content:
        content = "初赛作品提交截止：2026年7月26日 24:00\n需提交：创意描述、设计稿、作品介绍文档"
    action = CampusFlowService().ingest(content, source="cli-demo")
    print(json.dumps(action.to_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

