# clinic-pro-runtime

This is a metadata-only Qefro Marketplace App executed by Qefro Runtime.

- **App id:** `clinic-pro-runtime`
- **Hosting:** `runtime`
- **Architecture:** Marketplace package → metadata → Qefro Runtime → EntityService / FlowRunner / RuntimeAdapter
- **Not included:** SDK backend, custom connector, custom REST API, provider-specific Runtime branches

## What it does

Complete clinic management: patients, practitioners, departments, schedules,
slots, appointments, consultation visits, treatments, prescriptions, invoices,
payments, and follow-ups — all as declarative entities interpreted by the
generic Runtime.

## Entities

| Entity | Role |
| --- | --- |
| `patient` | Clinical record (DOB, blood group, emergency contact) bound to Customer Hub `person_id`. Contact identity is Hub Person. |
| `practitioner` | Clinician roster |
| `appointment_slot` | Bookable time windows |
| `appointment` | Scheduled appointments with status transitions |
| `visit` | In-clinic encounters |
| `treatment` | Treatments within a visit |
| `prescription` | Medication orders |
| `invoice` | Patient billing |
| `payment` | Payments against invoices. `relation_caps` keeps allocations within the invoice amount. |
| `department` | Department roster |
| `schedule` | Weekly practitioner hours. Not the booking grid. |
| `follow_up` | Planned follow-up with a due-date watch |

Sensitive clinical fields (`blood_group`, `diagnosis`) exist for staff EntityService
use. Customer conversation workflows do not ask for or surface them.

## Tools (Runtime EntityService)

Staff operations use generic `entity.<name>.{create,list,get,update}` capabilities.
There is no HTTP `tools/` folder — this is not an external-system integration.

| Capability surface | Examples |
| --- | --- |
| Staff (portal UI + EntityService) | create/list/get/update patient, practitioner, slot, appointment, visit, treatment, prescription, invoice, payment |
| Customer (conversation flows) | book / list-my / cancel / reschedule appointment; list-my prescriptions; lookup-my invoice |

Customer identity comes from Customer Hub (`person_id` injected by Runtime on create).
Never trust `person_id`, `patient_id`, `email`, or `phone` supplied by the LLM/client.

## Workflows

- `book-appointment`, `reschedule-appointment`, `cancel-appointment`, `lookup-appointment`
- `create-patient`, `create-visit`, `create-prescription`
- `create-invoice`, `record-payment`

Cancel uses status update + flow `constants` (audit-preserving), not delete.

## Business Events

Declared on the manifest and via entity `status_events`:

- `patient.created` / `patient.updated`
- `appointment.created` / `.updated` / `.cancelled` / `.completed`
- `visit.created` / `.updated`
- `treatment.created` / `.completed`
- `prescription.created`
- `invoice.created` / `.paid`
- `payment.created`

## Automation examples (generic Automation host)

Configure on the Automations host page — do not embed an automation engine in the package:

| Event | Suggested actions |
| --- | --- |
| `appointment.created` | CRM activity + confirmation |
| `appointment.cancelled` | CRM activity + follow-up task |
| `visit.created` | CRM activity |
| `invoice.paid` | CRM activity + payment confirmation |

## Customer vs staff surfaces

- **Staff:** portal navigation (Patients, Appointments, Practitioners, Visits, Treatments, Prescriptions, Billing, Automations)
- **Customer:** channel conversation triggers only for own appointments / prescriptions / invoices via Hub Person identity

## Architecture

```text
clinic-pro-runtime (YAML metadata)
        ↓
Qefro Marketplace Runtime
        ↓
EntityService / FlowRunner / RuntimeAdapter
        ↓
managed storage · events · Automations host · UI host
```

## What this package does not claim

The metadata contract cannot express these requested behaviors, so they are not declared:

- Named staff roles (receptionist, doctor, billing, manager) and per-field grants. `agent.roles` only documents `customer` and `business`, and this repository rejects an `agent:` block. The host Roles page is where a workspace assigns `entity.<name>.<action>`. `date_tasks.team: receptionist` is a task label, not access control.
- A WhatsApp send step. `remind-appointment` uses `activity` and `complete`. Delivery is the `appointment_reminder` and `follow_up_reminder` automation templates.
- Per-practitioner booking hours. `schedule` stores weekday rows. Slot generation uses the workspace settings (`timezone`, `duration_minutes`, `start_time`, `end_time`, `closed_days`, `date_window_days`, `blocking_statuses`).
- Overlap across two resources. `availability.capacity.mode: exclusive` on `practitioner_id` is the one resource the contract can lock. A patient can still hold two appointments with two practitioners at the same time. Insert and update route to conflict detection only when `scheduled_at` is a UTC timestamp; the conflict window uses entity `duration_minutes` or 60 minutes when that value is absent. This package keeps duration in settings, matching the structural/operating split.
- Autonomous diagnosis or treatment. `visit.diagnosis` and `visit.notes` are staff text. No flow asks a model to diagnose or prescribe.
- Audit configuration. The runtime appends `entity_mutation_audit` on mutation. `concurrency: optimistic` on appointment, visit, treatment, invoice, and payment requires `version` on update. Cancel, reschedule, and check-in send it.
