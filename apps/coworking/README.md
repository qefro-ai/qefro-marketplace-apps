# Coworking

Metadata-only coworking package. Qefro Runtime executes it. Pattern sources: Real Estate Pro availability flows and Restaurant Pro line totals.

## Operations the package implements

- Locations, buildings, floors, desks, cabins, and rooms
- Plans with hourly, daily, and monthly periods
- Members, companies, memberships, deposits, invoices, payments, and maintenance
- Exclusive reservations for one desk, cabin, or room
- Check-in and check-out status updates that send `version`
- Availability lookup, plan quotation, reservation, and membership enquiry flows
- WhatsApp reminders through `send_whatsapp` automation templates, with event flows that use only `tool`, `activity`, and `complete`

## Not supported by the contract

- Per-location timezone, a currency field type, and a tax-rate type. Timezone and currency are install settings. Amounts use `format: currency`. `invoice.tax` names stored fields. This platform parses that config and does not ship a rate table, so `tax_amount` is a stored number defaulting to 0.
- A different overlap window for hourly, daily, and monthly plans. `duration_minutes` is one workspace value (60). `period` and `ends_at` are stored. Insert conflict detection uses that one duration when `starts_at` is a UTC timestamp.
- `availability.capacity.mode: limited`. Room `seats` is informational. Exclusive capacity locks the room as one booking, not N seats.
- Occupancy as a percentage. The dashboard counts reservations and groups them by status.
- Named staff roles and field-level grants. The Roles page is the host screen. `date_tasks.team` is a label.
- An `agent:` tool list. These repository tests reject that block. The named flows are the operations: availability, quotation, reservation, and membership enquiry. Generic create/update/delete flows are not declared.
- A WhatsApp send step, and a Goal-owned multi-step cadence. Packages in this repo do not declare `goal` metadata.
- One resource field cannot lock a desk and a room on the same reservation, so each kind has its own reservation entity.
