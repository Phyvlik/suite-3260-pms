# CIS 3260 Group 12
# Vivek Patel and Michelle Chavez
#
# app.py
# Extra skill: outside class - a Flask website for the front desk.
#
# The website does NOT have its own hotel logic. Every rule (pricing,
# double-booking checks, check-in, check-out, room status, reports) comes
# from HotelFunctions.py, and every file read/write comes from FileManager.py,
# the same files the terminal program (Main.py) uses.
#
# Each page loads the data from the text files, calls the functions,
# saves if something changed, and shows an HTML template.
#
# Run it from the project folder:  python app.py
# Then open http://127.0.0.1:5000 in a browser.

import os
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Flask, abort, flash, redirect, render_template, request, url_for

import FileManager
import HotelFunctions
import reset_data

# The CSS and JavaScript files live in public/static so Vercel can serve them
# directly. Locally, Flask serves the same folder at /static.
app = Flask(__name__, static_folder="public/static", static_url_path="/static")
# Flask needs a secret key to show one-time messages ("flash" messages)
app.secret_key = os.environ.get("SECRET_KEY", "cis3260-group12-dev-key")

# Build full paths to the data files so the site works from any folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Vercel sets the VERCEL environment variable. Its file system is read-only
# except for /tmp, so there the data files live in /tmp. Locally we use data/.
ON_VERCEL = os.environ.get("VERCEL") is not None
if ON_VERCEL:
    DATA_DIR = "/tmp"
else:
    DATA_DIR = os.path.join(BASE_DIR, "data")
ROOMS_FILE = os.path.join(DATA_DIR, "rooms.txt")
BOOKINGS_FILE = os.path.join(DATA_DIR, "bookings.txt")


def getEasternToday():
    # Today's date in the hotel's time zone (Atlanta, US Eastern).
    # Vercel's servers run on UTC, which would start tomorrow at 7 or 8 pm.
    return datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")


if ON_VERCEL:
    # Every page asks HotelFunctions.getToday() for the business date, so on
    # Vercel we point it at the Eastern date instead of the server's UTC date
    HotelFunctions.getToday = getEasternToday
    # A new server starts with an empty /tmp. Write fresh demo data counted
    # from today, so the live demo always has arrivals, departures, and the
    # busy weekend. The data stays until Vercel starts a new server.
    if not os.path.exists(ROOMS_FILE) or not os.path.exists(BOOKINGS_FILE):
        reset_data.writeDemoData(ROOMS_FILE, BOOKINGS_FILE, getEasternToday())

HOTEL_NAME = "Suite 3260"
PROPERTY_CODE = "S32"
USER_INITIALS = "VP"
CHART_DAYS = 30        # nights shown on the dashboard forecast charts
TAPE_CHART_DAYS = 14   # nights shown on the tape chart


# ---------------------------------------------------------------
# Loading and saving
# ---------------------------------------------------------------

def loadData():
    rooms = FileManager.loadRooms(ROOMS_FILE)
    bookings = FileManager.loadBookings(BOOKINGS_FILE)
    return rooms, bookings


def saveData(rooms, bookings):
    FileManager.saveRooms(ROOMS_FILE, rooms)
    FileManager.saveBookings(BOOKINGS_FILE, bookings)


def backTo(defaultPage):
    # Sends the user back to the page they came from (only pages on this site)
    nextPage = request.form.get("next", "")
    if nextPage.startswith("/") and not nextPage.startswith("//"):
        return redirect(nextPage)
    return redirect(url_for(defaultPage))


def getBookingOr404(bookings, index):
    # Stops with "page not found" if the booking number is not real
    if index < 0 or index >= len(bookings):
        abort(404)
    return bookings[index]


def buildRows(rooms, bookings, indexes):
    # Collects what a reservation table shows for each booking.
    # Each row is [index, booking, confirmation, nights, roomStatus, roomType, folioTotal]
    rows = []
    for i in indexes:
        booking = bookings[i]
        roomIndex = HotelFunctions.findRoom(rooms, booking[2])
        roomStatus = ""
        roomType = ""
        if roomIndex != -1:
            roomStatus = rooms[roomIndex][3]
            roomType = rooms[roomIndex][1]
        rows.append([
            i,
            booking,
            HotelFunctions.getConfirmationNumber(bookings, i),
            HotelFunctions.countNights(booking[3], booking[4]),
            roomStatus,
            roomType,
            HotelFunctions.getBookingBill(rooms, bookings, i)[7],
        ])
    return rows


# ---------------------------------------------------------------
# Display helpers for the templates (formatting only, no hotel rules)
# ---------------------------------------------------------------

@app.template_filter("money")
def moneyFilter(amount):
    return HotelFunctions.money(amount)


@app.template_filter("phone")
def phoneFilter(digits):
    # "4045551234" -> "(404) 555-1234"
    if len(digits) == 10:
        return "(" + digits[0:3] + ") " + digits[3:6] + "-" + digits[6:]
    return digits


@app.template_filter("shortdate")
def shortDateFilter(text):
    # "2026-12-05" -> "Sat, Dec 5"
    if not HotelFunctions.isValidDate(text):
        return text
    day = datetime.strptime(text, "%Y-%m-%d")
    return day.strftime("%a, %b ") + str(day.day)


@app.template_filter("mdy")
def mdyFilter(text):
    # "2026-12-05" -> "12/05/26", the compact date style PMS tables use
    return HotelFunctions.formatDate(text)


@app.template_filter("longdate")
def longDateFilter(text):
    # "2026-12-05" -> "Saturday, December 5, 2026"
    if not HotelFunctions.isValidDate(text):
        return text
    day = datetime.strptime(text, "%Y-%m-%d")
    return day.strftime("%A, %B ") + str(day.day) + day.strftime(", %Y")


@app.template_filter("daylabel")
def dayLabelFilter(text):
    # "2026-12-05" -> "Dec 5" (for chart labels)
    day = datetime.strptime(text, "%Y-%m-%d")
    return day.strftime("%b ") + str(day.day)


@app.template_filter("lastname")
def lastNameFilter(name):
    # "Maria Lopez" -> "Lopez"
    parts = name.split()
    if len(parts) == 0:
        return name
    return parts[-1]


@app.template_filter("stayStatus")
def stayStatusFilter(checkedIn):
    return HotelFunctions.describeStatus(checkedIn)


@app.template_filter("statusName")
def statusNameFilter(code):
    return HotelFunctions.describeRoomStatus(code)


def nightsOf(booking):
    # Number of nights in a booking, for the tape chart bars
    return HotelFunctions.countNights(booking[3], booking[4])


# Lets templates show a booking's confirmation number and length of stay
app.jinja_env.globals["confirmationNumber"] = HotelFunctions.getConfirmationNumber
app.jinja_env.globals["nightsOf"] = nightsOf


@app.context_processor
def addCommonValues():
    # These values are available in every template (top bar, nav, legend)
    rooms, bookings = loadData()
    today = HotelFunctions.getToday()
    statusLegend = []
    for i in range(len(HotelFunctions.STATUS_CODES)):
        statusLegend.append([HotelFunctions.STATUS_CODES[i], HotelFunctions.STATUS_NAMES[i]])
    return {
        "hotelName": HOTEL_NAME,
        "propertyCode": PROPERTY_CODE,
        "userInitials": USER_INITIALS,
        "today": today,
        "statusList": statusLegend,
        "taxPercent": int(HotelFunctions.TAX_RATE * 100),
        "surchargePercent": int(HotelFunctions.SURCHARGE * 100),
        "busyPercent": HotelFunctions.BUSY_OCCUPANCY,
        "navArrivals": len(HotelFunctions.getArrivals(bookings, today)),
        "navDepartures": len(HotelFunctions.getDepartures(bookings, today)),
        "navInHouse": len(HotelFunctions.getInHouse(bookings)),
        "navToClean": len(HotelFunctions.getRoomsToClean(rooms)),
        "demoMode": ON_VERCEL,
    }


# ---------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------

@app.route("/")
def dashboard():
    rooms, bookings = loadData()
    today = HotelFunctions.getToday()

    # Forecast charts start tomorrow. Tonight's numbers and the forecast
    # both come from calculateOccupancy and calculateRoomRevenue.
    tomorrow = HotelFunctions.addDays(today, 1)
    chartDays = HotelFunctions.getNextDays(tomorrow, CHART_DAYS)
    chartOccupancy = HotelFunctions.projectOccupancy(rooms, bookings, tomorrow, CHART_DAYS)
    chartRevenue = HotelFunctions.projectRevenue(rooms, bookings, tomorrow, CHART_DAYS)
    chartLabels = []
    chartFullLabels = []
    for day in chartDays:
        chartLabels.append(dayLabelFilter(day))
        chartFullLabels.append(shortDateFilter(day))

    return render_template(
        "dashboard.html",
        active="dashboard",
        occupancy=HotelFunctions.calculateOccupancy(rooms, bookings, HotelFunctions.getToday()),
        occupiedCount=len(HotelFunctions.getTonightStays(rooms, bookings, HotelFunctions.getToday())),
        sellableCount=HotelFunctions.countSellableRooms(rooms),
        roomRevenue=HotelFunctions.calculateRoomRevenue(rooms, bookings, today),
        adr=HotelFunctions.calculateADR(rooms, bookings, today),
        revpar=HotelFunctions.calculateRevPAR(rooms, bookings, today),
        readyCount=len(HotelFunctions.getReadyRooms(rooms)),
        statusCounts=HotelFunctions.countRoomsByStatus(rooms),
        arrivalRows=buildRows(rooms, bookings, HotelFunctions.getArrivals(bookings, today)),
        departureRows=buildRows(rooms, bookings, HotelFunctions.getDepartures(bookings, today)),
        inHouseCount=len(HotelFunctions.getInHouse(bookings)),
        chartLabels=chartLabels,
        chartFullLabels=chartFullLabels,
        chartOccupancy=chartOccupancy,
        chartRevenue=chartRevenue,
        chartRevenueTotal=round(sum(chartRevenue), 2),
        chartOccupancyAverage=round(sum(chartOccupancy) / CHART_DAYS, 1),
    )


# ---------------------------------------------------------------
# Reservation lists: Arrivals, In-House, Departures, All
# ---------------------------------------------------------------

def renderReservations(view, title, indexes, searchText=""):
    rooms, bookings = loadData()
    return render_template(
        "reservations.html",
        active=view,
        view=view,
        title=title,
        rows=buildRows(rooms, bookings, indexes),
        searchText=searchText,
    )


@app.route("/arrivals")
def arrivals():
    rooms, bookings = loadData()
    indexes = HotelFunctions.getArrivals(bookings, HotelFunctions.getToday())
    return renderReservations("arrivals", "Arrivals", indexes)


@app.route("/in-house")
def inHouse():
    rooms, bookings = loadData()
    indexes = sorted(HotelFunctions.getInHouse(bookings), key=lambda i: bookings[i][2])
    return renderReservations("inhouse", "In-House", indexes)


@app.route("/departures")
def departures():
    rooms, bookings = loadData()
    indexes = HotelFunctions.getDepartures(bookings, HotelFunctions.getToday())
    return renderReservations("departures", "Departures", indexes)


@app.route("/reservations")
def reservations():
    # Also used by the search box in the top bar (name, room, or confirmation number)
    rooms, bookings = loadData()
    searchText = request.args.get("q", "").strip()
    indexes = HotelFunctions.findBookings(bookings, searchText)
    # Newest arrivals first
    indexes = sorted(indexes, key=lambda i: bookings[i][3], reverse=True)
    return renderReservations("reservations", "Reservations", indexes, searchText)


@app.route("/reservations/<int:index>/checkin", methods=["POST"])
def checkInPage(index):
    rooms, bookings = loadData()
    booking = getBookingOr404(bookings, index)

    error = HotelFunctions.checkInGuest(rooms, bookings, index, HotelFunctions.getToday())
    if error != "":
        flash(error, "error")
    else:
        saveData(rooms, bookings)
        flash(booking[0] + " checked in to room " + booking[2] + " ("
              + HotelFunctions.getConfirmationNumber(bookings, index) + ").", "success")
    return backTo("arrivals")


@app.route("/reservations/<int:index>/checkout", methods=["GET", "POST"])
def checkOutPage(index):
    rooms, bookings = loadData()
    booking = getBookingOr404(bookings, index)

    if request.method == "GET":
        if booking[5] != "yes":
            flash(booking[0] + " is not checked in.", "error")
            return redirect(url_for("reservations"))
        # Show the folio so the desk can review it before checking out
        return renderFolio(rooms, bookings, index, "draft")

    # POST: work out the charges while the room still counts as occupied,
    # then check out, then draw the page (so the nav counts are up to date)
    folio = getFolioValues(rooms, bookings, index)
    error = HotelFunctions.checkOutGuest(rooms, bookings, index)
    if error != "":
        flash(error, "error")
        return redirect(url_for("reservations"))
    saveData(rooms, bookings)
    return render_template("folio.html", active="reservations", mode="settled", **folio)


@app.route("/reservations/<int:index>/folio")
def folioPage(index):
    # Reprint the folio for a stay that is already finished
    rooms, bookings = loadData()
    booking = getBookingOr404(bookings, index)
    if booking[5] != "out":
        flash(booking[0] + " hasn't checked out yet.", "error")
        return redirect(url_for("reservations"))
    return renderFolio(rooms, bookings, index, "copy")


def getFolioValues(rooms, bookings, index):
    # Everything the folio page shows for one booking
    booking = bookings[index]
    roomIndex = HotelFunctions.findRoom(rooms, booking[2])
    room = None
    if roomIndex != -1:
        room = list(rooms[roomIndex])
    charges = HotelFunctions.getBookingCharges(rooms, bookings, index)
    return {
        "booking": list(booking),
        "room": room,
        "index": index,
        "confirmation": HotelFunctions.getConfirmationNumber(bookings, index),
        "bill": HotelFunctions.getBookingBill(rooms, bookings, index),
        "charges": charges,
        "adjustments": HotelFunctions.summarizeCharges(charges),
    }


def renderFolio(rooms, bookings, index, mode):
    # mode is "draft" (before check-out) or "copy" (reprint after check-out).
    # Check-out starts from In-House; a reprint is looked up in Reservations.
    folio = getFolioValues(rooms, bookings, index)
    navItem = "reservations"
    if mode == "draft":
        navItem = "inhouse"
    return render_template("folio.html", active=navItem, mode=mode, **folio)


# ---------------------------------------------------------------
# Tape chart
# ---------------------------------------------------------------

@app.route("/tape-chart")
def tapeChart():
    rooms, bookings = loadData()
    today = HotelFunctions.getToday()

    # Page forward or back two weeks at a time (never before today)
    startDate = request.args.get("start", today)
    if not HotelFunctions.isValidDate(startDate) or startDate < today:
        startDate = today

    days = HotelFunctions.getNextDays(startDate, TAPE_CHART_DAYS)

    # One row per room: [room, bars] where bars come from getCalendarBars,
    # which uses the same datesOverlap check that blocks double bookings
    rows = []
    for room in rooms:
        rows.append([room, HotelFunctions.getCalendarBars(bookings, room[0], startDate, TAPE_CHART_DAYS)])

    weekendColumns = []
    for day in days:
        weekendColumns.append(HotelFunctions.isWeekendNight(day))

    previousStart = HotelFunctions.addDays(startDate, -TAPE_CHART_DAYS)
    if previousStart < today:
        previousStart = today

    return render_template(
        "tapechart.html",
        active="tapechart",
        bookings=bookings,
        rows=rows,
        days=days,
        weekendColumns=weekendColumns,
        startDate=startDate,
        endDate=days[-1],
        nextStart=HotelFunctions.addDays(startDate, TAPE_CHART_DAYS),
        previousStart=previousStart,
        chartDays=TAPE_CHART_DAYS,
    )


# ---------------------------------------------------------------
# Housekeeping (room rack)
# ---------------------------------------------------------------

@app.route("/housekeeping")
def housekeeping():
    rooms, bookings = loadData()
    statusFilter = request.args.get("status", "").upper()
    if statusFilter not in HotelFunctions.STATUS_CODES:
        statusFilter = ""

    # Group the rooms by floor (the first digit of the room number).
    # Each floor is [floorNumber, list of [room, guestBooking, guestIndex, allowedStatuses]]
    floors = []
    for room in rooms:
        if statusFilter != "" and room[3] != statusFilter:
            continue
        floorNumber = room[0][0]
        guestIndex = HotelFunctions.getGuestInRoom(bookings, room[0])
        guest = None
        if guestIndex != -1:
            guest = bookings[guestIndex]
        if len(floors) == 0 or floors[-1][0] != floorNumber:
            floors.append([floorNumber, []])
        floors[-1][1].append([room, guest, guestIndex, HotelFunctions.getAllowedStatuses(bookings, room[0])])

    return render_template(
        "housekeeping.html",
        active="housekeeping",
        floors=floors,
        bookings=bookings,
        statusFilter=statusFilter,
        statusCounts=HotelFunctions.countRoomsByStatus(rooms),
        occupancy=HotelFunctions.calculateOccupancy(rooms, bookings, HotelFunctions.getToday()),
        occupiedCount=len(HotelFunctions.getTonightStays(rooms, bookings, HotelFunctions.getToday())),
        sellableCount=HotelFunctions.countSellableRooms(rooms),
        totalRooms=len(rooms),
    )


@app.route("/housekeeping/<roomNum>/status", methods=["POST"])
def changeRoomStatus(roomNum):
    rooms, bookings = loadData()
    newStatus = request.form.get("status", "")

    # changeRoomStatus checks the code fits the room (guest in it or not)
    error = HotelFunctions.changeRoomStatus(rooms, bookings, roomNum, newStatus)
    if error != "":
        flash(error, "error")
    else:
        saveData(rooms, bookings)
        flash("Room " + roomNum + " set to " + newStatus.upper() + " ("
              + HotelFunctions.describeRoomStatus(newStatus.upper()) + ").", "success")
    return backTo("housekeeping")


# ---------------------------------------------------------------
# New reservation
# ---------------------------------------------------------------

@app.route("/book", methods=["GET", "POST"])
def book():
    rooms, bookings = loadData()
    today = HotelFunctions.getToday()

    # Default form values: tonight for one night, unless the link
    # (for example from the tape chart) asked for a room or dates
    form = {
        "name": "",
        "phone": "",
        "room": request.args.get("room", ""),
        "checkIn": today,
        "checkOut": HotelFunctions.addDays(today, 1),
    }
    askedCheckIn = request.args.get("checkIn", "")
    askedCheckOut = request.args.get("checkOut", "")
    if HotelFunctions.isValidDate(askedCheckIn) and askedCheckIn >= today:
        form["checkIn"] = askedCheckIn
        form["checkOut"] = HotelFunctions.addDays(askedCheckIn, 1)
        if HotelFunctions.isValidDate(askedCheckOut) and askedCheckOut > askedCheckIn:
            form["checkOut"] = askedCheckOut

    error = ""
    quote = None
    quoteRoom = None
    charges = []
    adjustments = None
    suggestions = None     # the list from findAlternatives, when the room is taken
    requestedRoom = None
    otherOpenRooms = []    # open rooms of other types, if no same-type room is free

    if request.method == "POST":
        for field in form:
            form[field] = request.form.get(field, "").strip()
        action = request.form.get("action", "quote")

        # Same checks as the terminal version, including double bookings
        error = HotelFunctions.validateBooking(rooms, bookings, form["name"], form["phone"],
                                               form["room"], form["checkIn"], form["checkOut"], today)

        if error == "" and action == "confirm":
            HotelFunctions.addBooking(bookings, form["name"], form["phone"], form["room"],
                                      form["checkIn"], form["checkOut"])
            saveData(rooms, bookings)
            confirmation = HotelFunctions.getConfirmationNumber(bookings, len(bookings) - 1)
            flash("Reservation " + confirmation + " booked: " + form["name"] + ", room " + form["room"]
                  + ", " + shortDateFilter(form["checkIn"]) + " to " + shortDateFilter(form["checkOut"]) + ".",
                  "success")
            return redirect(url_for("reservations", q=confirmation))

        if error == "":
            # Show the rate quote before booking
            quoteRoom = rooms[HotelFunctions.findRoom(rooms, form["room"])]
            quote = HotelFunctions.quoteStay(quoteRoom, rooms, bookings, form["checkIn"], form["checkOut"])
            charges = HotelFunctions.getNightlyCharges(quoteRoom, rooms, bookings, form["checkIn"], form["checkOut"])
            adjustments = HotelFunctions.summarizeCharges(charges)
        elif (HotelFunctions.isValidDate(form["checkIn"]) and HotelFunctions.isValidDate(form["checkOut"])
              and form["checkIn"] < form["checkOut"]
              and HotelFunctions.findRoom(rooms, form["room"]) != -1
              and not HotelFunctions.isAvailable(bookings, form["room"], form["checkIn"], form["checkOut"])):
            # The room is taken: suggest same-type rooms and the room's next open dates
            suggestions = HotelFunctions.findAlternatives(rooms, bookings, form["room"],
                                                          form["checkIn"], form["checkOut"])
            requestedRoom = rooms[HotelFunctions.findRoom(rooms, form["room"])]
            if len(suggestions[0]) == 0:
                otherOpenRooms = HotelFunctions.getAvailableRooms(rooms, bookings, form["checkIn"], form["checkOut"])

    return render_template(
        "book.html",
        active="book",
        rooms=rooms,
        form=form,
        error=error,
        quote=quote,
        quoteRoom=quoteRoom,
        charges=charges,
        adjustments=adjustments,
        suggestions=suggestions,
        requestedRoom=requestedRoom,
        otherOpenRooms=otherOpenRooms,
        occupancy=HotelFunctions.calculateOccupancy(rooms, bookings, HotelFunctions.getToday()),
    )


# ---------------------------------------------------------------
# Night audit
# ---------------------------------------------------------------

@app.route("/night-audit")
def nightAudit():
    rooms, bookings = loadData()
    today = HotelFunctions.getToday()
    return render_template(
        "nightaudit.html",
        active="nightaudit",
        occupancy=HotelFunctions.calculateOccupancy(rooms, bookings, HotelFunctions.getToday()),
        occupiedCount=len(HotelFunctions.getTonightStays(rooms, bookings, HotelFunctions.getToday())),
        sellableCount=HotelFunctions.countSellableRooms(rooms),
        roomRevenue=HotelFunctions.calculateRoomRevenue(rooms, bookings, today),
        adr=HotelFunctions.calculateADR(rooms, bookings, today),
        revpar=HotelFunctions.calculateRevPAR(rooms, bookings, today),
        stayRevenue=HotelFunctions.calculateRevenue(rooms, bookings),
        readyCount=len(HotelFunctions.getReadyRooms(rooms)),
        statusCounts=HotelFunctions.countRoomsByStatus(rooms),
        toClean=HotelFunctions.getRoomsToClean(rooms),
        arrivalRows=buildRows(rooms, bookings, HotelFunctions.getArrivals(bookings, today)),
        departureRows=buildRows(rooms, bookings, HotelFunctions.getDepartures(bookings, today)),
        inHouseRows=buildRows(rooms, bookings, HotelFunctions.getInHouse(bookings)),
    )


# Old addresses from earlier versions still work
@app.route("/calendar")
def oldCalendar():
    return redirect(url_for("tapeChart"))


@app.route("/rooms")
def oldRooms():
    return redirect(url_for("housekeeping"))


@app.route("/guests")
def oldGuests():
    return redirect(url_for("reservations", q=request.args.get("q", "")))


@app.route("/report")
def oldReport():
    return redirect(url_for("nightAudit"))


@app.errorhandler(404)
def notFound(error):
    return render_template("notfound.html", active=""), 404


if __name__ == "__main__":
    app.run(debug=True)
