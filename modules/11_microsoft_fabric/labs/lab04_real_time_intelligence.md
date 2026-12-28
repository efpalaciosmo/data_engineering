# Lab 04 · Real-Time Intelligence

1. Create an **Eventhouse** `eh_telemetry` (a KQL database is created with it).
2. Create an **Eventstream** `es_bikes` with the *Sample data → Bicycles* source (or *Stock market*).
   Add a destination: the KQL database, new table `bikes_raw`. Add a second destination: a Lakehouse
   table, to see the same stream landing as Delta.
3. In the Eventstream editor add a **transformation**: *Group by* with a tumbling window of 1 minute,
   counting events per `Neighbourhood`, routed to a derived stream/table `bikes_1min`.
4. Open a **KQL queryset** and solve `exercises/kql_exercises.kql` against `bikes_raw`
   (column names may differ slightly; run `bikes_raw | take 10` first and adapt).
5. Create a **materialized view** `bikes_latest = bikes_raw | summarize arg_max(Timestamp, *) by BikepointID`.
6. Pin 2 queries to a **Real-Time Dashboard** with auto refresh.
7. Create an **Activator** rule: alert when `No_Empty_Docks` drops below 2 for a station for 5 minutes.
8. Enable **OneLake availability** on `bikes_raw` and query it from a lakehouse notebook as Delta.
