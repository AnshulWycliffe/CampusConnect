# CampusConnect — DynamoDB Single-Table Design

**Table Name:** `CampusConnect`  
**Billing Mode:** `PAY_PER_REQUEST` (On-Demand)  
**Primary Key:** `PK` (String, Partition Key), `SK` (String, Sort Key)

## Global Secondary Indexes

- **GSI1 (`GSI1PK`, `GSI1SK`):**
  - Published/Draft/Cancelled/Completed Events: `GSI1PK = EVENTS#<STATUS>`, `GSI1SK = <event_date>#<event_id>`
  - Student Registrations: `GSI1PK = USER#<user_id>`, `GSI1SK = REG#<registered_at>#<event_id>`
  - Users by Role: `GSI1PK = ROLE#<ROLE>`, `GSI1SK = <created_at>#<user_id>`
- **GSI2 (`GSI2PK`, `GSI2SK`):**
  - *Design Decision:* Added `GSI2` to support O(1) ticket lookup by `ticket_id` during QR scanning and O(1) organizer event listing regardless of event status, eliminating table scans.
  - Ticket Lookup: `GSI2PK = TICKET#<ticket_id>`, `GSI2SK = EVENT#<event_id>`
  - Organizer Events: `GSI2PK = ORG#<organizer_id>`, `GSI2SK = <event_date>#<event_id>`

## Entity Schemas

### 1. User Profile (`entity_type = USER`)
- `PK`: `USER#<user_id>`
- `SK`: `PROFILE`
- `GSI1PK`: `ROLE#<STUDENT|ORGANIZER|ADMIN>`
- `GSI1SK`: `<created_at>#<user_id>`

### 2. Event (`entity_type = EVENT`)
- `PK`: `EVENT#<event_id>`
- `SK`: `METADATA`
- `GSI1PK`: `EVENTS#<STATUS>`
- `GSI1SK`: `<event_date>#<event_id>`
- `GSI2PK`: `ORG#<organizer_id>`
- `GSI2SK`: `<event_date>#<event_id>`

### 3. Registration (`entity_type = REGISTRATION`)
- `PK`: `EVENT#<event_id>`
- `SK`: `REG#<user_id>`
- `GSI1PK`: `USER#<user_id>`
- `GSI1SK`: `REG#<registered_at>#<event_id>`
- `GSI2PK`: `TICKET#<ticket_id>`
- `GSI2SK`: `EVENT#<event_id>`

### 4. Registration ID Lookup (`entity_type = REG_LOOKUP`)
- `PK`: `REGID#<registration_id>`
- `SK`: `LOOKUP`
- Written atomically in the same `TransactWriteItems` as the registration record so `GET /registrations/{registration_id}/ticket` resolves in O(1) without extra GSIs.

## Access Patterns Summary
1. Get user profile -> `GetItem(PK=USER#<id>, SK=PROFILE)`
2. Get event metadata -> `GetItem(PK=EVENT#<id>, SK=METADATA)`
3. List published events -> `Query(GSI1, GSI1PK=EVENTS#PUBLISHED)`
4. List organizer events -> `Query(GSI2, GSI2PK=ORG#<organizer_id>)`
5. List registrations for an event -> `Query(PK=EVENT#<id>, SK begins_with REG#)`
6. List registrations for a student -> `Query(GSI1, GSI1PK=USER#<id>, GSI1SK begins_with REG#)`
7. Find registration by ticket ID -> `Query(GSI2, GSI2PK=TICKET#<ticket_id>)`
8. Get attendance & organizer analytics -> Derived from `Query(PK=EVENT#<id>, SK begins_with REG#)` and `Query(GSI2, GSI2PK=ORG#<organizer_id>)`.
