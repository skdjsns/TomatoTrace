# PostgreSQL 复合索引对照实验

2026-12-21。Windows 11，Intel Core i5-13500HX（14 核 20 线程），16 GiB RAM，PostgreSQL 18.6，shared_buffers 128 MB。单客户端、热缓存。对象为隔离恢复库中的 96,768 条模拟读数。执行脚本只在本会话产生临时表与索引，不修改正式表和现有约束。

## 对照设计

使用 `CREATE TEMP TABLE sensor_reading ... AS SELECT * FROM public.sensor_reading` 复制相同数据后 ANALYZE。临时同名表优先于 public 表。先测无索引基线，再在同一临时表上建唯一 B-tree `(device_id, observed_at)`。两组都使用原始 Q1 和 Q2，禁用自动预编译，不强制索引。每组每条查询预热 3 次，再运行 15 次 `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`。只计 Execution Time，不含客户端绘图和规划时间。比较有序结果 SHA-256，分别一致。

| SQL | 无索引中位数（范围），ms | 有索引中位数（范围），ms | 耗时比 | 返回 |
|---|---:|---:|---:|---:|
| Q1 东棚北区 10/31 至 11/01，分指标和单位聚合 | 10.219（9.597–10.843） | 1.538（1.457–1.632） | 6.64 | 6 行 |
| Q2 东棚北区空气湿度 10/27 至 10/29 前，升序限 50 行 | 9.256（8.619–9.950） | 0.143（0.137–0.152） | 64.73 | 50 行 |

基线两次都顺序读取 96,768 行，按时间保留 13,824 行再关联设备。有索引时 Q1 对 6 台设备各读 576 行，Q2 对 1 台设备读取 576 行后排序取前 50 行。两次计划均使用 Index Scan。该索引约 4.90 MiB，写入时还要维护索引。正式库已有等价唯一键，本实验仅隔离索引作用，不代表对现有系统再添加索引后的增益。先后顺序、缓存和后台任务均可能影响时间，不外推到其他数据规模。

## 复查

在新建的验证库中加载提交快照，设置 DATABASE_URL，运行 `python scripts/benchmark_indexes.py --hardware "CPU / RAM" --output benchmark-local.json`，输出文件名需未被占用。`index-benchmark.json` 包含 SQL、硬件、60 个正式样本、接近中位数的执行计划及结果摘要。具体数值因硬件而异。
