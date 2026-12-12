# FlatProof — Spec

## Problem
Deposit deductions at move-out are a widely reported problem for flat tenants in Indian cities.
The core issue: no agreed record of the flat's condition at move-in, so deductions can't be checked.

## Users
- Tenant: records the flat room by room at move-in, compares at move-out.
- Landlord: reviews and co-signs the move-in report; lists deductions at move-out, each linked to evidence.

## MVP
1. Tenant creates a property and a move-in report (rooms, photos, notes).
2. Landlord opens a share link and signs. The report is locked (photo hashes stored).
3. Move-out report with the same rooms, shown side by side with move-in.
4. Landlord adds itemised deductions; each must point to a room or photo.
5. PDF export of the signed report.

## Not in scope (for now)
Payments, legal advice, chat, mobile app.