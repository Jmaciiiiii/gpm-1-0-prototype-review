# 绩效中心1.0原型评审发布仓库

本仓库只维护可评审的原型、产品需求文档、AI研发交付说明和发布记录，不存放前后端源码。

## 自动流程

每次更新按以下顺序执行：

1. 修改统一原型与交付文档。
2. 在两份文档中追加版本记录。
3. 运行 `python scripts/sync_release.py` 同步发布内容。
4. 运行 `python scripts/check_release.py` 检查结构并生成评审压缩包。
5. 提交并推送至私有 GitHub 仓库。
6. GitHub Actions 生成可下载制品；配置 Cloudflare 凭据后同步发布受控公网地址。

如果 Git HTTPS 被网络阻断，可运行 `python scripts/push_via_github_api.py`，通过已登录的 GitHub CLI API 发布当前本地提交。

## 目录

- `public/index.html`：统一原型入口。
- `public/deliverables/`：产品需求文档和 AI研发交付说明。
- `docs/`：用于版本检查的 Markdown 源文件。
- `scripts/`：同步和发布检查脚本。
- `dist/`：CI 或本地生成的评审压缩包。

## 访问边界

原型包含内部需求内容。仓库保持私有，不直接启用无访问控制的 GitHub Pages。Cloudflare Pages 部署需配合团队访问策略。
