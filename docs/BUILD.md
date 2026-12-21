# 课程附件维护

- 报告：从 `docs/report/db/` 执行 `quarto render tomato-trace-report.qmd --to pdf`，要求 Quarto 与 XeLaTeX。QMD 引用 `../assets`。报告中的时间、范围、分区、备份摘要必须与交付物一致。
- 幻灯片：可直接在 PowerPoint 编辑附带的 PPTX。若使用原 JS 工程重建，需安装 pptxgenjs 4；资源在 `docs/slides/db/assets/`。重新生成后用 `python scripts/normalize_deck.py` 整理单层图表与母版声明，再使用 PowerPoint 或 LibreOffice 导出 PDF。编辑讲稿时同步调整每页备注。
- 图：完整 ER、核心关系、范式对比和架构的可编辑源文件为 `docs/diagrams/*.mmd`。本机使用 Mermaid CLI 10.9.1。Chrome 安装位置不同请先修改随附配置，更新图片后将 core、normalization 与 architecture 的 PNG 同步到报告资源目录，core 和 normalization 还需同步至 Slides 资源目录。
- 发布：每次对源码、报告或 Slides 的改动都需要新版本、新提交与新清单。仅在真实仓库地址可供访问后写入仓库链接；不要将本机网页地址代替源码仓库。
- 性能图的数据源为 docs/eval/index-benchmark.json。重测先生成另一份 JSON，按同一计算口径核对后再更新报告和 Slides。
