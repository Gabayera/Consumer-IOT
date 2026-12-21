# Consumer design for the `sensor` Kafka topic

[View the five-page illustrated brief](consumer-design.pdf) · [Edit the three diagrams in Draw.io](architectures.drawio)

**Start with A, one consumer and a PostgreSQL outbox.** The generator averaged 1.68 events per second across 49 zones. Keep history, the latest valid reading, alarm state and pending work in PostgreSQL. Update Redis and deliver notifications asynchronously. This keeps the alarm decision consistent with the reading that caused it, even when Redis or a webhook is unavailable.

| Design | Choose it when | Main cost |
| --- | --- | --- |
| [A · Transactional outbox](#a--transactional-outbox) | One team owns ingestion and the rules are per zone | A database outage delays new alarm decisions |
| [B · Independent consumer groups](#b--independent-consumer-groups) | Alerts must continue while the history writer is offline, or writers need separate scaling | More services, separate recovery paths and temporary disagreement between views |
| [C · Kafka Streams](#c--kafka-streams) | Rules depend on time windows, joins or many zones | Stateful processing, more topics and explicit late-data handling |

## What the sources produce

The active [application](../../faker/app.py#L9-L22) starts three [controllers](../../faker/controller/controller.py#L19-L43). Each sensor independently publishes a UTF-8 JSON object to Kafka topic **`sensor`** via [KafkaClient](../../faker/async_kafka_client.py#L25-L45). The MQTT client is unused in this path. [Compose](../../faker/docker-compose.yml#L3-L26) provides one broker at `kafka:29092` inside the network or `localhost:9092` from the host. Topic auto-creation is enabled. The file does not establish the actual partition count.

I analyzed **24,221 generated messages** in [the producer log](../../faker/logs/my_app.log) from 05:15 inclusive to 09:15 exclusive on 20 December 2026, using the log clock. I counted sensor dictionaries before publication. Kafka receipt and production throughput remain unverified. The busiest one-second bucket had eight messages. The configured mean rate of 22/15 + 27/125 ≈ 1.68 events/s implies about **145,000 events/day** of continuous operation.

| Source | Main Hall | First Hall | Second Hall | Zones | Interval | Sample events | Current values, raw range |
| --- | --- | --- | --- | ---: | --- | ---: | --- |
| [Temperature and humidity](../../faker/sensors/temp_humidity_sensor.py) | Z1–6 | Z1 | Z1–15 | 22 | 10–20 s | 21,106 | `T_N` −329…519, `H_N` −385…364 |
| [Light](../../faker/sensors/light_sensor.py) | Z7–8 | Z2–3 | Z16–25 | 14 | 120–130 s | 1,617 | `L_N` −31…102 |
| [CO₂ and TVOC](../../faker/sensors/co2_tvoc_sensor.py) | Z9 | Z4 | Z26 | 3 | 120–130 s | 344 | `C_N` −42…30, `V_N` 6…70 |
| [P100](../../faker/sensors/p100_sensor.py) | — | Z5–14 | — | 10 | 120–130 s | 1,154 | `P_N` −136…320 |

### Transformation contract

One message combines [controller fields](../../faker/controller/base_controller.py#L57-L68) with **one zone**. For example, the Second Hall reading at 05:28:37.674 contained the following fields, among others.

| Input | Meaning in the normalized event |
| --- | --- |
| `ID = 5300343232510b37353341`, `D_LB = Second Hall` | Keep the controller ID as a string. Use the label for display. |
| `T = 1`, `ETH`, `GSQ`, `CR`, `AC`, `BAT`, `SV` | Repeated controller metadata. Top-level `T` belongs to the controller. |
| `Z1_LB = Zone 1`, `Z1_ER = 0` | Extract zone number 1 from the prefix. Keep label and error flag. |
| `Z1_T_N = 64`, `Z1_H_N = 38` | Store temperature and humidity together in one zone event. |
| `Z1_T_H = 50`, `Z1_T_L = 43` | Preserve reported high and low for diagnostics. Calculate trusted extrema from history. |

Parse the full numeric prefix, including multi-digit zones such as `Z15_`. Require one consistent zone per message, a nonempty ID and a recognized set of numeric current fields. Map the suffixes in the table to stable metric names. Keep the original payload alongside the normalized values. If the inventory can change, add a stable sensor ID before moving or renumbering sensors.

**Quality matters for rules.** The generator uses unbounded random walks and declares no measurement units or scale. In the sample, 12,668 humidity values were outside 0–100. The [temperature high comparison](../../faker/sensors/temp_humidity_sensor.py#L31-L36) compares a value to itself, leaving `T_H` fixed at 50 even when 11,418 current readings exceeded it. The [battery update](../../faker/controller/base_controller.py#L43-L49) also uses equality checks in place of assignment. Validate units, expected ranges and error semantics before setting live rules. All observed error flags were zero.

### Define “last” before choosing a design

- **Identity.** The publisher supplies no event ID, key, observation time or sequence. Use the original Kafka topic, partition and offset as a retry identity for the lifetime of that topic. Preserve it through every transformation. A producer republishing the same reading at a new offset requires a stable producer-generated ID to detect the duplicate.
- **Order.** Check the partition count first. With one partition, consume in offset order. With multiple unkeyed partitions, define the provisional order as the order accepted by a serialized per-zone writer, or rekey into a dedicated ordered topic. This cannot recover original measurement order. Never compare offsets across partitions. [Kafka ordering and delivery semantics](https://kafka.apache.org/42/design/design/)
- **Preferred producer additions.** Key messages by controller ID and zone. Add an event ID, UTC observation time, a persistent per-zone sequence, units and schema version. Until then, keep Kafka record time and ingestion time distinct. Use a monotonic per-zone database revision for cache updates. Once source sequences exist, keep late readings in history without rewinding live state.

## A · Transactional outbox

![One consumer writes history, state and jobs in PostgreSQL. Workers refresh Redis and deliver notifications.](a-outbox.svg)

Use one service with an ingestion loop and two independent worker loops. A [transactional outbox](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html) is a table of pending jobs saved in the same transaction as the reading.

1. **Validate and deduplicate.** Disable automatic offset commits. Parse each record and normalize its fields. In PostgreSQL, insert the event using a unique source identity. A duplicate skips all effects, including alarm counters. Persist malformed input with raw bytes, source coordinates and reason in a quarantine table before acknowledging it.
2. **Transform under a per-zone lock.** Append history, advance the latest valid zone state and evaluate the rule against its previous state. Save the updated counters, a cache refresh job and any alarm transition jobs in the same transaction. Preserve flagged readings in history. By default, treat a nonzero error flag as suspect pending confirmation of its meaning.
3. **Acknowledge after commit.** Commit only the next offset after the contiguous successfully handled records in each partition. On database failure, pause and retry with backoff. A crash between database commit and offset commit causes a safe replay.
4. **Deliver asynchronously.** The cache worker reads the latest committed row and atomically updates Redis only if its revision is newer. Coalesce pending cache refreshes by zone. The notification worker preserves transition order per alarm, retries with backoff and records delivery attempts. Keep failed jobs available for inspection.

| Store | Key and contents |
| --- | --- |
| PostgreSQL `sensor_event` | One row per source event with unique identity, controller, zone, sensor family, timestamps, quality, normalized metrics and raw JSON. Index controller, zone and descending record time for history queries. |
| PostgreSQL `zone_latest` | One row per controller and zone with latest good values, revision, last-seen time, last-good time and quality. Rebuild Redis from these rows. |
| PostgreSQL `alarm_state` | Controller, zone and rule ID with active flag, consecutive sample count, rule version, opening event and last evaluated event. |
| PostgreSQL `outbox` | Job ID, destination, zone, revision or transition ID, payload, retry time, attempts and completion status. |
| Redis `iot:zone:{controller_id}:{zone}` | Mirror the zone row for fast reads. Use a separate `iot:controller:{controller_id}` entry if controller metadata is needed. A single zone update must leave sibling zones intact. |

A cache miss can read through to `zone_latest`. Show the age of the last good reading even when the sensor stops reporting. As an initial stale-data policy, mark a zone stale after three maximum reporting intervals, 60 seconds for temperature/humidity and 390 seconds for the other families. A stale zone is not evidence that an active alarm has cleared.

## B · Independent consumer groups

![One normalizer feeds a keyed Kafka topic read independently by history, cache and rule groups.](b-consumer-groups.svg)

A normalizer writes `readings.v1` keyed by controller and zone. Publish before acknowledging the raw record and preserve its original identity. Three distinct groups each receive the full stream. The history group inserts events once, the cache group applies newer versions and the rule group performs the stateful transformation. Give the rule group independent durable storage for its state, processed IDs and notification outbox if alerts must survive a history database outage.

Each group commits after its own successful write. Use Kafka transactions for the normalizer or deduplicate original identities downstream. Retain readings long enough for the slowest group to recover. Rebuild Redis from the latest history per zone and then catch up from a recorded offset. Track each group's lag separately.

## C · Kafka Streams

![Kafka Streams maintains window state and emits readings, compacted last values and alert transitions to three topics.](c-streams.svg)

A [Kafka Streams topology](https://kafka.apache.org/42/streams/architecture/) normalizes, repartitions and maintains state by zone. For a rule such as “three zones in one hall exceed the threshold within five minutes,” regroup by controller and count distinct zones. Decide how late data affects closed windows. Until observation timestamps exist, such windows describe arrival time.

Write full readings to a time-retained topic, current snapshots to a [compacted topic](https://kafka.apache.org/42/design/design/) and transitions to a separate alert topic. Rebuild Redis from snapshots without resending alarms. Kafka transactions can coordinate input offsets, state and Kafka outputs. PostgreSQL, Redis and external notification delivery still require their own duplicate protection.

## Worked alarm example

Use **raw mock units** for this example. For each controller, zone and rule, open after two consecutive valid `T_N > 60` readings. Clear after two consecutive `T_N ≤ 55` readings. Reset the pending count when a qualifying run breaks. Hold the active state between the thresholds. A duplicate never counts twice. A suspect sample or stale gap breaks confirmation without clearing an active alarm.

| Second Hall, zone 1 | Current readings in log order | Decision |
| --- | --- | --- |
| 05:28:04–05:28:24 | 54, 62 | First high sample, wait |
| 05:28:37 | 64 | Open and enqueue one notification |
| 05:28:48–05:29:31 | 71, 77, 75, 63 | Stay active, suppress repeats |
| 05:29:51–05:30:04 | 50, 53 | Clear and enqueue one recovery |

Across all 22 temperature zones, **10,301 readings exceeded 60**. Replaying the four-hour sample in log order, starting each zone clear and applying no physical range filter, produced **105 openings and 93 recoveries**. Twelve alarms remained open at the end. Confirmation adds one reporting interval after the first breach, usually 10–20 seconds. Choose a single-sample rule if brief spikes matter.

Give each transition a stable ID derived from the rule, zone identity, triggering event and transition type. Include the observed value, threshold, timestamp and labels in the notification. Send the ID as the provider's idempotency key if supported. If the provider accepts a request and the response is lost, retries can otherwise deliver duplicates. Suppress outbound notifications during intentional historical backfills.

## Checks before implementation

- Confirm topic partitions, retention, expected history lifetime, unit scaling, acceptable alarm delay and notification channel. The single-broker Compose setup is a development environment.
- Test same-numbered zones in different halls, two zones in one hall, a replay after database commit, an old cache job arriving late, an invalid record, a Redis flush and a webhook timeout.
- Monitor consumer lag, age of the oldest pending job per destination, quarantined records, stale zones and alarm delivery latency. A producer-side gap is also possible because the [sender](../../faker/async_kafka_client.py#L34-L45) logs a final send error without requeueing that message.
