# Gym

Metadata-only gym package. Qefro Runtime executes it. Trainer time uses exclusive availability. Class seats and invoice payments use `relation_caps`.

## Operations the package implements

- Branches, members, plans, subscriptions, trainers, attendance, and classes
- Class scheduling that calls `entity.class_session.availability` before create
- Seat reservations, with cancel writing `seats: 0`
- Freeze and renewal as versioned subscription updates
- Invoices, lines, payments, and payment status derived from outstanding amount
- Expiry reminder from `subscription.expiry_due`, plus a class-booked WhatsApp template
- Engagement stored as `member.attendance_count` and `class_session.reserved_seats`
- Private health and emergency notes on `member_private`, which customer flows do not read

## Not supported by the contract

- Field-level access. Sensitive notes are a separate entity so the host Roles page can grant that entity. `date_tasks.team` is a label. There are no receptionist, trainer, or billing roles in the package.
- `availability.capacity.mode: limited`. Class capacity is an integer. `relation_caps` says the sum of reservation seats must be less than or equal to that integer. This platform tree has no `relation_caps` symbol in Rust, so the validator accepts the key and this checkout cannot prove the cap runs. Exclusive mode locks the trainer, not the seats.
- One transaction for a freeze. The flow writes the freeze row, then updates the subscription with `version`. A freeze created from the entity page does not change the subscription. `end_on` is not moved. There is no proration and no automatic invoice.
- Renewal is a new `end_on` on an active subscription. It does not calculate unused days.
- Check-in does not read the subscription end date. Attendance is a row, and the member count is `relation_count`.
- A second reservation by the same member. Uniqueness is a single field, so member plus class is not a key.
- Trainer overlap outside the exclusive insert path. The lock runs when `starts_at` is a UTC timestamp. Duration and blocking statuses live in settings. This platform tree reads those values from the entity document on insert, and a missing UTC timestamp skips the check. Every class uses one `duration_minutes`.
- Currency, timezone, and tax field types. Timezone and currency are install settings. Amounts use `format: currency`. `invoice.tax` names stored fields and this platform does not ship a rate table.
- An engagement score, cohort, or ratio. The dashboard counts rows and groups subscriptions by status.
- An `agent:` tool list. These repository tests reject that block.
- A WhatsApp send step, and a Goal-owned reminder cadence.
