# Power BI: On-Time Performance dashboard (UNTESTED here: needs a Power BI tenant)

## Build the report (Power BI Desktop)
1. Get data -> **Databricks** (or **PostgreSQL** for the local stand-in).
   - Databricks: Server hostname and HTTP path come from the SQL warehouse "Connection details" tab. Sign in with a personal access token.
   - PostgreSQL stand-in: server `localhost:5433`, database `lakehouse`, user `om_reader`.
2. Import `flights` and `delay_events`; also import `delay_cause_codes` from the PostgreSQL reference database.
3. Relationships: `delay_events[flight_id]` -> `flights[flight_id]`, `delay_events[cause_code]` -> `delay_cause_codes[cause_code]`.
4. Measures (DAX) - these must match the glossary definition (arrival delay under 15 minutes, operated flights only):

```dax
Operated Flights = CALCULATE(COUNTROWS(flights), flights[status] = "OPERATED")
On-Time Flights  = CALCULATE(COUNTROWS(flights), flights[status] = "OPERATED", flights[arrival_delay_min] < 15)
OTP %            = DIVIDE([On-Time Flights], [Operated Flights]) * 100
Avg Arrival Delay (min) = CALCULATE(AVERAGE(flights[arrival_delay_min]), flights[status] = "OPERATED")
Carrier-Controllable Delays = CALCULATE(COUNTROWS(delay_events), delay_cause_codes[carrier_controllable] = TRUE())
```

5. Visuals: card `OTP %` (target 85); bar chart `OTP %` by `flights[destination]`; line chart `OTP %` by day;
   donut `delay_events` by `delay_cause_codes[category]`.
6. Publish to a workspace (for example `Airline Ops`). Name the report **Airline On-Time Performance**.

## Let OpenMetadata read it
1. Azure portal -> App registrations -> new app. Note **Application (client) ID** and **Directory (tenant) ID**; create a **client secret**.
2. Power BI Admin portal -> Tenant settings -> enable **Service principals can use read-only admin APIs** (and, for admin APIs, allow the app or its security group).
3. Add the app (or its security group) to the workspace as a member/viewer so it can read it.
4. In OpenMetadata (Classic): Settings -> Services -> Dashboards -> Add -> **Power BI**. Required fields: `clientId`, `clientSecret`, `tenantId`.
   Optional: `useAdminApis` (needs step 2), `hostPort` (default `https://app.powerbi.com`).
5. Add a **Metadata agent**. Under *Lineage Information* give the **database service names** to link to (the field is named `dbServiceNames` in some versions and `dbServicePrefixes` in the newer source; use whatever your form shows),
   e.g. your Databricks service, so OpenMetadata can draw `Databricks table -> Power BI data model -> chart -> dashboard`.
