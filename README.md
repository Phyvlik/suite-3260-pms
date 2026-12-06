# Suite 3260: Hotel Front Desk System

**Live demo:** https://suite-3260-pms.vercel.app/ (sample data, resets periodically)

![Tape chart: 14 nights of reservations by room, with room status codes and the busy weekend](screenshots/2-tape-chart.jpg)

A small hotel property management system (PMS) for a made-up 12-room boutique hotel, *Suite 3260*. The front desk can take reservations, block double bookings, check guests in and out with a printed folio, search by guest, room, or confirmation number, track housekeeping with standard room status codes, and run a night audit.

The project has three parts that share the same code:

1. **Terminal program (Phase 1).** A menu-driven Python program built only with concepts from class: functions, lists and 2D lists, loops, if/elif/else, strings, `split()`, file reading and writing, and imports between files. It has no classes and no dictionaries.
2. **Website (Phase 2).** A Flask website that reuses `FileManager.py` and `HotelFunctions.py` without copying any of their logic.
3. **Advanced features (Phase 2B).** A tape chart, smart booking suggestions, forecast charts, and printable folios. All of their logic is new functions in `HotelFunctions.py`, written with the same beginner-level tools.

## Features

- **Reservations** with a rate quote shown before the booking is confirmed. Each reservation gets a confirmation number like `S32-10482`.
- **Double-booking protection.** `datesOverlap()` checks every reservation for the room. A guest checking out on the 5th does not block a new guest checking in on the 5th. Out-of-order rooms can't be booked.
- **Smart pricing**
  - Friday and Saturday nights cost 15% more
  - High demand: a night that is over 80% booked costs 15% more, and so does every night while the hotel is over 80% occupied tonight (the 15% is only added once, so a busy Friday is still +15%)
  - 8% tax on every folio
- **Check-in rules.** Guests can't check in before their arrival date, and the room must be VC (vacant clean) or INS (inspected).
- **Check-out with a folio** showing each night's room charge, weekend and high-demand adjustments, tax, payment, and balance due. The room then becomes VD (vacant dirty) for housekeeping.
- **Search** by guest name (part of a name works), room number, or confirmation number (`S32-10483` or just `10483`)
- **Room status codes** (see below), with rules: an occupied room can only be OC or OD, and an empty room can't be set to OC or OD
- **Night audit** with occupancy, room revenue, ADR, RevPAR, rooms ready, arrivals and departures still open, in-house guests, and rooms to clean
- **Input checks** for dates, phone numbers, names, room numbers, and status codes, with clear error messages

### Room status codes

| Code | Meaning | Notes |
|---|---|---|
| `VC` | Vacant clean | Ready to sell |
| `VD` | Vacant dirty | Set automatically at check-out |
| `OC` | Occupied clean | Set automatically at check-in |
| `OD` | Occupied dirty | Guest is staying; room needs service |
| `INS` | Inspected | Clean and checked by a supervisor; ready to sell |
| `OOO` | Out of order | Can't be booked and doesn't count as a sellable room |

### Hotel numbers

All pages use the same functions, so the dashboard, Housekeeping, the Night Audit, and the terminal always show the same numbers. They all count **tonight's stays** (`getTonightStays()`): bookings where check-in <= business date < check-out. A guest arriving today counts. A guest departing today doesn't, because they won't sleep here tonight. Finished stays and out-of-order rooms are left out. Checking a guest in or out doesn't change tonight's numbers.

- **Occupancy** = tonight's stays / sellable rooms (every room except OOO), from `calculateOccupancy()`
- **Room revenue** = tonight's rate (from `getNightRate()`, the same rate the folio charges) for every stay tonight, before tax
- **ADR** (average daily rate) = room revenue / rooms sold tonight
- **RevPAR** (revenue per available room) = room revenue / sellable rooms, which is also ADR x occupancy

### Advanced features (Phase 2B)

- **Tape chart.** Rooms are rows and the next 14 nights are columns. Each reservation is a bar with the guest's last name and number of nights. Today's column is highlighted and Friday/Saturday nights are shaded. The bars come from `getCalendarBars()`, which uses the same `datesOverlap()` check that blocks double bookings. Select an open night to start a reservation for it.
- **Smart suggestions.** If the requested room is taken, the page shows "Room 404: not found" and then `findAlternatives()` suggests other rooms of the same type for those dates, plus the next dates the requested room is free for the same number of nights. The terminal booking prints the same suggestions.
- **Forecast charts** (Chart.js). Booked occupancy and room revenue for the next 30 nights, starting tomorrow, from `projectOccupancy()` and `projectRevenue()`. Like the occupancy KPI, it leaves out-of-order rooms out of the total. The occupancy chart marks the 80% high-demand line; nights above it are charged the high-demand rate. Each chart also has a "Table" view.
- **Printable folio** at check-out, laid out like a hotel receipt: confirmation number, guest, room, one line per night, adjustments, tax, payment, and balance due. Print styles hide the menus. Finished stays can be reprinted.

### Keyboard shortcuts (website)

| Key | Action |
|---|---|
| `B` | New reservation |
| `/` | Focus the search box |
| `D` | Dashboard |
| `T` | Tape chart |
| `?` | Show the shortcut list |
| `Esc` | Close the list, or leave the search box |

Shortcuts are ignored while typing in a box.

## Project structure

```
Main.py               Terminal menu: displayMenu(), main()
FileManager.py        loadRooms, loadBookings, saveRooms, saveBookings
HotelFunctions.py     All hotel rules (pricing, availability, check-in/out, status codes, reports)
app.py                Flask website (extra skill), reuses the two files above
reset_data.py         Puts the demo data back to its starting state
data/rooms.txt        number,type,rate,status
data/bookings.txt     name,phone,room,checkIn,checkOut,checkedIn
templates/            Hand-written HTML pages (_ui.html holds shared pieces)
public/static/        style.css (hand-written, no Bootstrap or Tailwind),
                      charts.js (Chart.js forecasts), shortcuts.js (keyboard shortcuts)
vercel.json           Vercel deployment settings
screenshots/          Screenshots used in this README
```

### Data files

`rooms.txt` has one room per line. Status is one of the codes above. (Older files that say `clean`, `dirty`, or `occupied` are read as `VC`, `VD`, and `OC`.)

```
101,Single,109.00,VC
```

`bookings.txt` has one booking per line. Dates are `YYYY-MM-DD`. The `checkedIn` field is `no` (reserved), `yes` (in-house), or `out` (stay finished). Finished stays are kept so revenue totals stay accurate. The confirmation number comes from the booking's line: the first line is `S32-10481`, the second `S32-10482`, and so on, so it never has to be stored.

```
Maria Lopez,4045550101,102,2026-12-03,2026-12-09,yes
```

### Demo data

All guests are made up and every phone number is a fake 555 number. The sample data looks like a normal busy week:

- 20 reservations over the next 3 weeks
- one guest arriving today, two guests departing today, and four guests in house (one is staying 6 nights)
- a busy weekend (the first Friday at least 6 days away) that is 81.8% booked Friday, Saturday, and Sunday, so quotes and folios for those nights show the high-demand rate. Room 204 and room 302 are still open that weekend for a live booking during the demo.
- two weekend stays the week after
- room 303 out of order

Every date in the sample data is counted from today, so the demo tells the same story whatever day it is. Locally, running the reset script brings `data/` up to today's date, and it also starts over after practicing the demo:

```
python reset_data.py
```

This rewrites `data/rooms.txt` and `data/bookings.txt`, so any bookings made while practicing are removed.

### How the code is shared

Each task in `HotelFunctions.py` has a **helper** that takes parameters and returns a result without using `input()` or `print()`. For example, `validateBooking`, `addBooking`, `checkInGuest`, `checkOutGuest`, `findBookings`, and `changeRoomStatus`. The terminal versions (`bookRoom`, `checkIn`, `checkOut`, `searchGuest`, `updateStatus`, `dailyReport`) ask for input, call the helper, and print the result. The website calls the same helpers.

Helpers that change data return an error message string. An empty string `""` means it worked.

### Skills from outside class

These are marked in the code with `# Extra skill: outside class`:

- The `datetime` module (today's date, counting nights, finding weekend nights)
- `try`/`except` for input and file validation
- Flask, HTML templates, and CSS for the website
- JavaScript and Chart.js (loaded from a CDN) for the charts and keyboard shortcuts

## Function list

### Main.py

| Function | What it does |
|---|---|
| `displayMenu()` | Prints the menu |
| `main()` | Loads the data, runs the menu loop, saves on quit |

### FileManager.py

| Function | What it does |
|---|---|
| `loadRooms(filename)` | Reads `rooms.txt` into a 2D list |
| `loadBookings(filename)` | Reads `bookings.txt` into a 2D list |
| `saveRooms(filename, rooms)` | Writes the rooms back to the file |
| `saveBookings(filename, bookings)` | Writes the bookings back to the file |

### HotelFunctions.py

**Required functions**

| Function | What it does |
|---|---|
| `datesOverlap(in1, out1, in2, out2)` | True if two stays share at least one night |
| `isAvailable(bookings, roomNum, checkIn, checkOut)` | True if no other booking has the room for those nights |
| `bookRoom(rooms, bookings)` | Terminal: asks for details, shows the rate quote, books the room, prints the confirmation number |
| `getRate(room, rooms, bookings, isWeekend)` | Nightly rate with the 15% adjustment for a weekend night or when the hotel is over 80% occupied tonight |
| `calculateOccupancy(rooms, bookings, businessDate)` | Percent of sellable rooms booked for that night (tonight's stays; OOO rooms not counted) |
| `countNights(checkIn, checkOut)` | Number of nights between two dates |
| `calculateBill(nights, rate)` | `[subtotal, tax, total]` for a number of nights at one rate |
| `checkIn(rooms, bookings)` | Terminal: finds a reservation and checks the guest in |
| `checkOut(rooms, bookings)` | Terminal: checks a guest out and prints the folio |
| `searchGuest(bookings)` | Terminal: search by name, room, or confirmation number |
| `updateStatus(rooms)` | Terminal: shows the code legend and sets a room to VC, VD, OC, OD, INS, or OOO |
| `dailyReport(rooms, bookings)` | Terminal: prints the night audit |

**Room status and hotel numbers** (added in the redesign)

| Function | What it does |
|---|---|
| `describeRoomStatus(code)` | `"VD"` becomes `"Vacant dirty"` |
| `isOccupiedStatus(status)`, `isReadyStatus(status)` | True for OC/OD, and for VC/INS |
| `getRoomsToClean(rooms)`, `getReadyRooms(rooms)` | Rooms that need cleaning (VD or OD), and rooms ready to sell |
| `getTonightStays(rooms, bookings, businessDate)` | Bookings staying that night: check-in <= date < check-out, not checked out, not in an OOO room |
| `countSellableRooms(rooms)` | Every room except OOO, the bottom of the occupancy percent |
| `countRoomsByStatus(rooms)` | How many rooms have each status code |
| `getAllowedStatuses(bookings, roomNum)` | OC/OD if a guest is in the room, otherwise VC, VD, INS, OOO |
| `changeRoomStatus(rooms, bookings, roomNum, newStatus)` | Checks the allowed list, then calls `setRoomStatus` |
| `calculateRoomRevenue(rooms, bookings, businessDate)` | Tonight's rate for every occupied room, before tax |
| `calculateADR(rooms, bookings, businessDate)` | Average daily rate: room revenue / rooms sold that night |
| `calculateRevPAR(rooms, bookings, businessDate)` | Revenue per available room: room revenue / sellable rooms |
| `isBusyNight(rooms, bookings, roomNum, night)` | True if the night is over 80% booked (counting the room being priced) or the hotel is over 80% occupied tonight |
| `getNightRate(room, rooms, bookings, night)` | One night's rate: `getRate`, plus the high-demand 15% on a busy night (still only added once) |

**Phase 2B functions**

| Function | What it does |
|---|---|
| `findAlternatives(rooms, bookings, roomNum, checkIn, checkOut)` | `[sameTypeRooms, nextCheckIn, nextCheckOut]`: same-type rooms free for those dates, and the requested room's next open dates |
| `printAlternatives(rooms, bookings, roomNum, checkIn, checkOut)` | Terminal: prints the suggestions from `findAlternatives` |
| `getCalendarBars(bookings, roomNum, startDate, days)` | The reservation bars for one room on the tape chart, using `datesOverlap` |
| `getConfirmationNumber(bookings, index)` | Confirmation number like `S32-10482` |
| `getNightlyCharges(room, rooms, bookings, checkIn, checkOut)` | One folio line per night: `[night, baseRate, reason, rateCharged]` |
| `summarizeCharges(charges)` | `[baseTotal, weekendExtra, demandExtra]` for the folio |
| `getBookingCharges(rooms, bookings, index)` | Nightly charges for an existing booking |
| `printCharges(charges)` | Terminal: prints the nightly folio lines |
| `projectOccupancy(rooms, bookings, startDate, days)` | `calculateOccupancy` for each upcoming night |
| `projectRevenue(rooms, bookings, startDate, days)` | `calculateRoomRevenue` for each upcoming night |
| `addDays(dateText, days)` | A date a number of days later (or earlier) |
| `isWeekendNight(dateText)` | True for Friday and Saturday nights |
| `getNextDays(startDate, days)` | A list of upcoming dates |

**Helper functions** (no `input()` or `print()`, shared by the terminal and the website)

| Function | What it does |
|---|---|
| `getToday()`, `isValidDate(text)`, `toDate(text)` | Today's date and date checks |
| `formatDate(text)` | `"2026-12-05"` becomes `"12/05/26"`, the date style used in messages and tables |
| `money(amount)`, `cleanPhone(phone)` | Formatting for money and phone numbers |
| `findRoom(rooms, roomNum)` | Position of a room in the list, or -1 |
| `getAvailableRooms(rooms, bookings, checkIn, checkOut)` | Every room free for those dates (not OOO) |
| `countWeekendNights(checkIn, checkOut)` | Friday and Saturday nights in a stay |
| `quoteStay(room, rooms, bookings, checkIn, checkOut)` | Full price of a stay, split into nights at the regular rate and nights at +15% |
| `getBookingBill(rooms, bookings, index)` | `quoteStay` for an existing booking |
| `validateBooking(...)`, `addBooking(...)` | Checks a new booking, then saves it to the list |
| `findBookings(bookings, searchText)` | Bookings matching a name, room number, or confirmation number |
| `checkInGuest(...)`, `checkOutGuest(...)` | Check in and check out, returning an error message or `""` |
| `setRoomStatus(rooms, roomNum, newStatus)` | Changes a room's status code |
| `getGuestInRoom(bookings, roomNum)` | The guest staying in a room now, or -1 |
| `getArrivals`, `getDepartures`, `getInHouse`, `getRoomsByStatus` | Lists for the night audit |
| `calculateRevenue(rooms, bookings)` | Revenue from in-house and finished stays |
| `describeStatus`, `printBookings`, `chooseBooking`, `showRooms`, `showOccupancy`, `printQuote` | Small display helpers for the terminal |

## Screenshots

### Terminal menu (Main.py)

The Phase 1 terminal program: a numbered menu built only with concepts from class.

![Terminal menu (Main.py)](screenshots/10-terminal-menu.png)

### Dashboard

Tonight's occupancy, ADR, and RevPAR, today's arrivals and departures with Check in and Check out buttons, room status counts, and the 30-night forecast charts.

![Dashboard](screenshots/1-dashboard.jpg)

### Reservations

Every booking with its S32 confirmation number, status, folio total, and the next action.

![Reservations](screenshots/3-reservations.jpg)

### Rate quote on the busy weekend

Fri/Sat nights when the hotel is over 80% booked: the 15% adjustment is applied once per night, then 8% tax.

![Rate quote on the busy weekend](screenshots/7-rate-quote-weekend-high-demand.jpg)

### Double booking blocked

Room 102 is taken, so the booking is refused with "Room 404: not found" and smart suggestions: other Single rooms for the same dates and the room's next open dates.

![Double booking blocked](screenshots/8-room-404-double-booking-blocked.jpg)

### Guest folio

A settled folio with nightly charges, tax, payment, and a zero balance, ready to print.

![Guest folio](screenshots/9-folio.jpg)

### Housekeeping

Every room by floor with its status code, filterable by status.

![Housekeeping](screenshots/5-housekeeping.jpg)

### Night Audit

End-of-day numbers, room status totals, rooms to clean, and guests still to check in or out.

![Night Audit](screenshots/6-night-audit.jpg)

### In-House

Guests checked in right now, with a Check out button on each row.

![In-House](screenshots/4-in-house.jpg)

## Deployment

The live demo runs on Vercel at https://suite-3260-pms.vercel.app/. The website can run on [Vercel](https://vercel.com) for free. Vercel finds the Flask app in `app.py` on its own and installs Flask from `requirements.txt`.

1. Push the project to GitHub.
2. Sign in to Vercel, click **Add New > Project**, and import the GitHub repository.
3. Leave the build settings as they are. Under **Environment Variables**, add `SECRET_KEY` with any long random value.
4. Click **Deploy**. Every push to `main` deploys again on its own.

Or deploy from a terminal with the Vercel CLI:

```
npm install -g vercel
vercel          # preview deploy
vercel --prod   # production deploy
```

How the deployed site differs from running it locally:

- **Data lives in `/tmp`.** Vercel's file system is read-only except for `/tmp`. When the site starts on Vercel (the `VERCEL` environment variable is set) and `/tmp` has no data yet, `app.py` writes fresh demo data there with `reset_data.writeDemoData()`, counted from today, and then reads and writes those files. Locally the site keeps using `data/`.
- **Data resets.** `/tmp` is cleared whenever Vercel starts a fresh server, so bookings made on the live site go back to fresh demo data after a while. Two visitors can also land on different servers with different copies. The footer shows "Demo mode: data resets periodically." on Vercel only.
- **Static files.** The CSS and JavaScript are in `public/static/`, which Vercel serves straight from its CDN. Locally, Flask serves the same folder at `/static`.
- **Time zone.** Vercel's servers run on UTC. On Vercel the business date comes from US Eastern time (`America/New_York`) instead, so the date changes at midnight in Atlanta. The `tzdata` package in `requirements.txt` provides the time zone data.

## How to run

You need Python 3.9 or newer. Open a terminal **in the project folder** first.

### Terminal version

```
python Main.py
```

Pick options 1 to 8 from the menu. Changes are saved to the `data/` files when you choose **8. Save and quit**. Run `python reset_data.py` to put the demo data back.

### Website

Install Flask once (the charts also need an internet connection to load Chart.js):

```
pip install -r requirements.txt
```

Start the site:

```
python app.py
```

Then open http://127.0.0.1:5000 in a browser. Press `Ctrl+C` in the terminal to stop it. The website saves every change to the `data/` files right away, so the terminal program and the website always see the same data.

Website pages:

- **Dashboard** (`/`): KPI strip (Occupancy, ADR, RevPAR, Arrivals, Departures, In-House), today's arrivals and departures with Check in / Check out buttons, room status counts, and the two forecast charts
- **Arrivals, In-House, Departures** (`/arrivals`, `/in-house`, `/departures`): today's lists with an action on every row
- **Reservations** (`/reservations`): every reservation, searchable by guest, room, or confirmation number
- **Tape Chart** (`/tape-chart`): 14 nights of reservations per room. Select an open night to book it.
- **Housekeeping** (`/housekeeping`): every room by floor with its status code. Filter by code, or select a room to change its status.
- **New Reservation** (`/book`): dates, room, and guest, then a nightly rate quote, then confirm. Double bookings are blocked, with suggestions.
- **Folio** (`/reservations/<n>/checkout`): review the folio, check out and settle, then print
- **Night Audit** (`/night-audit`): the end-of-day summary, ready to print

Old links (`/calendar`, `/rooms`, `/guests`, `/report`) redirect to the new pages.

---

Built for CIS 3260 at Georgia State University by Vivek Patel and Michelle Chavez.
