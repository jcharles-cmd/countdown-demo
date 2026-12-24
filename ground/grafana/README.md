# Grafana Cloud console (instructor screen)

Grafana Cloud's free tier is enough. The MQTT data source streams live telemetry; it does not store history,
so the graphs fill from the moment the dashboard opens.

1. Create a free account at [grafana.com](https://grafana.com/auth/sign-up/create-user) and a stack
   (for example `dm1lab`).
2. In your stack: **Connections → Add new connection → MQTT → Install**.
3. **Add new data source** (MQTT):
   - URI: `tls://<your-broker-address>:8883` (EMQX: the **Address** on the deployment Overview page)
   - Authentication: username `dm1-ground` and its password
   - Leave **Skip TLS Verification** off
   - Save & test: it should say MQTT Connected.

   Public test broker instead (bench tests only): URI `tcp://broker.hivemq.com:1883`, no username or password.
4. **Dashboards → New → Import** → upload `dm1-console.json` → pick the MQTT data source.
5. At the top, set **Mission** (`DM1`) and **Spacecraft callsign** (for example `HALCON-1`).
   Duplicate the browser tab for a second spacecraft.

Check it with the rehearsal tool before a session:

```
export DM1_BROKER=<your-cluster-url> DM1_USER=dm1-ground
python tools/fake_spacecraft.py --callsign HALCON-1 --fault battery
```

If a panel shows "No data" while Mission Control shows the spacecraft, open the panel, check the topic reads
`cdlab/v1/${mission}/${callsign}/tlm`, and pick the field by name under **Value options → Fields**.

If the graphs say "A query returned a time field with null values" while the number tiles work, reload the
dashboard once the spacecraft is sending (a field such as the air temperature can start as null and arrive
later, which changes the stream's columns mid-way). The dashboard from version 2 on also filters out rows
with an empty time on every graph, so re-import `dm1-console.json` (Import → upload → **Overwrite**) if yours is older.
