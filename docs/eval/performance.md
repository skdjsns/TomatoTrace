# PostgreSQL Query Performance Evidence

- PostgreSQL: 18.6
- Dataset: 96,768 sensor readings
- Command: `EXPLAIN (ANALYZE, BUFFERS)`

## Sensor window aggregation

```text
QUERY PLAN                                                                                           
-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 GroupAggregate  (cost=0.56..934.72 rows=1 width=72) (actual time=0.852..3.549 rows=6.00 loops=1)
   Group Key: d.metric
   Buffers: shared hit=101
   ->  Nested Loop  (cost=0.56..934.33 rows=51 width=39) (actual time=0.159..2.723 rows=3456.00 loops=1)
         Buffers: shared hit=101
         ->  Index Scan using device_zone_id_metric_key on device d  (cost=0.15..8.17 rows=1 width=64) (actual time=0.026..0.029 rows=6.00 loops=1)
               Index Cond: (zone_id = 'zone-east-north'::text)
               Index Searches: 1
               Buffers: shared hit=2
         ->  Index Scan using sensor_reading_device_id_observed_at_key on sensor_reading sr  (cost=0.42..920.43 rows=573 width=30) (actual time=0.119..0.388 rows=576.00 loops=6)
               Index Cond: ((device_id = d.id) AND (observed_at >= '2026-10-31 00:00:00+08'::timestamp with time zone) AND (observed_at < '2026-11-02 00:00:00+08'::timestamp with time zone))
               Index Searches: 6
               Buffers: shared hit=99
 Planning:
   Buffers: shared hit=286 read=3
 Planning Time: 6.991 ms
 Execution Time: 4.325 ms
(17 rows)
```

## Sensor quality summary view

```text
QUERY PLAN                                                                               
------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 HashAggregate  (cost=1520.47..1520.48 rows=1 width=144) (actual time=20.701..20.708 rows=6.00 loops=1)
   Group Key: d.id
   Batches: 1  Memory Usage: 32kB
   Buffers: shared hit=557
   ->  Nested Loop  (cost=175.96..1509.73 rows=358 width=102) (actual time=1.987..15.242 rows=24192.00 loops=1)
         Buffers: shared hit=557
         ->  Nested Loop  (cost=0.29..16.34 rows=1 width=96) (actual time=0.170..0.224 rows=6.00 loops=1)
               Buffers: shared hit=14
               ->  Index Scan using device_zone_id_metric_key on device d  (cost=0.15..8.17 rows=1 width=96) (actual time=0.025..0.033 rows=6.00 loops=1)
                     Index Cond: (zone_id = 'zone-east-north'::text)
                     Index Searches: 1
                     Buffers: shared hit=2
               ->  Index Only Scan using zone_pkey on zone z  (cost=0.15..8.17 rows=1 width=32) (actual time=0.028..0.029 rows=1.00 loops=6)
                     Index Cond: (id = 'zone-east-north'::text)
                     Heap Fetches: 6
                     Index Searches: 6
                     Buffers: shared hit=12
         ->  Bitmap Heap Scan on sensor_reading sr  (cost=175.67..1453.07 rows=4032 width=29) (actual time=1.377..2.102 rows=4032.00 loops=6)
               Recheck Cond: (d.id = device_id)
               Heap Blocks: exact=312
               Buffers: shared hit=543
               ->  Bitmap Index Scan on sensor_reading_device_id_observed_at_key  (cost=0.00..174.66 rows=4032 width=0) (actual time=1.359..1.359 rows=4032.00 loops=6)
                     Index Cond: (device_id = d.id)
                     Index Searches: 6
                     Buffers: shared hit=231
 Planning:
   Buffers: shared hit=403
 Planning Time: 2.972 ms
 Execution Time: 20.893 ms
(29 rows)
```
