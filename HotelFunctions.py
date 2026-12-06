# CIS 3260 Group 12
# Vivek Patel and Michelle Chavez
#
# HotelFunctions.py
# All of the hotel's rules live here: availability, pricing, bills,
# check-in, check-out, guest search, room status, and the daily report.
#
# How the data is stored (only lists, no classes or dictionaries):
#   rooms    - 2D list, each room is [number, type, rate, status]
#              example: ["101", "Single", 109.0, "VC"]
#              status is a housekeeping code (see STATUS_CODES below)
#   bookings - 2D list, each booking is [name, phone, room, checkIn, checkOut, checkedIn]
#              example: ["Maria Lopez", "4045551234", "102", "2026-12-03", "2026-12-07", "yes"]
#              checkedIn is "no" (reserved), "yes" (staying now), or "out" (stay finished)
#
# Dates are always strings written as YYYY-MM-DD.
#
# Many tasks have two versions:
#   1. A "helper" that takes parameters and returns a result. It never uses
#      input() or print(), so the Flask website can use it too.
#   2. A terminal version (bookRoom, checkIn, checkOut, ...) that asks the
#      user with input(), calls the helper, and prints the result.
#
# Helpers that change data return an error message string.
# An empty string "" means everything worked.

# Extra skill: outside class - the datetime module, used for today's date,
# counting nights, and finding weekend nights
from datetime import date, datetime, timedelta


# ---------------------------------------------------------------
# Settings
# ---------------------------------------------------------------

TAX_RATE = 0.08          # 8% hotel tax
SURCHARGE = 0.15         # 15% extra on weekend nights or when the hotel is busy
BUSY_OCCUPANCY = 80      # the hotel is "busy" when more than 80% of rooms are occupied
SEARCH_DAYS = 60         # how far ahead findAlternatives looks for an open date range
CONFIRMATION_PREFIX = "S32"   # confirmation numbers look like S32-10482
CONFIRMATION_START = 10481   # the first booking is S32-10481, the next S32-10482, ...

# Room status codes used by hotel front desks and housekeeping.
# Two lists that line up: STATUS_NAMES[i] explains STATUS_CODES[i].
STATUS_CODES = ["VC", "VD", "OC", "OD", "INS", "OOO"]
STATUS_NAMES = ["Vacant clean", "Vacant dirty", "Occupied clean",
                "Occupied dirty", "Inspected", "Out of order"]
VALID_STATUSES = STATUS_CODES


# ---------------------------------------------------------------
# Small helpers for dates, money, and phone numbers
# ---------------------------------------------------------------

def getToday():
    # Returns today's date as a "YYYY-MM-DD" string
    # Extra skill: outside class - datetime module
    return date.today().strftime("%Y-%m-%d")


def isValidDate(text):
    # Returns True if text is a real calendar date written as YYYY-MM-DD
    if len(text) != 10:
        return False
    # Extra skill: outside class - try/except validation with datetime
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def toDate(text):
    # Turns "2026-12-05" into a date object so we can do math with it
    # Extra skill: outside class - datetime module
    return datetime.strptime(text, "%Y-%m-%d").date()


def addDays(dateText, days):
    # Returns the date that is "days" days after dateText, like
    # addDays("2026-12-30", 3) -> "2027-01-02"
    # Extra skill: outside class - timedelta from the datetime module
    newDate = toDate(dateText) + timedelta(days=days)
    return newDate.strftime("%Y-%m-%d")


def formatDate(dateText):
    # Turns "2026-12-05" into "12/05/26", the short style the front desk uses
    if not isValidDate(dateText):
        return dateText
    return dateText[5:7] + "/" + dateText[8:10] + "/" + dateText[2:4]


def isWeekendNight(dateText):
    # Friday and Saturday nights are weekend nights
    # weekday() gives Monday = 0 ... Friday = 4, Saturday = 5, Sunday = 6
    day = toDate(dateText).weekday()
    if day == 4 or day == 5:
        return True
    else:
        return False


def getNextDays(startDate, days):
    # Returns a list of date strings, starting at startDate
    # getNextDays("2026-12-05", 3) -> ["2026-12-05", "2026-12-06", "2026-12-07"]
    dates = []
    for i in range(days):
        dates.append(addDays(startDate, i))
    return dates


def money(amount):
    # Turns 1234.5 into "$1,234.50"
    return "$" + format(amount, ",.2f")


def cleanPhone(phone):
    # Keeps only the digits, so "(404) 555-1234" becomes "4045551234"
    digits = ""
    for character in phone:
        if character.isdigit():
            digits = digits + character
    return digits


def findRoom(rooms, roomNum):
    # Returns the position of the room in the rooms list, or -1 if it is not there
    for i in range(len(rooms)):
        if rooms[i][0] == roomNum:
            return i
    return -1


# ---------------------------------------------------------------
# Availability
# ---------------------------------------------------------------

def datesOverlap(in1, out1, in2, out2):
    # Two stays overlap if each one starts before the other one ends.
    # YYYY-MM-DD strings can be compared like normal strings, because
    # "2026-12-05" < "2026-12-10" gives the same answer as the calendar.
    # The check-out day is not a night, so a stay ending on the 5th does
    # NOT clash with a new stay starting on the 5th.
    if in1 < out2 and in2 < out1:
        return True
    else:
        return False


def isAvailable(bookings, roomNum, checkIn, checkOut):
    # Returns True if nobody else has this room for any of these nights
    for booking in bookings:
        # Only look at bookings for the same room that are not finished yet
        if booking[2] == roomNum and booking[5] != "out":
            if datesOverlap(checkIn, checkOut, booking[3], booking[4]):
                return False
    return True


def getAvailableRooms(rooms, bookings, checkIn, checkOut):
    # Returns a list of every room that is free for these dates
    available = []
    for room in rooms:
        if room[3] != "OOO" and isAvailable(bookings, room[0], checkIn, checkOut):
            available.append(room)
    return available


