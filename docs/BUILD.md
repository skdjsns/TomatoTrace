# 课程附件维护

- 报告：从 `docs/report/db/` 执行 `quarto render tomato-trace-report.qmd --to pdf`，要求 Quarto 与 XeLaTeX。QMD 引用 `../assets`。报告中的时间、范围、分区、备份摘要必须与交付物一致。
- 幻灯片：以 `docs/slides/db/bio3514-database-slides.pptx` 为 V2 可编辑母稿。请先安装 Noto Sans SC。修改内容后同步页内备注和 `bio3514-database-notes.md`，重新导出 `bio3514-database-slides.pdf`。用每页 2048 × 1152 的全页图更新 `bio3514-database-slides-projection.pptx`，保留备注，逐页核对顺序和内容。
- 旧版工具：`docs/slides/db/build_bio3514_database_deck.js`、同目录的 `assets/` 和 `scripts/normalize_deck.py` 对应旧稿。它们不能重建 V2，运行时会改写同名主稿。如需复现旧版，请在 `v1.3.0-bio3514` 的独立副本中操作。
- 图：完整 ER、核心关系、范式对比和架构的可编辑源文件为 `docs/diagrams/*.mmd`。本机使用 Mermaid CLI 10.9.1。Chrome 安装位置不同请先修改随附配置，更新图片后将 core、normalization 与 architecture 的 PNG 同步到报告资源目录，并核对 V2 对应页的关系和字段。
- 发布：每次对源码、报告或 Slides 的改动都需要新版本、新提交与新清单。仅在真实仓库地址可供访问后写入仓库链接；不要将本机网页地址代替源码仓库。
- 性能图的数据源为 docs/eval/index-benchmark.json。重测先生成另一份 JSON，按同一计算口径核对后再更新报告和 Slides。
