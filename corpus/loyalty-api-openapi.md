---
title: Loyalty API - Operations Reference (synthetic training copy)
doc_type: openapi
brand: ALL
region: GLOBAL
owner: loyalty-api-team
effective_from: 2026-01-05
---
# Loyalty API - Operations Reference

## 1 GET /members/{member_id}
Returns the member profile: masked member id, tier (Member, Silver, Gold, Platinum, Titanium, Ambassador), nights this year and the selected welcome gift. Requires scope loyalty.read. Responds 404 when the member does not exist.

## 2 GET /members/{member_id}/benefits
Returns the list of elite benefits that apply to a given reservation id: late checkout time, welcome gift, upgrade status. Requires scope loyalty.read.

## 3 POST /members/{member_id}/tier-review
Starts a manual tier review. Body: reason and approval_ticket. Requires scope loyalty.write and returns 202 with a review id.
