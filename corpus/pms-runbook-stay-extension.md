---
title: PMS Runbook - Extend a Stay (synthetic training copy)
doc_type: runbook
brand: ALL
region: GLOBAL
owner: pms-platform
effective_from: 2026-01-10
---
# PMS Runbook - Extend a Stay

## 1 Procedure

### 1.1 Check the rate plan
Open the reservation in the PMS and check the rate plan. If the rate plan is prepaid (PREPAY or ADV14), stop and create a new reservation for the extra nights.

### 1.2 Quote the extension
Call quote_rate_change with the reservation id and the new departure date. The quote returns the best available rate for the added nights and a quote id valid for 15 minutes.

### 1.3 Apply the change
Call modify_booking with the quote id and an idempotency key. Repeating the call with the same key returns the same booking and never creates a second one.

### 1.4 Confirm benefits
Confirm the member's welcome gift and any confirmed upgrade still show on the extended nights. If not, escalate to the front office manager.
