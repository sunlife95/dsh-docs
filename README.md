# 学习与部署 · 静态站点

两份文档的网页版，纯静态、零依赖、可直接丢到 GitHub Pages。

## 目录结构

```
github-pages/
├── build_site.py          # 生成脚本：Markdown → HTML（无第三方依赖）
├── check_site.py          # 结构自检：标签闭合、锚点、资源引用
├── docs/                  # ← 这就是要发布的目录
│   ├── index.html         # 首页（两张卡片）
│   ├── learning-path.html # 学习路线
│   ├── .nojekyll          # 关掉 Jekyll，保证 assets 原样发布
│   └── assets/
│       ├── style.css      # 全部样式（含深色模式、移动端、打印）
│       ├── app.js         # 1.5 KB：目录跟随滚动高亮
│       └── favicon.svg
└── README.md
```

内容来源是同目录上一级的 Markdown 文件：

- `../ai-learning-path-agent.md` → 学习路线
- `../course/00-总纲.md`、`01-claude-code-101.md`、`02-claude-platform-101.md`、`03-mcp.md` → 课程讲义（35 讲）

## 本地预览

直接双击 `docs/index.html` 即可，不需要起服务器。要更接近线上环境：

```powershell
# 任选其一
python -m http.server 8000 --directory docs
npx serve docs
```

然后打开 <http://localhost:8000>。

## 部署到 GitHub Pages

### 前置

仓库必须是 **public**（私有仓库用 Pages 需要付费计划），否则 Settings 里看不到 Pages。

### 方式一：分支 + /docs（最简单，无需 CI）

```powershell
cd github-pages
git init
git add .
git commit -m "docs: 学习路线与部署方案"
git branch -M main
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git push -u origin main
```

然后：

1. 仓库 **Settings → Pages**
2. **Source** 选 `Deploy from a branch`
3. **Branch** 选 `main`，目录选 **`/docs`**
4. 保存，等 1–2 分钟

地址是 `https://<用户名>.github.io/<仓库名>/`。

> 用 `/docs` 这个目录名不是随便定的：Pages 的分支模式只允许根目录或 `/docs` 两个选择。

### 方式二：GitHub Actions（想加构建步骤时用）

在仓库根放 `.github/workflows/pages.yml`，交给官方 Pages Action 发布 `docs/`。当前站点不需要构建，所以方式一足够；等你把 Markdown 也纳入仓库、想在 CI 里跑 `build_site.py` 时再切换。

### 自定义域名

在 `docs/` 下加一个 `CNAME` 文件，内容写域名（如 `docs.example.com`），再在域名商处加 CNAME 记录指向 `<用户名>.github.io`。

## 更新内容

```powershell
# 1. 改 Markdown（../*.md），或改 build_site.py 里的文案
# 2. 重新生成
python build_site.py
# 3. 自检
python check_site.py
# 4. 提交
git add . && git commit -m "docs: update" && git push
```

`build_site.py` 只覆盖 `docs/*.html`，不会动 `docs/assets/`，所以样式改动可以直接编辑 CSS 后刷新。

## 想改哪些东西

| 想改 | 改哪里 |
|---|---|
| 站点名「学习与部署」 | `build_site.py` 里的 `SITE_NAME` |
| 首页卡片标题/简介 | `build_site.py` 里的 `PAGES` 列表 |
| 配色、字体、间距 | `docs/assets/style.css` 顶部的 CSS 变量 |
| 目录高亮行为 | `docs/assets/app.js` |
| 生成日期 | `build_site.py` 里的 `TODAY` |

## 已知取舍

- **没有搜索**：两个页面、几十个标题，目录够用；真要加搜索再引入索引 JSON
- **没有评论/统计**：刻意不加，避免第三方脚本和追踪
- **Markdown 支持是定制的**：只覆盖标题、段落、列表、任务列表、表格、代码块、引用、加粗、链接。用了其他语法（如脚注、图片）需要先扩展 `convert()`
- **Windows 路径链接会退化成代码块**：原文里的 `D:\...` 链接在网页上不可达，已自动渲染成行内代码

