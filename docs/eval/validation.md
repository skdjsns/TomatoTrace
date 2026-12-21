# v1.3.0-bio3514 验证记录

日期：2026-12-21。测试使用独立数据库，未修改初始提交备份。实际流程日志按角色和结果整理，未收录令牌、数据库连接串和个人路径。

| 检查 | 实测 | 复核入口 |
|---|---|---|
| 后端及数据库 | 95 通过，1 个实时联调默认跳过，依赖库 Authlib 产生 1 条弃用警告 | `python -m pytest -q tests` |
| HTTP 端到端 | 单独 1 通过，真实后端、规则模式，核对问答、事件写入和纠错版本 | `tests/test_end_to_end.py` |
| React | 7 个文件、13 项通过，含批次筛选、时间校验、14 天分段、离群标识与版本切换 | `npm.cmd --prefix frontend test -- --run` |
| 生产构建 | TypeScript 与 Vite 构建成功；主 JS 包超过 500 kB，属于性能提示 | `npm.cmd --prefix frontend run build` |
| 权限 | 创建申请 201，观测员批准 403，管理员批准与模拟分别 200 | `browser-trace.json` |
| 事务 | 未批准的执行被拒绝，回滚后本次申请剩余 0 条 | `tests/test_database_constraints.py` 的 two_step 测试 |
| 并发 | 对同一条新申请同时提交两次批准，再同时提交两次模拟。每组都返回两个 200，其中一次返回 idempotent=true，最后只落一条执行记录 | `concurrent.json`，以及 `backend/resources/actions.py` 中的行锁 |
| 初始快照 | 从空库和 dump 恢复两条路径分别核对 15 个对象数和 10 条查询，均一致 | `recovery.md` 与 `verified-snapshot.json` |
| 数据文件 | 冻结快照的 6 个文件核对长度及 SHA-256，40 张图片逐一比对清单 | `backend/importer.py`、`backend/image_importer.py` |
| 容器 | PostgreSQL 容器重建和持久化通过；应用镜像拉取超时，完整 Compose 未通过验收 | `deployment.md` |

规则模式不评估图像模型效果。performance.md 为本次同数据、同查询的索引前后对照，完整执行计划见 index-benchmark.json。复现流程、数据库名称和端口说明见根目录 README。
