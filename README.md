# JournalQuery · 期刊分区与影响因子查询

一个**单文件**期刊查询工具：查中科院分区（FMS / 升级版·基础版）、JCR Q 分区、影响因子（JIF）与学科归属。
零配置即可用内置演示数据；配上随附代理后，可通过 [easyScholar](https://www.easyscholar.cc/) 合规接口查询**真实数据**。

```
journal-query/
├── journal-query.html      # 主程序（纯 HTML+CSS+JS，无构建、无依赖，双击即开）
├── easyscholar-proxy.py    # 可选：本地 CORS 代理（仅标准库，启用实时数据时需要）
├── cloudflare-worker.js    # 可选：公网 CORS 代理（部署到 Cloudflare Workers）
├── wrangler.toml           # Cloudflare Workers 部署配置
└── README.md
```

---

## 1. 直接使用（演示模式）

双击 `journal-query.html` 用浏览器打开即可。此时为 **DEMO 演示模式**：

- 内置 13 条样本，影响因子/分区均为**示例数值**，界面全程标注 `DEMO / 示例`。
- ⚠ **不得用于投稿决策**——仅用于体验界面与功能。

功能：刊名/ISSN/学科三种检索、自动补全、学科筛选、排序、详情弹窗（5 年 IF 柱状图）、
★ 收藏（本地持久化）、☑ 多刊并排对比、CSV 导出、复制指标摘要、键盘导航与无障碍。

### 进阶功能

- **批量查询**（实时模式）：「⇊ 批量查询」粘贴多个刊名（每行一个或逗号分隔），逐条带进度查完，
  失败的刊名会单独列出。每条先经 Crossref 规范化再查，所以不规范写法也能命中。
- **实时结果持久化 + 缓存**：实时查到的期刊存入本地，刷新不丢；7 天内重复查询直接读缓存，
  不再消耗 easyScholar 额度。「✕ 清空工作区」可清空（不影响收藏夹）。
- **收藏夹分组 / 备注**：在详情弹窗给收藏的期刊设「分组」（如"论文A候选"）和「备注」；
  收藏夹顶部按分组筛选；分组/备注会一并写入导出的 CSV。
- **对比导出 / 打印**：对比视图可「导出对比 CSV」或「打印 / 存 PDF」（打印样式已优化，
  只输出对比表，方便发给同事/导师）。

---

## 2. 启用真实数据（实时模式）

真实数据来自 easyScholar 接口。浏览器直连会被 **CORS** 拦截（这是对方服务器的策略，
跟你用 `file://` 还是本地服务器无关），所以需要本机跑一个轻量代理转发。

### 步骤

1. **注册并获取 secret key**：<https://www.easyscholar.cc/console/user/open>

2. **启动代理**（key 放环境变量，前端就不必填、也不会暴露给最终用户）。

   公网版本已部署 Cloudflare Worker：

   ```text
   https://journal-query-proxy.shangzzchin.workers.dev/rank
   ```

   生产环境请把 key 写入 Worker Secret：

   ```powershell
   npx wrangler secret put EASYSCHOLAR_KEY
   ```

   本地开发也可以启动随附 Python 代理：

   ```powershell
   # Windows PowerShell
   $env:EASYSCHOLAR_KEY="你的key"; python easyscholar-proxy.py
   ```
   ```bash
   # macOS / Linux
   EASYSCHOLAR_KEY=你的key python3 easyscholar-proxy.py
   ```
   看到 `easyScholar 代理已启动: http://127.0.0.1:8787/rank` 即成功。

3. **在网页里配置**：打开 `journal-query.html` → 右上角 **⚙ 设置**：
   - 勾选「启用实时查询（easyScholar）」
   - 公网版本默认使用 `https://journal-query-proxy.shangzzchin.workers.dev/rank`
   - 本地代理则填 `http://127.0.0.1:8787/rank`
   - secret key 若已交给代理（步骤 2），此处**留空**
   - 点「测试连接」确认返回正常 → 「保存」

4. 顶部徽标变为 **LIVE 实时数据** 后，输入期刊全名 → 回车 / Search，向 easyScholar 查询。

### 实时模式的特性

- **模糊查询 / 刊名联想（Crossref）**：easyScholar 接口本身只认规范全名、不纠错。为解决
  「刊名不规范查不到」（如 `nature comm`、`plos pathogen`），实时模式下输入框接入了
  [Crossref](https://api.crossref.org) 开放期刊接口做联想：边打边出规范刊名 + ISSN + 出版商，
  选中后自动用规范全名去查 easyScholar，并把 ISSN/出版商回填到结果（easyScholar 本身不返回这些）。
  Crossref 免费、自带 CORS、无需 key，仅用其期刊标题/ISSN 等开放元数据。
- **按刊名查询，不是目录搜索**：easyScholar 逐条返回、不给期刊列表，所以实时模式下
  ISSN/学科检索与本地筛选会停用，改为「查一本累积一本」，查到的刊进入下方工作集，
  收藏/对比/排序/导出照常基于该工作集。
- 偶有 Crossref 的规范名与 easyScholar 库内收录名不完全一致，导致选中后仍查不到；
  此时直接在框里手敲 easyScholar 认的写法即可。
- **字段归一化为 best-effort**：`officialRank.all` 的常见字段（`sciif` / `sciif5` /
  `sci` / `sciUp` / `sciUpTop` / `sciBase` / `ssci` / `jci` …）已映射并在详情页「全部排名」
  表中完整列出；`customRank`（各高校自定义分区）的精确编码尚未用真 key 实测，
  若显示异常，把真实返回的 JSON 贴出来即可校准。

### 代理可配置项（环境变量）

| 变量 | 默认 | 说明 |
|---|---|---|
| `EASYSCHOLAR_KEY` | 空 | secret key；设了前端就不用填 |
| `PORT` | `8787` | 代理监听端口 |
| `CACHE_TTL` | `86400` | 结果缓存秒数，省每日额度 |

---

## 3. 数据与合规说明

- 演示数据仅为界面示例，**不保证准确、不得用于投稿决策**。
- 实时数据准确性以 easyScholar 及中科院文献情报中心分区表官方平台、科睿唯安 JCR 为准。
- 中科院分区存在版本差异（升级版 / 基础版）；影响因子每年由科睿唯安官方更新。
- secret key 仅保存在本机浏览器 `localStorage` 或代理进程内，不上传任何第三方。
- 给客户/团队部署时，建议把 key 放进代理环境变量、前端留空，避免暴露给最终用户。

---

## 4. 技术备注

- 主程序无构建、无第三方依赖；字体走 Google Fonts CDN（离线则回退到本地衬线/等宽字体）。
- 收藏与设置存于 `localStorage`（键名 `jq_favorites_v1` / `jq_settings_v1`）。
- 代理仅依赖 Python 3 标准库，无需 `pip install`。

Build 2026.05
