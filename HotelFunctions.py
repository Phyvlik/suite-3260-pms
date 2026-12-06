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
# Room status codes
# ---------------------------------------------------------------

def countSellableRooms(rooms):
    # Every room except the ones that are out of order
    count = 0
    for room in rooms:
        if room[3] != "OOO":
            count = count + 1
    return count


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


# ---------------------------------------------------------------
# Occupancy, nights, and pricing
# ---------------------------------------------------------------

def getTonightStays(rooms, bookings, businessDate):
    # Positions of the bookings staying the night of businessDate:
    #   checkIn <= businessDate < checkOut
    # A guest arriving that day counts. A guest departing that day doesn't,
    # because they don't sleep here that night. Finished stays ("out") and
    # bookings in out-of-order rooms are left out.
    stays = []
    for i in range(len(bookings)):
        booking = bookings[i]
        if booking[5] != "out" and booking[3] <= businessDate and businessDate < booking[4]:
            roomIndex = findRoom(rooms, booking[2])
            if roomIndex != -1 and rooms[roomIndex][3] != "OOO":
                stays.append(i)
    return stays


def calculateOccupancy(rooms, bookings, businessDate):
    # Returns the percent of sellable rooms booked for the night of
    # businessDate, like 27.3. Out-of-order rooms can't be sold, so they are
    # left out of the total (the way hotels report it). The dashboard,
    # Night Audit, Housekeeping, pricing, and the forecast all use this.
    sellable = countSellableRooms(rooms)
    if sellable == 0:
        return 0
    return round(len(getTonightStays(rooms, bookings, businessDate)) / sellable * 100, 1)


def countNights(checkIn, checkOut):
    # Number of nights between two dates
    # Extra skill: outside class - subtracting datetime dates
    difference = toDate(checkOut) - toDate(checkIn)
    return difference.days


def countWeekendNights(checkIn, checkOut):
    # Counts the Friday and Saturday nights in a stay
    nights = countNights(checkIn, checkOut)
    night = checkIn
    weekendNights = 0
    for i in range(nights):
        if isWeekendNight(night):
            weekendNights = weekendNights + 1
        night = addDays(night, 1)
    return weekendNights


def getRate(room, rooms, bookings, isWeekend):
    # Smart pricing: the nightly rate goes up 15% on a weekend night,
    # or when more than 80% of the hotel is occupied tonight.
    # The 15% is only added once, even if both are true.
    rate = room[2]
    if isWeekend or calculateOccupancy(rooms, bookings, getToday()) > BUSY_OCCUPANCY:
        rate = rate + rate * SURCHARGE
    return round(rate, 2)


def isBusyNight(rooms, bookings, roomNum, night):
    # High demand: the hotel is over 80% occupied tonight, or this night
    # is over 80% booked. The room being priced counts as taken (the guest
    # will be in it), so the quote before booking and the folio after
    # booking always agree.
    if calculateOccupancy(rooms, bookings, getToday()) > BUSY_OCCUPANCY:
        return True
    sellable = countSellableRooms(rooms)
    if sellable == 0:
        return False
    taken = len(getTonightStays(rooms, bookings, night))
    if isAvailable(bookings, roomNum, night, addDays(night, 1)):
        # This stay isn't in the bookings list yet (a new quote), so add it
        taken = taken + 1
    return taken / sellable * 100 > BUSY_OCCUPANCY


def getNightRate(room, rooms, bookings, night):
    # The rate for one night in this room.
    # getRate adds 15% for a weekend night (or when the hotel is busy tonight).
    # A night that is over 80% booked gets the same 15%, still only added once.
    rate = getRate(room, rooms, bookings, isWeekendNight(night))
    if rate == room[2] and isBusyNight(rooms, bookings, room[0], night):
        rate = round(room[2] + room[2] * SURCHARGE, 2)
    return rate


def calculateBill(nights, rate):
    # Returns [subtotal, tax, total] for a number of nights at one rate
    subtotal = round(nights * rate, 2)
    tax = round(subtotal * TAX_RATE, 2)
    total = round(subtotal + tax, 2)
    return [subtotal, tax, total]


def quoteStay(room, rooms, bookings, checkIn, checkOut):
    # Works out the full price of a stay.
    # Each night is either at the regular rate, or 15% higher (a weekend
    # night or a high-demand night), so we bill each group separately and
    # add them together.
    #
    # Returns a list:
    #   [nights, regularNights, regularRate, adjustedNights, adjustedRate, subtotal, tax, total]
    #      0          1              2              3              4          5      6     7
    nights = countNights(checkIn, checkOut)
    regularRate = room[2]
    adjustedRate = round(room[2] + room[2] * SURCHARGE, 2)
    regularNights = 0
    adjustedNights = 0
    for charge in getNightlyCharges(room, rooms, bookings, checkIn, checkOut):
        if charge[3] > charge[1]:
            adjustedNights = adjustedNights + 1
        else:
            regularNights = regularNights + 1

    regularBill = calculateBill(regularNights, regularRate)
    adjustedBill = calculateBill(adjustedNights, adjustedRate)

    subtotal = round(regularBill[0] + adjustedBill[0], 2)
    tax = round(regularBill[1] + adjustedBill[1], 2)
    total = round(regularBill[2] + adjustedBill[2], 2)

    return [nights, regularNights, regularRate, adjustedNights, adjustedRate, subtotal, tax, total]


def printQuote(quote):
    # Prints a bill made by quoteStay in a neat format
    print("  Nights:", quote[0])
    if quote[1] > 0:
        print("  " + str(quote[1]) + " night(s) at the regular rate, " + money(quote[2]))
    if quote[3] > 0:
        print("  " + str(quote[3]) + " night(s) at +15% (weekend or high demand), " + money(quote[4]))
    print("  Subtotal: " + money(quote[5]))
    print("  Tax (8%): " + money(quote[6]))
    print("  Total:    " + money(quote[7]))


# ---------------------------------------------------------------
# Invoices
# ---------------------------------------------------------------

def getNightlyCharges(room, rooms, bookings, checkIn, checkOut):
    # One folio line for every night of the stay.
    # Returns a 2D list, one row per night:
    #   [night, baseRate, reason, rateCharged]
    #   reason explains any +15% ("Weekend", "High demand", or both), or "" if none
    charges = []
    night = checkIn
    for i in range(countNights(checkIn, checkOut)):
        weekend = isWeekendNight(night)
        busy = isBusyNight(rooms, bookings, room[0], night)
        rate = getNightRate(room, rooms, bookings, night)
        if weekend and busy:
            reason = "Weekend, high demand"
        elif busy:
            reason = "High demand"
        elif weekend:
            reason = "Weekend"
        else:
            reason = ""
        charges.append([night, room[2], reason, rate])
        night = addDays(night, 1)
    return charges


def summarizeCharges(charges):
    # Adds up the nightly charges for the invoice.
    # Returns [baseTotal, weekendExtra, demandExtra]
    #   baseTotal    - every night at the room's normal rate
    #   weekendExtra - the extra 15% on weekend nights
    #   demandExtra  - the extra 15% because the hotel was over 80% full
    #                  (a weekend night when the hotel is busy counts here,
    #                   because the 15% is only added once)
    baseTotal = 0
    weekendExtra = 0
    demandExtra = 0
    for charge in charges:
        baseTotal = baseTotal + charge[1]
        extra = charge[3] - charge[1]
        if "demand" in charge[2]:
            demandExtra = demandExtra + extra
        elif charge[2] == "Weekend":
            weekendExtra = weekendExtra + extra
    return [round(baseTotal, 2), round(weekendExtra, 2), round(demandExtra, 2)]


