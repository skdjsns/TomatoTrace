# 初始快照的独立恢复与复核

2026-12-21 · PostgreSQL 18.6 · Windows · 版本 v1.3.0-bio3514

归档 `database/tomato_trace.dump` 是 2026-11-03 16:46 生成的 PostgreSQL custom 备份。SHA-256：`6A5825D7156EC086C1E9BBFC456DC805EE704CA436C0F865A4E62D2EF761CEA5`。这是课程初始快照，与演示后保存的运行库不同。恢复操作没有接触原业务库。

1. 在全新集群创建两个独立空库。重建库按 001–008 迁移并导入，首次图像新增 40，重复运行时识别同一个清单批次，图像新增 0。
2. 另一个空库直接使用 `pg_restore --no-owner --no-privileges --exit-on-error` 恢复本包备份；不再初始化、不拿旧环境的演示结果填补空表。
3. 两个数据库分别用 `python scripts/verify_snapshot.py` 在只读事务中执行十条 SQL。对象数、输出列、结果行数和记录的样本值一致。明细见 `verified-snapshot.json`。原生复建、dump 独立恢复、容器初始化和保留卷重建后四份 JSON 内容一致。容器仅验证了数据库服务。

| 对象 | 空库导入 | 独立恢复 |
|---|---:|---:|
| greenhouse | 2 | 2 |
| zone | 4 | 4 |
| device | 24 | 24 |
| camera | 4 | 4 |
| sensor_reading | 96,768 | 96,768 |
| image_record | 40 | 40 |
| agronomic_event | 40 | 40 |
| knowledge_chunk | 48 | 48 |
| vision_run | 0 | 0 |
| ai_session | 0 | 0 |
| evidence_record | 0 | 0 |
| tool_call | 0 | 0 |
| action_request | 0 | 0 |
| action_execution | 0 | 0 |
| schema_migrations | 8 | 8 |

Q1–Q10 行数为 6、50、50、20、0、8、0、5、0、0。Q1 东棚北区两天空气湿度有效数 576，均值 73.232%；Q2 首行 80.100%，Q8 有一台设备缺测 72 条，可用率 98.21%。有界查询不代表所有匹配记录的总量。检查的是行数、列和代表值，不是所有随机 ID 逐字节相同。

初始证据、动作、模型运行为空是预期行为。网页操作用另一隔离库，结果不能回填为初始库行数。
