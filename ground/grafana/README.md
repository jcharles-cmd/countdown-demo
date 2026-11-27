# Grafana Cloud console (instructor screen)

Grafana Cloud's free tier is enough. The MQTT data source streams live telemetry; it does not store history,
so the graphs fill from the moment the dashboard opens.

1. Create a free account at [grafana.com](https://grafana.com/auth/sign-up/create-user) and a stack
   (for example `dm1lab`).
2. In your stack: **Connections → Add new connection → MQTT → Install**.
3. **Add new data source** (MQTT):
   - URI: `tcp://broker.hivemq.com:1883`
   - Username and password: leave empty (public broker)
   - Save & test.
4. **Dashboards → New → Import** → upload `dm1-console.json` → pick the MQTT data source.
5. At the top, set **Mission** (`DM1`) and **Spacecraft callsign** (for example `HALCON-1`).
   Duplicate the browser tab for a second spacecraft.

Check it with the rehearsal tool before a session:

```
python tools/fake_spacecraft.py --callsign HALCON-1 --fault battery
```

If a panel shows "No data" while Mission Control shows the spacecraft, open the panel, check the topic reads
`cdlab/v1/${mission}/${callsign}/tlm`, and pick the field by name under **Value options → Fields**.
