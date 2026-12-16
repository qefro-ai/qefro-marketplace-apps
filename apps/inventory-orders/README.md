# Inventory and orders

Metadata-only inventory package. Qefro Runtime executes it. On-hand is the difference of two movement sums. Reservations use `relation_caps`.

## Operations the package implements

- Categories, units, products, SKUs, variants, warehouses, and suppliers
- Purchase orders with a draft, an approval step, and a received status
- Goods receipts plus inbound movements
- Sales orders, lines, reservations, fulfillment, and returns
- Outbound movements for sales and approved adjustments
- Product search, stock lookup, order create, supplier enquiry, and purchase-order draft flows
- WhatsApp templates for `sales_order.created` and `stock_balance.reorder`, with event flows that use only `tool`, `activity`, and `complete`

## Not supported by the contract

- One movement entity with a signed quantity. `relation_sum` cannot filter by kind and `input_map` cannot negate a number, so inbound and outbound rows are separate entities. Both are the ledger. The goods receipt and the customer return are documents; only the movement rows change on-hand.
- A single transaction around a hold, an order, and a movement. Each step is its own write. A rejected hold can leave a reservation with no order. Fulfillment posts the issue, then releases the hold, then updates the order.
- Oversell prevention beyond `relation_caps`. The cap says the sum of reservation quantities for one balance must be less than or equal to `quantity_on_hand`. This platform tree has no `relation_caps` symbol in Rust, so the validator accepts the key and this checkout cannot prove the cap runs. Direct movement writes are not capped. A sale issue can still drive on-hand below zero. Releasing a hold sets `quantity` to 0 because the cap does not ignore status.
- Voiding a movement by status. `relation_sum` includes every row. A void is quantity 0.
- Comparing `reorder_level` to on-hand. `status_from_number` only distinguishes zero and positive. `stock_balance.reorder` means on-hand computed to zero after the receipt sum was positive. An empty balance stays `in_stock`. There is no threshold alert and no field-to-field comparison.
- Variant-level stock. A flow cannot continue when a choice list is empty, so balances are product plus warehouse. Variant SKUs are stored on the variant record.
- A payment ledger, tax rate, or currency field type. `payment_status` is an enum. Currency is an install setting and a string. Amounts use `format: currency`.
- Named approval roles. The approval step `approver` is a label. The state machine is declared for hosts that enforce it. This flow pauses on the approval step before it writes `approved` or an adjustment movement. A status edit outside the flow is a normal update if the runtime does not enforce the machine.
- Generic create, update, and delete flows. Master data is edited on the entity pages. The named flows are the operations above.
- An `agent:` tool list. These repository tests reject that block.
- A WhatsApp send step.
