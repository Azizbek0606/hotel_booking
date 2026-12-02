# Context Map Diagram - Manual Step

## Instructions

The P05 context map should be created in `diagrams.drawio` using draw.io (app.diagrams.net or desktop app).

### Diagram Structure

Create a new page called **"Context map"** with:

#### Four boxes (contexts):

1. **Rooms (Inventory)** - top left
   - Room: number, type, nightly price
   - In service or out of service
   - Owns which rooms the hotel sells

2. **Reservations** - bottom left, **GREEN** (owns the booking rule)
   - Guest, stay dates, reservation R101
   - Status: Confirmed or Cancelled
   - Owns the booking rule

3. **Payments** - top right
   - Deposit: amount, Paid or Declined
   - Owns money only
   - Never decides if a room is free

4. **Notifications** - bottom right
   - Message, sent by email or SMS
   - Status: Sent or Failed
   - Owns delivery of messages

#### Three arrows (all starting from Reservations):

1. **Reservations → Rooms** (solid arrow)
   - Label: "Asks: which rooms exist?"

2. **Reservations → Payments** (solid arrow)
   - Label: "Asks: take a deposit (P17)"

3. **Reservations → Notifications** (green dotted arrow)
   - Label: "Announces: ReservationConfirmed"

### Key Points

- Reservations box is **green** because it owns the core booking rule
- Solid arrows = questions (synchronous, waits for answer)
- Green dotted arrow = event (asynchronous, doesn't wait)
- All arrows start at Reservations (it needs/tells the others)

### How to create in draw.io:

1. Open `docs/diagrams.drawio` in app.diagrams.net or desktop app
2. Click `+` at bottom to add new page
3. Rename tab to "Context map"
4. Drag rectangles for the four boxes
5. Hover over a box until blue arrows appear, drag to another box to create arrow
6. Double-click boxes/arrows to add text labels
7. Use Format panel: set Reservations fill to green, set one arrow to dotted/green
8. Save (Ctrl+S or Cmd+S)

---

**Note:** Since this is a manual step requiring draw.io application, the actual diagram file is not modified automatically. Please create it following the instructions above.
