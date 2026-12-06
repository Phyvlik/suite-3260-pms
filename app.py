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

from flask import Flask, abort, flash, redirect, render_template, request, url_for

import FileManager
import HotelFunctions

app = Flask(__name__)
# Flask needs a secret key to show one-time messages ("flash" messages)
app.secret_key = os.environ.get("SECRET_KEY", "cis3260-group12-dev-key")

# Build full paths to the data files so the site works from any folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOMS_FILE = os.path.join(BASE_DIR, "data", "rooms.txt")
BOOKINGS_FILE = os.path.join(BASE_DIR, "data", "bookings.txt")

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


@app.errorhandler(404)
def notFound(error):
    return render_template("notfound.html", active=""), 404


if __name__ == "__main__":
    app.run(debug=True)
